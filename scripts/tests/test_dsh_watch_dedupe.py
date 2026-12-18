#!/usr/bin/env python3
"""dsh_watch.py 重启去重回归测试（2026-12-18：09:29「刚重启」重复告警修复）。

只验证状态机，不动真实进程/日志/告警：
  - pid 变化 → 报一次「DSH web 重启了」；
  - 同一 pid 在随后 10 分钟内的轮次 → 不再报「DSH web 刚重启」；
  - 状态为空时首次见到刚起的进程 → 补报一次「刚重启」，之后同 pid 不重复；
  - 再次换 pid → 再报一次「重启了」。
运行：python3 scripts/tests/test_dsh_watch_dedupe.py
"""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DW = str(REPO / "scripts" / "dsh_watch.py")
spec = importlib.util.spec_from_file_location("dsh_watch_mod", DW)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

tmp = Path(tempfile.mkdtemp(prefix="dsh-watch-test-"))
m.LOG = str(tmp / "watch.log")
m.STATE = str(tmp / "watch-state.json")
m.WEBLOG = str(tmp / "web.log")
m.RESTARTLOG = str(tmp / "restart.log")
m.SCHED = str(tmp / "schedule.json")
Path(m.WEBLOG).write_text("", encoding="utf-8")
Path(m.SCHED).write_text("{}", encoding="utf-8")

sent = []


def fake_notify(level, title, body):
    sent.append((level, title))


m.notify = fake_notify

PROC = {"pid": 0, "etime": "00:00", "rss_mb": 1000.0, "cmd": "dsh --profile web"}
m.dsh_proc = lambda: dict(PROC)


def run(pid, etime, rss=1000.0, argv=("--once",)):
    PROC.update(pid=pid, etime=etime, rss_mb=rss)
    sys.argv = ["dsh_watch.py", *argv]
    sent.clear()
    rc = m.main()
    assert rc == 0, rc
    return list(sent)


# 1) pid 变化（90 → 100）→ 报一次「重启了」
Path(m.STATE).write_text(json.dumps({"pid": 90, "checked_at": "2026-12-18T09:18:55"}), encoding="utf-8")
s = run(100, "00:53")
assert len(s) == 1 and "DSH web 重启了" in s[0][1], s
st = json.load(open(m.STATE, encoding="utf-8"))
assert st["restart_alerted_pid"] == 100, st
print("PASS 1: pid change alerts once:", s)

# 2) 同一 pid，10 分钟内后续轮次 → 不再报「刚重启」（旧版会重复报）
s = run(100, "05:59")
assert s == [], s
print("PASS 2: same pid within 10min no repeat")

# 3) etime 超过 10 分钟 → 无告警
s = run(100, "11:09")
assert s == [], s
print("PASS 3: etime>10min no alert")

# 4) 换成 pid 200 → 再报一次「重启了」
#    （清掉 last_alert 模拟距上次 >30min，否则同级同题 30min 去重会按设计压制）
st = json.load(open(m.STATE, encoding="utf-8"))
st["last_alert"] = {}
json.dump(st, open(m.STATE, "w", encoding="utf-8"), ensure_ascii=False)
s = run(200, "00:10")
assert len(s) == 1 and "DSH web 重启了" in s[0][1] and "100 → 200" in s[0][1], s
print("PASS 4: next pid change alerts again:", s)

# 5) pid 200 后续轮次 → 不再报
s = run(200, "00:40")
assert s == [], s
print("PASS 5: new pid no repeat")

# 6) 空状态首次见到刚起的进程（watcher 刚装/刚醒）→ 补报一次「刚重启」，之后不重复
Path(m.STATE).unlink()
s = run(300, "00:20")
assert len(s) == 1 and "DSH web 刚重启" in s[0][1], s
s = run(300, "05:20")
assert s == [], s
print("PASS 6: first-sight young process alerts once, then silent")

print("ALL DSH_WATCH DEDUPE TESTS PASSED")
