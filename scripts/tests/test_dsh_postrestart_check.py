#!/usr/bin/env python3
"""单测：scripts/dsh_postrestart_check.py 的纯函数/解析逻辑（2026-12-18 10:45 事故修复件）。

只测不依赖真实 DSH/launchd 的部分：parse_iso / recent_starts / tail / schedule_future / ps_info。
真实重启核对由执行人按 checklist 跑 `python3 scripts/dsh_postrestart_check.py --old-pid ...`。
"""
import datetime
import importlib.util
import json
import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("dsh_postrestart_check", ROOT / "scripts" / "dsh_postrestart_check.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

# 1) parse_iso
assert m.parse_iso("2026-12-18T12:15:03+00:00").hour == 12
assert m.parse_iso("2026-12-18T12:15:03Z").tzinfo is not None
assert m.parse_iso("2026-12-18T12:15:03").tzinfo is not None  # 无时区按 UTC
assert m.parse_iso("bad") is None and m.parse_iso("") is None
print("PASS 1: parse_iso Z/offset/naive/invalid")

# 2) recent_starts：只计最近 N 分钟的 `start-dsh.sh (launchd) start`，忽略 exit/其他行
tmp = tempfile.mkdtemp(prefix="postrestart-test-")
old = m.RESTART_LOG
try:
    now = m.utcnow()
    fmt = lambda dt: dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    log = os.path.join(tmp, "restart.log")
    with open(log, "w", encoding="utf-8") as f:
        f.write(f"=== {fmt(now - datetime.timedelta(minutes=30))} start-dsh.sh (launchd) start ===\n")
        f.write(f"=== {fmt(now - datetime.timedelta(minutes=3))} start-dsh.sh (launchd) start ===\n")
        f.write(f"=== {fmt(now - datetime.timedelta(minutes=2))} start-dsh.sh (launchd) start ===\n")
        f.write(f"=== {fmt(now - datetime.timedelta(minutes=2))} start-dsh.sh exit rc=1 pid=1 ===\n")
        f.write("garbage line\n")
    m.RESTART_LOG = log
    got = m.recent_starts(10)
    assert len(got) == 2, len(got)
    assert len(m.recent_starts(1)) == 0
    print("PASS 2: recent_starts counts only in-window launchd starts")

    # 3) tail：跳过空行，取最后 N 行
    t = os.path.join(tmp, "t.txt")
    open(t, "w", encoding="utf-8").write("a\n\nb\nc\n\n")
    assert m.tail(t, 1) == ["c"] and m.tail(t, 2) == ["b", "c"]
    assert m.tail(os.path.join(tmp, "missing"), 1) == []
    print("PASS 3: tail last-n + missing file")

    # 4) schedule_future：只数 active 且 scheduledAt 在未来的任务
    sched = os.path.join(tmp, "schedule.json")
    future = (now + datetime.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    past = (now - datetime.timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    json.dump({"tables": {"tasks": {
        "a": {"status": "active", "record": {"scheduledAt": future}},
        "b": {"status": "active", "record": {"scheduledAt": past}},
        "c": {"status": "done", "record": {"scheduledAt": future}},
        "d": {"status": "active", "record": {}},
    }}}, open(sched, "w"))
    old_s = m.SCHEDULE
    m.SCHEDULE = sched
    try:
        assert m.schedule_future() == 1, m.schedule_future()
    finally:
        m.SCHEDULE = old_s
    print("PASS 4: schedule_future counts only active future tasks")
finally:
    m.RESTART_LOG = old

# 5) ps_info：本进程可读；不存在的 pid 返回 None（不抛异常）
info = m.ps_info(os.getpid())
assert info and info["pid"] == os.getpid() and "cmd" in info and info["rss_mb"] > 0
assert m.ps_info(2 ** 22 - 1) is None
print("PASS 5: ps_info atomic read / dead pid -> None")

# 6) 模块可编译且 list_dsh_pids 返回 list
assert isinstance(m.list_dsh_pids(), list)
print("PASS 6: list_dsh_pids returns list")

print("ALL DSH_POSTRESTART_CHECK TESTS PASSED")
