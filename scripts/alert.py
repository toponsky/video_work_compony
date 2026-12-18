#!/usr/bin/env python3
"""统一告警出口：飞书优先 + 邮件留档（假期模式 D-20261211-03）。

用法：
  python3 scripts/alert.py --level urgent --title "视频号登录失效" --body "300342，需扫码"
  python3 scripts/alert.py --level info   --title "每日简报" --body "..."
级别：
  urgent  → 飞书 + 邮件（六类紧急）
  normal  → 飞书 + 邮件（默认，用于需要人知道但不紧急）
  info    → 只留档（不发飞书不发邮件），写 state/alerts.log
六类紧急（自动升级为 urgent）：
  封号/限流/侵权、连续3天发布失败、单日成本>100、飞书失效、登录需人操作、备份失败

2026-12-18 告警风暴修复（见 state/audit/2026-12-18-1500-alert-storm-postmortem.md）：
  1) 同类告警去重：同级别 + 同标题，urgent 默认 10 分钟、normal 默认 30 分钟只发一次
     （--no-dedupe 关闭；--dedupe-min 覆盖）。防止检查脚本跑飞时同一标题每 1–2 分钟
     发一封邮件 → 每封邮件在 DSH 里起一个 agent 会话 → 内存打满 → OOM → 重启 → 更多告警。
  2) 兜底邮件分类：IM 失败原因是「DSH 自身不可达」（连接被拒 / DSH 无进程）时，
     不是飞书故障；主告警邮件已独立送达，此时不补发「!! 飞书通道失效」。
     只有 DSH 正常、IM 因飞书侧原因失败时才补发「!! 飞书通道失效」，且 10 分钟最多一封。
  3) IM 与邮件仍并发发送（2026-12-18 09:24 修复保持不变）。
"""
import argparse, datetime, fcntl, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "alerts.log")
URGENT_WORDS = ["封号", "限流", "侵权", "连续 3 天", "连续3天", "成本", "飞书", "登录失效", "扫码",
                "备份失败", "AUTH_FAIL", "300342", "LOGIN_REQUIRED"]

# 去重状态与窗口
STATE = os.environ.get("ALERT_DEDUPE_STATE") or os.path.join(ROOT, "state", "alert-dedupe.json")
DEDUPE_URGENT_SEC = 600     # urgent 同类告警 10 分钟
DEDUPE_NORMAL_SEC = 1800    # normal 同类告警 30 分钟
FALLBACK_COOLDOWN_SEC = 600 # 「飞书通道失效」兜底邮件 10 分钟最多一封
# IM 失败信息里出现这些 ⇒ DSH 自己不可达（端口拒绝连接 / 进程不在），不是飞书故障
DSH_UNREACHABLE_MARKERS = ("Connection refused", "DSH age=无进程", "[Errno 61]")


def log(level, title, body):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{ts}\t{level}\t{title}\t{body[:200].replace(chr(10),' ')}\n")


def _dedupe_path():
    """当前去重状态文件（测试可改 STATE 或设 ALERT_DEDUPE_STATE）。"""
    return STATE


def _dedupe_check(key, window_sec):
    """原子地「查 + 记」：距上次同类发送不足 window_sec 返回 (True, 剩余秒)；否则记录并返回 (False, 0)。"""
    path = _dedupe_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".lock", "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                try:
                    d = json.load(open(path, encoding="utf-8"))
                except Exception:
                    d = {}
                if not isinstance(d, dict):
                    d = {}
                now = time.time()
                try:
                    last = float(d.get(key, 0) or 0)
                except Exception:
                    last = 0.0
                if window_sec > 0 and last and (now - last) < window_sec:
                    return True, int(window_sec - (now - last)) + 1
                d[key] = now
                d = {k: v for k, v in d.items()
                     if isinstance(v, (int, float)) and (now - v) < 7 * 86400}
                tmp = path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(d, f, ensure_ascii=False, indent=1)
                os.replace(tmp, path)
                return False, 0
            finally:
                fcntl.flock(lk, fcntl.LOCK_UN)
    except Exception:
        # 去重状态不可用时不能拦告警：照常发送。
        return False, 0


def _unrecord(key):
    """IM 与邮件都失败时撤销去重记录，下一次仍可重试。"""
    path = _dedupe_path()
    try:
        with open(path + ".lock", "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            try:
                d = json.load(open(path, encoding="utf-8"))
                if isinstance(d, dict) and key in d:
                    del d[key]
                    tmp = path + ".tmp"
                    with open(tmp, "w", encoding="utf-8") as f:
                        json.dump(d, f, ensure_ascii=False, indent=1)
                    os.replace(tmp, path)
            finally:
                fcntl.flock(lk, fcntl.LOCK_UN)
    except Exception:
        pass


def dsh_unreachable(im_msg):
    """IM 失败是否因为 DSH 自己不可达（而不是飞书侧故障）。"""
    s = im_msg or ""
    return any(m in s for m in DSH_UNREACHABLE_MARKERS)


def send_im(title, body):
    # notify_im.py 在 DSH 启动窗口内会重试最多 ~120s（2026-12-18 飞书 404 修复），子进程超时要留足余量
    # 2026-12-18 15:48：邮箱目标（Gmail 限额）失败不再把飞书送达判成 IM 失败；见 notify_im.py --feishu-ok-suffices
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "notify_im.py"),
                        "--subject", title, "--body", body, "--feishu-ok-suffices"],
                       capture_output=True, text=True, timeout=180)
    return r.returncode == 0, (r.stdout or r.stderr)[:300]


def send_mail(title, body):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "notify_email.py"),
                        "--subject", f"【视频翻拍公司】{title}", "--body", body],
                       capture_output=True, text=True, timeout=120)
    return r.returncode == 0, (r.stdout or r.stderr)[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--level", default="normal", choices=["urgent", "normal", "info"])
    ap.add_argument("--title", "--subject", dest="title", required=True,
                    help="标题（--subject 为兼容旧调用）")
    ap.add_argument("--body", required=True)
    ap.add_argument("--tag", default="", help="附加标签，如 platform-login / cost / backup")
    ap.add_argument("--no-dedupe", action="store_true", help="关闭同类告警去重（排障/测试用）")
    ap.add_argument("--dedupe-min", type=float, default=None,
                    help="覆盖同类告警去重窗口（分钟）；0 表示关闭")
    a = ap.parse_args()
    level = a.level
    if level != "urgent" and any(w in (a.title + a.body) for w in URGENT_WORDS):
        level = "urgent"
    log(level, a.title, a.body)
    if level == "info":
        print(f"INFO（只留档）{a.title}"); return 0

    dedupe_on = not a.no_dedupe
    window = DEDUPE_URGENT_SEC if level == "urgent" else DEDUPE_NORMAL_SEC
    if a.dedupe_min is not None:
        dedupe_on = a.dedupe_min > 0
        window = int(a.dedupe_min * 60)
    key = f"{level}|{a.title}"
    if dedupe_on:
        suppressed, left = _dedupe_check(key, window)
        if suppressed:
            log("info", f"[去重跳过] {a.title}", f"{window}s 内已发过同类告警，未再发 IM/邮件（剩余 {left}s）")
            print(f"DEDUPE 同类告警 {left}s 内已发过，跳过 IM/邮件：{a.title}")
            return 0

    body = f"{a.body}\n\n— {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}（假期模式：飞书优先）"
    # 2026-12-18：IM 在 DSH 启动窗口内可能重试 ~120s；邮件并发发出，不因 IM 重试而延迟留档/兜底。
    with ThreadPoolExecutor(max_workers=2) as ex:
        f_im = ex.submit(send_im, f"{'[紧急] ' if level=='urgent' else ''}{a.title}", body)
        f_ml = ex.submit(send_mail, a.title, body)
        im_ok, im_msg = f_im.result()
        ml_ok, ml_msg = f_ml.result()
    print(f"IM={'ok' if im_ok else 'fail'} MAIL={'ok' if ml_ok else 'fail'}")
    if not im_ok:
        # 飞书本身失效 = 最高级事故，只能靠邮件 + 日志；但先分清是不是 DSH 自己不可达。
        if not ml_ok:
            if dedupe_on:
                _unrecord(key)
            print("WARN IM/MAIL 均失败，仅留档；不补发兜底邮件")
        elif dsh_unreachable(im_msg):
            log("info", f"[IM·DSH不可达] {a.title}", f"IM 失败：{im_msg[:200]}")
            print("NOTE IM 因 DSH 不可达失败（连接被拒/DSH 无进程），主告警邮件已送达；不补发「飞书通道失效」")
        else:
            fb_suppressed, fb_left = (False, 0)
            if dedupe_on:
                fb_suppressed, fb_left = _dedupe_check("fallback|!! 飞书通道失效", FALLBACK_COOLDOWN_SEC)
            if fb_suppressed:
                print(f"DEDUPE 飞书失效兜底邮件 {fb_left}s 内已发过，本次不重复")
            else:
                send_mail("!! 飞书通道失效", f"发送失败：{im_msg}\n标题：{a.title}")
                print("WARN 飞书发送失败，已补发邮件并记录")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
