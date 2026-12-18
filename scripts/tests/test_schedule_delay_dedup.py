#!/usr/bin/env python3
"""heartbeat.check_schedule_delay 去重回归测试（2026-12-18 修：同一批积压每小时重复告警）。

只验证逻辑，不动真实 schedule/audit/告警：
  - 第一次见到迟到交付 → 告警 1 次，写 seen + audit；
  - 同一批再跑 → 0 告警、audit 不追加；
  - 出现新批次 → 只报新增项，历史积压计入 backlog；
  - 旧 audit 已存在而 seen 不存在 → 先用 audit 做种，不补发旧积压；
  - 告警发送失败 → 不标记 seen，下一轮重试。
运行：python3 scripts/tests/test_schedule_delay_dedup.py
"""
import importlib.util
import json
import os
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("heartbeat_mod", str(REPO / "scripts" / "heartbeat.py"))
hb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hb)

TMP = Path(tempfile.mkdtemp(prefix="sched-delay-test-"))
HOME = TMP / "home"
os.environ["HOME"] = str(HOME)
(HOME / ".dsh" / "storages").mkdir(parents=True, exist_ok=True)
PROJ = TMP / "proj"
(PROJ / "state" / "audit").mkdir(parents=True, exist_ok=True)

hb.ROOT = str(PROJ)
hb.STATE = str(PROJ / "state")
hb.LOG = str(PROJ / "state" / "heartbeat.log")
hb.DEDUP = str(PROJ / "state" / "heartbeat-dedup.json")
hb.SCHEDULE_DELAY_SEEN = str(PROJ / "state" / "schedule-delay-seen.json")

alerts = []
logs = []
hb.alert = lambda key, title, body, quiet, ttl=None: (alerts.append((key, title, body)) or True)
hb.say = lambda msg, quiet: logs.append(msg)

SCHED = HOME / ".dsh" / "storages" / "schedule.json"
AUDIT = PROJ / "state" / "audit" / "2026-12-18-schedule-delay.json"


def task(title, sa, de, status="active"):
    return {"status": status, "record": {"title": title},
            "lastDelivery": {"scheduledAt": sa, "deliveredAt": de}}


def write_sched(tasks):
    json.dump({"tables": {"tasks": tasks}}, open(SCHED, "w", encoding="utf-8"), ensure_ascii=False)


def run():
    alerts.clear()
    logs.clear()
    hb.check_schedule_delay(quiet=True)
    return list(alerts), list(logs)


def reset():
    for p in (AUDIT, Path(hb.SCHEDULE_DELAY_SEEN), Path(hb.DEDUP)):
        if p.exists():
            p.unlink()


# 0) 无迟到 → 不告警
reset()
write_sched({"a": task("T0", "2026-12-18T12:00:00.000Z", "2026-12-18T12:00:30.000Z")})
a, l = run()
assert a == [] and "schedule-delay: 0（scheduled→delivered ≤10min）" in l[0], (a, l)
print("PASS 0: on-time -> no alert")

# 1) 首批迟到（模拟 12-18 07:09 积压）→ 告警 1 次，写 seen + audit
reset()
write_sched({
    "a": task("每日数据复盘（22:00）", "2026-12-17T22:00:00.000Z", "2026-12-18T07:09:25.845Z"),
    "b": task("视频生产（23:30 开始）", "2026-12-17T23:30:00.000Z", "2026-12-18T07:09:23.184Z"),
})
a, l = run()
assert len(a) == 1 and "新增 2 项" in a[0][1] and "最大 549.4min" in a[0][1], a
assert a[0][0].startswith("schedule-delay:")
assert Path(hb.SCHEDULE_DELAY_SEEN).exists()
aud = json.load(open(AUDIT, encoding="utf-8"))
assert len(aud) == 1 and len(aud[0]["new_late"]) == 2 and aud[0]["backlog_already_alerted"] == 0, aud
print("PASS 1: first batch alerts once:", a[0][1])

# 2) 同一批再跑 → 0 新告警、audit 不追加
a, l = run()
assert a == [] and any("0 新增" in x and "历史积压 2 项已告警过" in x for x in l), (a, l)
assert len(json.load(open(AUDIT, encoding="utf-8"))) == 1
print("PASS 2: same batch silent:", l[0])

# 3) 新批次出现（模拟 10:50–13:03 重启风暴的 12:30/12:00 任务）→ 只报新增
write_sched({
    "a": task("每日数据复盘（22:00）", "2026-12-17T22:00:00.000Z", "2026-12-18T07:09:25.845Z"),
    "b": task("视频生产（23:30 开始）", "2026-12-17T23:30:00.000Z", "2026-12-18T07:09:23.184Z"),
    "c": task("每日发布-12:30（搞笑）", "2026-12-18T12:30:00.000Z", "2026-12-18T13:01:43.623Z"),
})
a, l = run()
assert len(a) == 1 and "新增 1 项" in a[0][1] and "历史积压 2 项已告警" in a[0][1], a
assert "每日发布-12:30" in a[0][2] and "每日数据复盘" not in a[0][2], a[0][2]
aud = json.load(open(AUDIT, encoding="utf-8"))
assert len(aud) == 2 and len(aud[-1]["new_late"]) == 1 and aud[-1]["backlog_already_alerted"] == 2, aud[-1]
print("PASS 3: new batch alerts only new item:", a[0][1])

# 4) 旧 audit 已存在、seen 缺失 → 自动做种，不补发旧积压
reset()
write_sched({"a": task("旧积压任务", "2026-12-17T22:00:00.000Z", "2026-12-18T07:09:25.845Z")})
AUDIT.parent.mkdir(parents=True, exist_ok=True)
json.dump([{"checked_at": "2026-12-18T08:46:52", "late": [
    {"delay_min": 549.4, "title": "旧积压任务", "scheduledAt": "2026-12-17T22:00:00.000Z",
     "deliveredAt": "2026-12-18T07:09:25.845Z"}]}], open(AUDIT, "w", encoding="utf-8"), ensure_ascii=False)
a, l = run()
assert a == [] and any("0 新增" in x for x in l), (a, l)
print("PASS 4: legacy audit auto-seeded, no duplicate alert")

# 5) 告警发送失败 → 不标记 seen，下轮重试
reset()
write_sched({"a": task("重试任务", "2026-12-18T12:30:00.000Z", "2026-12-18T13:01:43.623Z")})
saved = hb.alert
hb.alert = lambda *a, **k: False
a, l = run()
assert a == [] and any("未成功发出" in x for x in l), (a, l)
assert not Path(hb.SCHEDULE_DELAY_SEEN).exists() or "重试任务" not in json.load(
    open(hb.SCHEDULE_DELAY_SEEN, encoding="utf-8")).get("seen", {})
hb.alert = saved
a, l = run()
assert len(a) == 1 and "新增 1 项" in a[0][1], a
print("PASS 5: failed alert retried next cycle:", a[0][1])

print("ALL SCHEDULE_DELAY DEDUP TESTS PASSED")
