#!/usr/bin/env python3
"""三平台齐发核对（2026-12-11 CFO 要求：视频号发了不等于发了）。

每天每批发布后跑：把当天的「已发布」条目逐条对 platforms，缺 douyin/xhs/sph 任一项就：
  1) 打印缺失清单
  2) 发邮件（主题【视频翻拍公司】三平台未齐）
  3) 退出码 2

2026-12-16 加「发布中保护」：带邮件模式若发现发布进程（daily_publish / publish_platform /
publish_sph_api / publish_all）仍在跑，先等本批发完再判定并发信（默认最多 420s，可用
--no-wait 关闭）。原因：三平台是串行 fanout（sph→抖音→小红书），发布中途核对会把
「正在发」误报成「缺平台」——12-14、12-16 两次误报都发生在 08:33/08:35 的批次中段。
中途轮询请用 --no-email（不等待、不发信）；每批的正式核对用无参数（或 08:40 定时任务）。

用法：
  python3 scripts/verify_platforms.py [--day YYYY-MM-DD] [--no-email] [--no-wait]
"""
import argparse, datetime, json, os, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"
NEED = ["sph", "douyin", "xhs"]
NAME = {"sph": "视频号", "douyin": "抖音", "xhs": "小红书"}
# 发布进程特征：命令行里同时有 python 执行 + 这些脚本路径，才算「发布进行中」
# （避免把 grep/cat/sed 里提到这些文件名的只读命令误判成发布进程）
PUBLISH_MARKERS = tuple(f"scripts/{n}" for n in (
    "daily_publish.py", "publish_platform.py", "publish_sph_api.py",
    "publish_all.py", "publish_douyin.py", "publish_xhs.py"))
WAIT_MAX_DEFAULT = 420.0   # 秒：发布中最多等多久
WAIT_STEP_DEFAULT = 10.0   # 秒：等待轮询间隔


def _publish_in_flight():
    """当前正在跑的发布进程 [(pid, cmd)]；排除本脚本自身与只读核对命令。"""
    try:
        out = subprocess.run(["ps", "-axo", "pid=,command="],
                             capture_output=True, text=True, timeout=5).stdout
    except Exception:
        return []
    me = os.getpid()
    hits = []
    for line in out.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) != 2 or not parts[0].isdigit():
            continue
        pid, cmd = int(parts[0]), parts[1]
        if pid == me or "verify_platforms.py" in cmd:
            continue
        if "python" in cmd.lower() and any(m in cmd for m in PUBLISH_MARKERS):
            hits.append((pid, cmd.strip()[:120]))
    return hits


def _fetch_rows(day):
    try:
        data = json.load(urllib.request.urlopen(f"{PI}/api/company", timeout=15))
    except Exception as e:
        print(f"API_FAIL {e}"); sys.exit(3)
    # 2026-12-15：published_partial 也是"发了但缺平台"，绝不能被当成"无内容 ↑ exit 0"漏报
    return [i for i in data.get("items", [])
            if i.get("day") == day and i.get("status") in ("published", "published_partial")]


def _analyze(rows):
    part = [i for i in rows if i.get("status") == "published_partial"]
    gaps = []
    for r in rows:
        plats = r.get("platforms") or []
        if isinstance(plats, str):
            try: plats = json.loads(plats)
            except Exception: plats = []
        missing = [p for p in NEED if p not in plats]
        if missing:
            gaps.append((r["slug"], missing))
        # 2026-12-31 修：status=published_partial 但 platforms 列说齐（如失败补发把 sph 写进 platforms）
        # → 不能判 ALL_OK；显式标不一致（防假 ALL_OK，猫 72s 事故）。
        if r.get("status") == "published_partial" and not missing:
            gaps.append((r["slug"], ["状态=published_partial（platforms 与状态不一致：未核缺口）"]))
    # 2026-12-14 新增：重复发布检测（同 slug 当天后台 object_id >1 → 告警）
    # 背景：12-13 08:30 视频号被并发发了两条（object_id …491859/…185171，差 4 秒），中台只登 1 条，日报看不见
    dup = []
    for r in rows:
        oid = r.get("object_id") or r.get("object_ids")
        if isinstance(oid, (list, tuple)) and len(oid) > 1:
            dup.append((r["slug"], len(oid)))
        cnt = r.get("post_count") or r.get("publish_count")
        try:
            if cnt and int(cnt) > 1:
                dup.append((r["slug"], int(cnt)))
        except Exception:
            pass
    return part, gaps, dup


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--no-email", action="store_true")
    ap.add_argument("--no-wait", action="store_true",
                    help="发布进行中也立即判定（中途轮询请直接用 --no-email）")
    a = ap.parse_args()
    wait_max = float(os.environ.get("VERIFY_PUBLISH_WAIT", str(WAIT_MAX_DEFAULT)))
    wait_step = float(os.environ.get("VERIFY_PUBLISH_POLL", str(WAIT_STEP_DEFAULT)))
    deadline = time.time() + wait_max
    announced = False
    while True:
        rows = _fetch_rows(a.day)
        part, gaps, dup = _analyze(rows)
        # 发布中保护：带邮件模式发现缺口且发布进程在跑 → 等本批发完再判
        if a.no_email or a.no_wait or not gaps:
            break
        inflight = _publish_in_flight()
        if not inflight:
            break
        if time.time() >= deadline:
            break
        if not announced:
            print(f"PUBLISH_IN_FLIGHT 发布进行中（pid {inflight[0][0]}），"
                  f"等本批发完再核对（最多 {int(wait_max)}s；中途轮询用 --no-email / --no-wait）",
                  flush=True)
            announced = True
        time.sleep(wait_step)
    if not rows:
        print(f"{a.day} 没有已发布条目（无内容，不是失败）"); sys.exit(0)
    if part:
        print(f"PARTIAL {len(part)} 条＝published_partial（已发但平台不全）: " + ", ".join(i["slug"] for i in part))
    if dup:
        print(f"DUP_PUBLISH {len(dup)} 条存在同日多条发布：")
        for s_, n_ in dup:
            print(f"  DUP {s_}: 后台 {n_} 条（需下架多余条目并合并口径）")

    print(f"{a.day} 已发布 {len(rows)} 条，三平台未齐 {len(gaps)} 条")
    for slug, missing in gaps:
        print(f"  GAP {slug}: 缺 {'/'.join(NAME[m] for m in missing)}")
    if not gaps:
        print("ALL_OK 三平台齐")
        sys.exit(0)
    if not a.no_email:
        body = f"{a.day} 有三平台未齐的条目：\n" + "\n".join(f"- {s}: 缺 {'/'.join(NAME[m] for m in ms)}" for s, ms in gaps)
        still = _publish_in_flight()  # 超时 / --no-wait 时可能仍在发：正文加提示，避免当成终态
        if still:
            body += (f"\n\n⚠️ 核对时仍有发布进程在跑（pid {still[0][0]}），本批可能尚未发完；"
                     f"若为进行中快照请稍后重跑 verify_platforms。")
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "notify_email.py"),
                            "--subject", f"【视频翻拍公司】三平台未齐 {a.day}", "--body", body], timeout=120)
            print("已发邮件")
        except Exception as e:
            print("邮件失败", str(e)[:80])
    sys.exit(2)


if __name__ == "__main__":
    raise SystemExit(main())
