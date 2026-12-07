#!/usr/bin/env python3
"""看门狗：等 ComfyUI :8188 恢复后自动提交+收割 27B 逐帧审，完成或到点自动收工。

起因（2026-11-28 00:10 定时任务）：参考片按镜头分析要跑，但 8188 没在监听，
而 7860 的 TTS 返回 200 —— 主机活着，只是 ComfyUI 没启动；SSH 公钥被拒，
本机无法远程拉起。帧已经全部抽好在 /tmp/ref_shots/，所以这里只做两件事：
  1. 每 60 秒探一次 8188，起来就把整批帧提交并收割（脚本幂等，已收的跳过）；
  2. 到 deadline（默认 06:20）无论跑到哪都停，留干净状态给 10:00 的续跑。

用法：
  python3 -u scripts/ref_shot_watchdog.py --video <片源> [--deadline 06:20]
日志：/tmp/ref_shots/watchdog.log（调用方用 >> 重定向）
"""
import argparse, json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timedelta

HOST = "http://192.168.178.104:8188"
BASE = "/tmp/ref_shots"
MANIFEST = f"{BASE}/manifest.json"
OUT = f"{BASE}/out.jsonl"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def log(msg):
    print(f"[{datetime.now():%m-%d %H:%M:%S}] {msg}", flush=True)


def counts():
    total = 0
    if os.path.exists(MANIFEST):
        try:
            total = len(json.load(open(MANIFEST))["frames"])
        except Exception:
            total = 0
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT, encoding="utf-8"):
            try:
                done.add(json.loads(line)["file"])
            except Exception:
                pass
    return total, len(done)


def comfy_up():
    try:
        urllib.request.urlopen(f"{HOST}/system_stats", timeout=8).read()
        return True
    except Exception:
        return False


def deadline_ts(hhmm):
    h, m = (int(x) for x in hhmm.split(":"))
    now = datetime.now()
    t = now.replace(hour=h, minute=m, second=0, microsecond=0)
    if t <= now:
        t += timedelta(days=1)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--threshold", type=float, default=0.2)
    ap.add_argument("--deadline", default="06:20")
    ap.add_argument("--stall-min", type=int, default=30, help="进程活着但进度停这么久就重启它")
    a = ap.parse_args()

    dl = deadline_ts(a.deadline)
    log(f"看门狗启动：截止 {dl:%m-%d %H:%M}，目标片源 {os.path.basename(a.video)}")
    child = None
    last_progress = time.time()
    last_wait_log = 0
    last_restart = 0
    down_since = 0
    seen = 0

    while True:
        now = time.time()
        total, done = counts()

        if done >= total and total > 0:
            log(f"完成：{done}/{total} 帧")
            return 0
        if now >= dl.timestamp():
            log(f"到达 {a.deadline} 截止：{done}/{total} 帧，收工（10:00 续跑）")
            if child and child.poll() is None:
                child.terminate()
            return 3

        if done > seen:
            seen, last_progress = done, now

        if not comfy_up():
            if down_since == 0: down_since = now
            # 长时间掉线就尝试经 Pi 跳板把 ComfyUI 拉起来（崩了队列也丢，重启只赚不亏）
            if now - down_since > 600 and now - last_restart > 300:
                log("ComfyUI 掉线超过 10 分钟，尝试远程重启")
                subprocess.run(["/bin/bash", "/tmp/ref_shots/restart_comfy.sh"], capture_output=True)
                last_restart = now
            if now - last_wait_log > 900:
                log(f"等待 ComfyUI {HOST} 恢复…（当前 {done}/{total} 帧）")
                last_wait_log = now
            if child and child.poll() is not None:
                log(f"子进程已退出（rc={child.returncode}），ComfyUI 未起，暂停提交")
                child = None
            time.sleep(60)
            continue

        down_since = 0
        if child is None or child.poll() is not None:
            if child is not None:
                log(f"子进程退出 rc={child.returncode}，重启续跑（{done}/{total}）")
            log("ComfyUI 在线，启动审片子进程")
            child = subprocess.Popen(
                [sys.executable, "-u", os.path.join(REPO, "scripts", "ref_shot_analysis.py"),
                 "--video", a.video, "--threshold", str(a.threshold)],
                cwd=REPO)
            last_progress = time.time()
        elif now - last_progress > a.stall_min * 60:
            log(f"进度 {a.stall_min} 分钟未动（{done}/{total}），杀掉子进程重启")
            child.terminate()
            try:
                child.wait(timeout=15)
            except subprocess.TimeoutExpired:
                child.kill()
            child = None

        time.sleep(60)


if __name__ == "__main__":
    sys.exit(main())
