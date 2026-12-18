#!/usr/bin/env python3
"""dsh_postrestart_check.py 判据行为测试（2026-12-18 10:45 重启风暴事故回归）。

与 test_dsh_postrestart_check.py（纯函数单测）互补：这里 monkeypatch 系统查询，
锁定 main() 的**结论分类**，防止再次出现「把竞态/到点误判成 FAIL_NO_4096 / FAIL_WATCHER_DEAD」：
  C 稳定新 pid + 带 4096 + 看守已过 deadline → OK（EXPIRED_OK，不误报）
  D 看守 deadline 未到却不在 → FAIL_WATCHER_DEAD
  E 稳定新 pid 缺 4096 → FAIL_NO_4096（真失败，不吞）
  F1 观察窗内 pid 换了 → FAIL_RESTART_LOOP（含等待阶段选中的首个 pid）
  F2 restart.log 10 分钟 >=4 次 start → FAIL_RESTART_LOOP
  G 没有新 pid → FAIL_NO_RESTART
不真发告警、不写真实审计（--audit 指临时文件；不带 --alert）。
运行：python3 scripts/tests/test_dsh_postrestart_judgment.py
"""
import contextlib
import datetime
import importlib.util
import io
import os
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("postrestart_mod", str(REPO / "scripts" / "dsh_postrestart_check.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

TMP = tempfile.mkdtemp(prefix="postrestart-judge-")
FAILS = []


def check(name, cond, detail=""):
    if cond:
        print(f"PASS {name}")
    else:
        print(f"FAIL {name} {detail}")
        FAILS.append(name)


class Drive:
    def __init__(self, pid_seq, cmd="node --max-old-space-size=4096 /usr/local/bin/dsh --profile web",
                 watcher_alive=False, starts=0):
        self.pid_seq = pid_seq
        self.cmd = cmd
        self.watcher_alive = watcher_alive
        self.starts = starts

    def __enter__(self):
        self._saved = (m.list_dsh_pids, m.ps_info, m.recent_starts, m.run, m.tail, m.schedule_future)
        seq = self.pid_seq
        self.calls = 0

        def fake_pids():
            i = min(self.calls, len(seq) - 1)
            self.calls += 1
            return list(seq[i])

        def fake_info(pid):
            return {"pid": pid, "rss_mb": 123, "etime": "00:10", "cmd": self.cmd}

        def fake_run(cmd, timeout=15):
            if cmd and cmd[0] == "pgrep":
                return ("4321\n" if self.watcher_alive else "")
            return ""

        m.list_dsh_pids = fake_pids
        m.ps_info = fake_info
        m.recent_starts = lambda minutes=10: [datetime.datetime.now(datetime.timezone.utc)] * self.starts
        m.run = fake_run
        m.tail = lambda path, n=1: ["watch-line"]
        m.schedule_future = lambda: 7
        return self

    def __exit__(self, *exc):
        (m.list_dsh_pids, m.ps_info, m.recent_starts, m.run, m.tail, m.schedule_future) = self._saved


def run_main(old_pid, extra=None, settle=0, timeout=2):
    audit = os.path.join(TMP, f"audit-{time.time_ns()}.md")
    sys.argv = ["dsh_postrestart_check.py", "--old-pid", str(old_pid), "--timeout", str(timeout),
                "--settle", str(settle), "--watcher-pattern", "sph_login_recover.py",
                "--audit", audit, "--label", "test"] + (extra or [])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = m.main()
    return rc, buf.getvalue(), (open(audit).read() if os.path.exists(audit) else "")


# C. 稳定新 pid + 4096 + 看守到点正常退出 → OK
with Drive([[1, 42]]) as d:
    rc, out, audit = run_main(1, ["--watcher-deadline", "2020-01-01T00:00:00+00:00"])
check("C1 watcher expired => OK", rc == 0 and "结果=OK" in out and "EXPIRED_OK" in out, out[:200])
check("C2 audit written with 4096", "heap=--max-old-space-size=4096" in audit and "start 次数=0" in audit, audit[:200])

# D. 看守 deadline 未到却不在 → FAIL_WATCHER_DEAD
with Drive([[1, 42]]) as d:
    rc, out, audit = run_main(1, ["--watcher-deadline", "2999-01-01T00:00:00+00:00"])
check("D1 watcher missing before deadline => FAIL_WATCHER_DEAD", rc == 1 and "FAIL_WATCHER_DEAD" in out, out[:200])

# E. 稳定新 pid 缺 4096 → FAIL_NO_4096
with Drive([[1, 42]], cmd="node /usr/local/bin/dsh --profile web") as d:
    rc, out, audit = run_main(1)
check("E1 stable pid without 4096 => FAIL_NO_4096", rc == 1 and "FAIL_NO_4096" in out, out[:200])

# F1. 观察窗内 pid 换了（首个 pid 在 settle 前就消失也算）→ FAIL_RESTART_LOOP
with Drive([[1, 42], [1, 43], [1, 43]]) as d:
    rc, out, audit = run_main(1, settle=1, timeout=1)
check("F1 pid churn in settle => FAIL_RESTART_LOOP", rc == 1 and "FAIL_RESTART_LOOP" in out
      and "观测到 2 个 pid" in out, out[:240])

# F2. restart.log 10 分钟 >=4 次 start → FAIL_RESTART_LOOP（即使 pid/4096 都 OK）
with Drive([[1, 42]], starts=5) as d:
    rc, out, audit = run_main(1)
check("F2 >=4 starts/10min => FAIL_RESTART_LOOP", rc == 1 and "FAIL_RESTART_LOOP" in out, out[:200])

# G. 没有新 pid → FAIL_NO_RESTART
with Drive([[1]]) as d:
    rc, out, audit = run_main(1, timeout=1)
check("G1 no new pid => FAIL_NO_RESTART", rc == 1 and "FAIL_NO_RESTART" in out, out[:200])

print()
if FAILS:
    print(f"FAILED {len(FAILS)}: {FAILS}")
    sys.exit(1)
print("ALL POSTRESTART JUDGMENT TESTS PASSED")
