#!/usr/bin/env python3
"""DSH web 重启后核对（2026-12-18 10:45 事故修正版）。

旧版 /tmp/dsh-postrestart-1045.sh 的问题与修正：
  1) 先记 NEW、sleep 10 再 `ps -p`：进程正被重启循环杀掉时 RSS=0、HEAP 空 → 误报 FAIL_NO_4096。
     现在一次性取 pid+cmdline+rss；pid 消失报 FAIL_PID_GONE；边等边采样式检测重启风暴。
  2) 看守（sph_login_recover）12:15 到点正常退出，被硬编码 pid 判成 FAIL_WATCHER_DEAD。
     现在 --watcher-deadline 过期后记 watcher=EXPIRED_OK，不算失败。
  3) 异常时每次都发 urgent、无去重 → 2 小时 96 封 + 35 个告警会话。
     现在每次运行最多一条告警；alert.py 另自带 10min 同标题去重。
  4) 根因：重启/核对脚本被 `launchctl submit` 提交（KeepAlive，退出后每 10s 重跑）→ 重启风暴。
     现在检查 restart.log 最近 10 分钟 start 次数，>=4 直接 FAIL_RESTART_LOOP。

用法：
  python3 scripts/dsh_postrestart_check.py --old-pid 61906 \
      --watcher-pattern sph_login_recover.py --watcher-deadline 2026-12-18T12:15:03+00:00 \
      --audit state/audit/2026-12-18-1045-restart.md
退出码：0=OK；1=失败。
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESTART_LOG = os.path.expanduser("~/.dsh/restart.log")
SCHEDULE = os.path.expanduser("~/.dsh/storages/schedule.json")
WATCH_LOG = os.path.join(ROOT, "state", "audit", "dsh-watch.log")
LOCK_FILE = os.path.join(ROOT, "state", "locks", "sph-login-owner.lock")
START_RE = re.compile(r"^=== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z start-dsh\.sh \(launchd\) start ===$")


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def run(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout or ""
    except Exception:
        return ""


def list_dsh_pids():
    """当前 dsh web 进程 pid 列表（排除 grep/bash 包装本身）。"""
    out = run(["ps", "-Ao", "pid=,command="])
    pids = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^(\d+)\s+(.*)$", line)
        if not m:
            continue
        pid, cmd = int(m.group(1)), m.group(2)
        if "--profile web" not in cmd or "dsh" not in cmd:
            continue
        if cmd.startswith("bash -c") or "grep" in cmd or "start-dsh.sh" in cmd:
            continue
        pids.append(pid)
    return pids


def ps_info(pid):
    """原子读取 pid 的 RSS/etime/cmdline；进程已消失返回 None。"""
    out = run(["ps", "-o", "pid=,rss=,etime=,command=", "-p", str(pid)]).strip()
    if not out:
        return None
    parts = out.split(None, 3)
    if len(parts) < 4:
        return None
    return {"pid": int(parts[0]), "rss_mb": int(parts[1]) // 1024, "etime": parts[2], "cmd": parts[3]}


def recent_starts(minutes=10):
    now = utcnow()
    starts = []
    try:
        with open(RESTART_LOG, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = START_RE.match(line.strip())
                if not m:
                    continue
                try:
                    t = datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
                except ValueError:
                    continue
                if (now - t).total_seconds() <= minutes * 60:
                    starts.append(t)
    except OSError:
        pass
    return starts


def parse_iso(s):
    if not s:
        return None
    try:
        s = s.replace("Z", "+00:00")
        dt = datetime.datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt
    except ValueError:
        return None


def tail(path, n=1):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            lines = [x.rstrip("\n") for x in f if x.strip()]
        return lines[-n:] if lines else []
    except OSError:
        return []


def schedule_future():
    try:
        with open(SCHEDULE, encoding="utf-8") as f:
            d = json.load(f)
        now = utcnow()
        n = 0
        for v in d["tables"]["tasks"].values():
            r = v.get("record") or {}
            # 2026-12-18 16:55 lead：按时间解析比较（scheduledAt 带毫秒 + Z），不再做字符串比较。
            when = parse_iso(r.get("scheduledAt") or "")
            if v.get("status") == "active" and when is not None and when > now:
                n += 1
        return n
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old-pid", type=int, default=None, help="重启前 pid；等它消失并出现新 pid")
    ap.add_argument("--timeout", type=int, default=180, help="等新 pid 的秒数上限")
    ap.add_argument("--settle", type=int, default=10, help="新 pid 后观察稳定性的秒数（防重启风暴）")
    ap.add_argument("--watcher-pattern", default=None, help="可选：看守进程 pgrep -f 模式")
    ap.add_argument("--watcher-deadline", default=None, help="看守预期截止时间（ISO8601）；过期后退出不算失败")
    ap.add_argument("--audit", default=None, help="追加写入的 markdown 审计文件")
    ap.add_argument("--alert", action="store_true", help="失败时发一条 urgent（默认只打印/写审计）")
    ap.add_argument("--label", default="postrestart", help="审计/告警里的执行人标签")
    a = ap.parse_args()

    old = a.old_pid
    deadline = time.time() + a.timeout
    new = None
    while time.time() < deadline:
        pids = list_dsh_pids()
        cand = [p for p in pids if p != old]
        if cand:
            new = cand[-1]
            break
        time.sleep(1)

    # 2026-12-18 16:55 lead：把等待阶段选中的 new 也记入 observed；否则它在 settle 前就被换掉时
    # 会被漏记（观测到的 pid 数仍=1），重启风暴检测会失效。
    observed = [new] if new is not None else []
    result = "OK"
    heap = None
    info = None
    if new is None:
        result = "FAIL_NO_RESTART"
    else:
        # 观察窗口：边等边采样式检查是否又换了 pid（重启风暴）
        settle_end = time.time() + max(0, a.settle)
        while True:
            pids = [p for p in list_dsh_pids() if p != old]
            for p in pids:
                if p not in observed:
                    observed.append(p)
            if time.time() >= settle_end:
                break
            time.sleep(1)
        current = [p for p in list_dsh_pids() if p != old]
        cur = current[-1] if current else (observed[-1] if observed else new)
        new = cur
        info = ps_info(cur)
        if len(observed) > 1:
            result = "FAIL_RESTART_LOOP"
        elif info is None:
            result = "FAIL_PID_GONE"
        else:
            heap = re.search(r"--max-old-space-size=(\d+)", info["cmd"])
            heap = heap.group(1) if heap else None
            if heap is None:
                result = "FAIL_NO_4096"

    starts = recent_starts(10)
    if result == "OK" and len(starts) >= 4:
        result = "FAIL_RESTART_LOOP"

    watcher = None
    if a.watcher_pattern:
        wp = run(["pgrep", "-f", a.watcher_pattern]).split()
        wdead = parse_iso(a.watcher_deadline)
        if wp:
            watcher = f"alive(pid={wp[0]})"
        elif wdead is not None and utcnow() >= wdead:
            watcher = "EXPIRED_OK(到点正常退出)"
        else:
            watcher = "DEAD"
            if result == "OK":
                result = "FAIL_WATCHER_DEAD"

    locked = None
    try:
        with open(LOCK_FILE, encoding="utf-8", errors="replace") as f:
            ex = [x.strip() for x in f if x.startswith("expires=")]
        locked = ex[-1] if ex else "?"
    except OSError:
        locked = "?"

    dsh_watch_last = (tail(WATCH_LOG, 1) or ["?"])[0]
    future = schedule_future()
    ts = utcnow().isoformat(timespec="seconds")
    heap_s = heap if heap else "none"
    rss = info["rss_mb"] if info else 0
    et = info["etime"] if info else "?"
    lines = [
        f"## 重启后核对（{a.label}，{ts}）",
        f"- old pid={old} → new pid={new}（观测到 {len(observed)} 个 pid：{observed or '无'}）；结果={result}",
        f"- heap=--max-old-space-size={heap_s}；RSS={rss}MB；etime={et}",
        f"- restart.log 最近 10 分钟 start 次数={len(starts)}（>=4 判重启风暴）",
        f"- 看守={watcher if watcher is not None else '未检查'}；lock末条={locked}；schedule.future={future}",
        f"- dsh_watch 末行={dsh_watch_last}",
    ]
    summary = "；".join(lines[1:])
    print(f"[{result}] {summary}")

    if a.audit:
        audit_path = a.audit if os.path.isabs(a.audit) else os.path.join(ROOT, a.audit)
        try:
            os.makedirs(os.path.dirname(audit_path), exist_ok=True)
            with open(audit_path, "a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(lines) + "\n")
        except OSError as e:
            print(f"WARN 写审计失败：{e}", file=sys.stderr)

    if result != "OK" and a.alert:
        body = f"POSTRESTART_CHECK：result={result}；{summary}"
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                        "--level", "urgent", "--title", "重启后核对异常", "--body", body], timeout=200)
    return 0 if result == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
