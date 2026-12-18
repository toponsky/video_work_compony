#!/usr/bin/env python3
"""ego lite space 自动清扫（2026-12-12 CFO：发布/心跳结束必须释放，超时未释放由定时任务清）。

规则：
  - 没有正在跑的发布/采集（daily_publish / publish_platform / collect_* / preflight）才动手
  - 关掉所有 agent 创建的 space（keep:false），保留用户自己的浏览器窗口
  - **例外**：state/locks/sph-login-owner.lock 有效（视频号正在等扫码）时保留登录页 space
    sph-login-qr —— 登录页被关掉的话，用户扫码也不会落 cookie（2026-12-13 18:15 因此白扫）。
  - 清完把结果写 state/ego-sweep.log，并打一行 SWEPT: N

用法：python3 scripts/ego_sweep.py [--force]
"""
import argparse, datetime, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "ego-sweep.log")
BUSY = ("daily_publish.py", "publish_platform.py", "publish_sph_api.py", "collect_video_stats.sh",
        "collect_retry.py", "sph_stats_api.py", "preflight_sph.py", "platform_keepalive.py", "relogin_sph.py",
        "sph_api_precheck.py", "publish_douyin.py", "sph_qr_extract.py")


LOCK = os.path.join(ROOT, "state", "locks", "sph-login-owner.lock")
LOGIN_SPACE = "sph-login-qr"


def login_recovery_active():
    """sph-login-owner.lock 里的 expires= 还没过期 → 正在等扫码，登录页不能关。"""
    try:
        txt = open(LOCK, encoding="utf-8").read()
    except Exception:
        return False
    import re
    # 2026-12-17 修：lock 是「追加式」多块（每块带 expires=；看守结束会追加 closed_at/expires=now）。
    # 旧实现 re.search 取「第一个」expires= → 09:00 旧块已过期，新块 12:15 被忽略，10:15 清扫会把登录页关掉。
    # 取最后一个 expires=（最新块/closed 标记）才是当前有效状态。
    ms = re.findall(r"^expires=([0-9T:+\-]+)", txt, re.M)
    if not ms:
        return False
    try:
        exp = datetime.datetime.fromisoformat(ms[-1])
    except Exception:
        return False
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=datetime.timezone.utc)
    return datetime.datetime.now(datetime.timezone.utc) < exp


def busy():
    try:
        out = subprocess.run(["ps", "-ax", "-o", "command"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return []
    return [b for b in BUSY if b in out and "ego_sweep" not in out]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now().isoformat(timespec="seconds")
    b = busy()
    if b and not a.force:
        print(f"SKIP_BUSY {','.join(b)}")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{now} SKIP_BUSY {','.join(b)}\n")
        return 0
    cmd = [sys.executable, os.path.join(ROOT, "scripts", "ego_spaces.py"), "--close"]
    keep_note = ""
    keeps = []
    if login_recovery_active():
        keeps.append(LOGIN_SPACE)
        keep_note = f" KEEP={LOGIN_SPACE}"
    # 2026-12-17 CFO：OAuth 授权窗（等鸣总通行密钥验证）不许被清扫关掉；yt-oauth 进程在就保留
    try:
        if subprocess.run(["pgrep", "-f", "yt-oauth.mjs"], capture_output=True).returncode == 0:
            keeps.append("sph-yt-oauth-hold")
            keep_note += " KEEP=sph-yt-oauth-hold"
    except Exception:
        pass
    # 2026-12-17 CFO：R&D 的 yt-pilot-02 上传 space 不许动
    keeps.append("yt-pilot-02 shorts upload")
    if keeps:
        cmd += ["--keep", ",".join(keeps)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in out.splitlines() if l.startswith("CLOSED")), out.strip()[-120:])
    print(line + keep_note)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now} {line}{keep_note}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
