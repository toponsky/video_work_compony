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
"""
import argparse, datetime, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "alerts.log")
URGENT_WORDS = ["封号", "限流", "侵权", "连续 3 天", "连续3天", "成本", "飞书", "登录失效", "扫码",
                "备份失败", "AUTH_FAIL", "300342", "LOGIN_REQUIRED"]

def log(level, title, body):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{ts}\t{level}\t{title}\t{body[:200].replace(chr(10),' ')}\n")

def send_im(title, body):
    # notify_im.py 在 DSH 启动窗口内会重试最多 ~120s（2026-12-18 飞书 404 修复），子进程超时要留足余量
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "notify_im.py"),
                        "--subject", title, "--body", body], capture_output=True, text=True, timeout=180)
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
    a = ap.parse_args()
    level = a.level
    if level != "urgent" and any(w in (a.title + a.body) for w in URGENT_WORDS):
        level = "urgent"
    log(level, a.title, a.body)
    if level == "info":
        print(f"INFO（只留档）{a.title}"); return 0
    body = f"{a.body}\n\n— {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}（假期模式：飞书优先）"
    # 2026-12-18：IM 在 DSH 启动窗口内可能重试 ~120s；邮件并发发出，不因 IM 重试而延迟留档/兜底。
    with ThreadPoolExecutor(max_workers=2) as ex:
        f_im = ex.submit(send_im, f"{'[紧急] ' if level=='urgent' else ''}{a.title}", body)
        f_ml = ex.submit(send_mail, a.title, body)
        im_ok, im_msg = f_im.result()
        ml_ok, ml_msg = f_ml.result()
    print(f"IM={'ok' if im_ok else 'fail'} MAIL={'ok' if ml_ok else 'fail'}")
    if not im_ok:
        # 飞书本身失效 = 最高级事故，只能靠邮件 + 日志
        send_mail("!! 飞书通道失效", f"发送失败：{im_msg}\n标题：{a.title}")
        print("WARN 飞书发送失败，已补发邮件并记录")
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
