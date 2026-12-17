#!/usr/bin/env python3
"""失控 grep 看门狗（D-20261217-42，owner=IT）。

只杀「硬扫」特征（12-16/12-17 两次 `grep -rl <词> .` 吃满两核）：
  - 可执行是 grep / egrep，带递归（-r/-R/--recursive 等）
  - 目标含仓库根 `.` / `./` / `content` / `content/`（或仓库根绝对路径）
  - 没有任何 `--include` / `--exclude*` / `-I`（这些算「有边界」，绝不碰）
  - etime > 90s 且 pcpu > 60%
  - cwd = 仓库根 或 content 子树
→ SIGTERM（2s 后还在就 SIGKILL），写 state/audit/grep-watchdog.log（pid/ppid/etime/pcpu/cmd/cwd/父进程）

绝不碰：dsh / node / ego* / ffmpeg / rg / 带 --include/-I/--exclude 的 grep / 测试桩（路径含 grep-watch-test）。
默认 **dry-run（只记不杀）**；加 `--kill` 才真杀。也支持 `--allow-test` 让看门狗自己杀测试桩做自测。
熔断：1 小时最多杀 5 个，超了转 log-only 并写 BREAKER。
find：只记不杀（find 的误杀面太大，先观察）。

用法：
  python3 scripts/grep_watch.py --once              # 扫一轮（dry-run）
  python3 scripts/grep_watch.py --loop --interval 30 --kill
  python3 scripts/grep_watch.py --once --kill --allow-test
"""
import argparse
import datetime
import os
import re
import shlex
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "audit", "grep-watchdog.log")
STATE = os.path.join(ROOT, "state", "audit", "grep-watchdog-state.json")
PROTECTED_EXEC = {"dsh", "node", "ego", "ego lite", "ffmpeg", "ffprobe", "rg", "ripgrep", "python", "python3"}
TEST_MARK = "grep-watch-test"


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def log(line):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{now_iso()} {line}\n")


def etime_to_sec(s):
    s = (s or "").strip()
    if not s:
        return 0
    days = 0
    if "-" in s and ":" in s:
        d, s = s.split("-", 1)
        days = int(d)
    parts = [int(x) for x in s.split(":") if x.isdigit()]
    if len(parts) == 2:
        sec = parts[0] * 60 + parts[1]
    elif len(parts) == 3:
        sec = parts[0] * 3600 + parts[1] * 60 + parts[2]
    else:
        sec = parts[0] if parts else 0
    return days * 86400 + sec


def cwd_of(pid):
    try:
        r = subprocess.run(["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"],
                           capture_output=True, text=True, timeout=6)
        for line in r.stdout.splitlines():
            if line.startswith("n"):
                return line[1:]
    except Exception:
        pass
    return ""


def proc_table():
    r = subprocess.run(["ps", "-Ao", "pid=,ppid=,pcpu=,etime=,command="],
                       capture_output=True, text=True, timeout=20)
    out = []
    for line in r.stdout.splitlines():
        m = re.match(r"\s*(\d+)\s+(\d+)\s+([\d.]+)\s+(\S+)\s+(.*)$", line)
        if not m:
            continue
        pid, ppid, pcpu, et, cmd = m.groups()
        out.append({"pid": int(pid), "ppid": int(ppid), "pcpu": float(pcpu),
                    "etime": et, "etime_s": etime_to_sec(et), "cmd": cmd.strip()})
    return out


def classify(cmd, cwd, pcpu, etime_s, allow_test=False, min_etime=90, min_pcpu=60.0):
    """返回 (verdict, reason)。verdict: kill | find_log | ignore_reason 由外部判断。"""
    try:
        toks = shlex.split(cmd)
    except Exception:
        return "skip", "parse"
    if not toks:
        return "skip", "empty"
    exe = os.path.basename(toks[0])
    if exe in ("grep", "egrep"):
        kind = "grep"
    elif exe == "find":
        kind = "find"
    else:
        return "skip", "exe"
    if not allow_test and TEST_MARK in cmd:
        return "skip", "test_stub"
    if any(x in cmd for x in ("/grep_watch.py", "grep-watchdog")):
        return "skip", "self"
    args = toks[1:]
    flags = [a for a in args if a.startswith("-")]
    targets = [a for a in args if not a.startswith("-")]
    if kind == "grep":
        rec = any((not f.startswith("--") and ("r" in f[1:] or "R" in f[1:]))
                  or f in ("--recursive", "--dereference-recursive") for f in flags)
        bounded = any(f == "-I" or "I" in (f[1:] if not f.startswith("--") else "")
                      or f.startswith("--include") or f.startswith("--exclude")
                      or f.startswith("--binary-files") for f in flags)
        if not rec:
            return "skip", "grep_not_recursive"
        if bounded:
            return "skip", "grep_bounded(include/-I/exclude)"
        scope = any(t in (".", "./", content(), "content", "content/") or t.rstrip("/") in (".", "content", ROOT)
                    or t.startswith(ROOT + "/content") or t.startswith(ROOT + "/.") for t in targets)
        if not scope:
            return "skip", "grep_scope_not_root_or_content"
    else:
        # find：conservative — 只记不杀；有 -maxdepth / -path / -prune 算有边界
        bounded = any(f.startswith(("-maxdepth", "-mindepth", "-path", "-name", "-prune", "-regex", "-iregex"))
                      for f in flags)
        scope = any(t in (".", "./", "content", "content/") or t.startswith(ROOT + "/content") for t in targets)
        if bounded or not scope:
            return "skip", "find_bounded_or_other"
        return "find_log", "find_root_scan"
    if cwd and not (cwd == ROOT or cwd.startswith(ROOT + "/content")):
        return "skip", f"cwd_other({cwd})"
    if pcpu <= min_pcpu:
        return "skip", f"pcpu={pcpu}"
    if etime_s <= min_etime:
        return "skip", f"etime={etime_s}"
    return "kill", "hard_scan"


def content():
    return "content"


def state_load():
    try:
        import json
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {"kills": []}


def state_save(st):
    import json
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def run_once(kill=False, allow_test=False, verbose=True, min_etime=90, min_pcpu=60.0):
    procs = proc_table()
    by_pid = {p["pid"]: p for p in procs}
    killed = 0
    for p in procs:
        if p["pid"] == os.getpid():
            continue
        # 先按 exe 粗筛省 lsof
        try:
            exe = os.path.basename(shlex.split(p["cmd"])[0])
        except Exception:
            continue
        if exe not in ("grep", "egrep", "find"):
            continue
        cwd = cwd_of(p["pid"])
        verdict, reason = classify(p["cmd"], cwd, p["pcpu"], p["etime_s"], allow_test=allow_test, min_etime=min_etime, min_pcpu=min_pcpu)
        if verdict == "skip":
            if verbose and reason.startswith(("grep_bounded", "find")):
                pass
            continue
        parent = by_pid.get(p["ppid"], {})
        entry = (f"pid={p['pid']} ppid={p['ppid']} parent={parent.get('cmd','?')[:80]!r} "
                 f"etime={p['etime']} pcpu={p['pcpu']} cwd={cwd!r} verdict={verdict} reason={reason} "
                 f"cmd={p['cmd'][:300]!r}")
        if verdict == "find_log":
            log("FIND_LOG " + entry)
            if verbose:
                print("FIND_LOG", entry)
            continue
        # kill 候选：熔断
        st = state_load()
        hour_ago = time.time() - 3600
        recent = [k for k in st.get("kills", []) if k.get("at", 0) > hour_ago]
        if kill and len(recent) >= 5:
            log("BREAKER " + entry + " (kills_last_hour>=5 -> log-only)")
            print("BREAKER", entry)
            continue
        if not kill:
            log("DRY_IGNORE " + entry)
            print("DRY_IGNORE", entry)
            continue
        try:
            os.kill(p["pid"], signal.SIGTERM)
            time.sleep(2)
            try:
                os.kill(p["pid"], 0)
                os.kill(p["pid"], signal.SIGKILL)
            except ProcessLookupError:
                pass
            killed += 1
            st.setdefault("kills", []).append({"at": time.time(), "pid": p["pid"], "cmd": p["cmd"][:200]})
            state_save(st)
            log("KILLED " + entry)
            print("KILLED", entry)
        except ProcessLookupError:
            log("ALREADY_GONE " + entry)
        except Exception as e:
            log(f"KILL_ERR {e} " + entry)
    return killed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--interval", type=int, default=30)
    ap.add_argument("--kill", action="store_true", help="真杀（默认 dry-run 只记）")
    ap.add_argument("--allow-test", action="store_true", help="自测：允许匹配测试桩")
    ap.add_argument("--min-etime", type=int, default=90, help="自测可调低（默认 90s）")
    ap.add_argument("--min-pcpu", type=float, default=60.0, help="自测可调低（默认 60%%）")
    ap.add_argument("--alive-note", action="store_true", help="loop 模式每 10 分钟写一条 ALIVE")
    a = ap.parse_args()
    if a.once or not a.loop:
        n = run_once(kill=a.kill, allow_test=a.allow_test, min_etime=a.min_etime, min_pcpu=a.min_pcpu)
        print(f"scanned={a.kill and 'kill' or 'dry-run'} killed={n}")
        return 0
    last_alive = 0
    while True:
        try:
            run_once(kill=a.kill, allow_test=a.allow_test, min_etime=a.min_etime, min_pcpu=a.min_pcpu)
            if a.alive_note and time.time() - last_alive > 600:
                last_alive = time.time()
                log(f"ALIVE mode={'kill' if a.kill else 'dry-run'} pid={os.getpid()} interval={a.interval}")
        except Exception as e:
            log(f"LOOP_ERR {e}")
        time.sleep(a.interval)


if __name__ == "__main__":
    sys.exit(main())
