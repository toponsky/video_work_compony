#!/usr/bin/env python3
"""dsh_watch.py 重启风暴检测回归测试（2026-12-18 10:50–13:03 事故：launchctl submit 每 10s kickstart）。

只验证逻辑，不动真实进程/日志/告警：
  - restart_storm 只数最近 10 分钟的 start-dsh.sh 启动；
  - 10 分钟 ≥4 次 → 报「DSH 重启循环」；
  - 单次计划重启 → 不误报。
运行：python3 scripts/tests/test_dsh_watch_restart_storm.py
"""
import datetime
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("dsh_watch_mod", str(REPO / "scripts" / "dsh_watch.py"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

TMP = Path(tempfile.mkdtemp(prefix="dsh-storm-test-"))
m.LOG = str(TMP / "watch.log")
m.STATE = str(TMP / "watch-state.json")
m.WEBLOG = str(TMP / "web.log")
m.RESTARTLOG = str(TMP / "restart.log")
m.SCHED = str(TMP / "schedule.json")
Path(m.WEBLOG).write_text("", encoding="utf-8")
Path(m.SCHED).write_text("{}", encoding="utf-8")

sent = []
m.notify = lambda level, title, body: sent.append((level, title, body))
PROC = {"pid": 100, "etime": "20:00", "rss_mb": 1000.0, "cmd": "dsh --profile web"}
m.dsh_proc = lambda: dict(PROC)


def line(dt_utc):
    return f"=== {dt_utc:%Y-%m-%dT%H:%M:%S}Z start-dsh.sh (launchd) start ===\n"


def write_restart(offsets_min):
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    Path(m.RESTARTLOG).write_text(
        "".join(line(now - datetime.timedelta(minutes=x)) for x in offsets_min), encoding="utf-8")


def run_main(offsets_min):
    write_restart(offsets_min)
    sys.argv = ["dsh_watch.py", "--once"]
    sent.clear()
    rc = m.main()
    assert rc == 0, rc
    return list(sent)


# 1) 最近 10 分钟 5 次 + 20 分钟前 3 次 → 只数 5 次
write_restart([1, 2, 3, 4, 5, 20, 21, 22])
hits = m.restart_storm()
assert len(hits) == 5, hits
print("PASS 1: restart_storm counts only last 10min:", len(hits))

# 2) 风暴 → 报「DSH 重启循环」
Path(m.STATE).write_text(json.dumps({"pid": 100, "checked_at": "2026-12-18T10:44:00"}), encoding="utf-8")
s = run_main([1, 2, 3, 4, 5])
storm = [x for x in s if "DSH 重启循环" in x[1]]
assert len(storm) == 1 and storm[0][0] == "urgent", s
# 标题固定（次数在正文）：alert.py 按 level|title 去重，标题带次数会让每轮都绕过去重。
assert storm[0][1] == "DSH 重启循环（最近 10 分钟）", storm[0][1]
assert "启动 5 次" in storm[0][2], storm[0][2]
assert "launchctl remove" in storm[0][2] and "submit" in storm[0][2], storm[0][2]
print("PASS 2: storm alerts:", storm[0][1])

# 3) 单次计划重启 → 不报风暴
Path(m.STATE).write_text(json.dumps({"pid": 100, "checked_at": "2026-12-18T10:44:00"}), encoding="utf-8")
s = run_main([2])
assert not [x for x in s if "DSH 重启循环" in x[1]], s
print("PASS 3: single restart -> no storm alert")

# 4) 恰好 4 次 → 报（阈值 4）
Path(m.STATE).write_text(json.dumps({"pid": 100, "checked_at": "2026-12-18T10:44:00"}), encoding="utf-8")
s = run_main([1, 3, 5, 7])
assert len([x for x in s if "DSH 重启循环" in x[1]]) == 1, s
print("PASS 4: 4 starts -> storm alert")

print("ALL DSH_WATCH RESTART STORM TESTS PASSED")
