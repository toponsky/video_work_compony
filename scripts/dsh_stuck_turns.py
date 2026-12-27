#!/usr/bin/env python3
"""DSH 卡住会话看门狗（CFO 2026-12-25 批；12-26 起）：检测「open turn >10min」→ 告警，提醒发 steer。

背景：2026-12-25 20:09 受控重启打断执行会话 turn 402 → open turn；queued 消息不会唤醒；
直到 23:33 一条 **steer** 才让 DSH 发 session/end-seed→turn/start 恢复（GPU 空 3.5h）。
规则（只读；不自动 steer——避免打断大 turn/长渲染）：
  - 取 mtime 6h 内、transcript 末尾 300 条事件；
  - 若末尾已 turn/end（closed）→ 跳过；
  - 若末尾有未 settled 的 job（job/registered 无 job/settled）→ 视为在忙（长渲染/工具）→ 跳过；
  - 若最后一个 tool/call 是 wait_agent（等输入，正常）→ 跳过；
  - 否则若最后事件距今 > 600s → 判为「疑似卡 open turn」→ 告警（同一会话 60min 内不重复）。
用法：python3 scripts/dsh_stuck_turns.py [--dry]
"""
import argparse
import datetime
import glob
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.expanduser("~/.dsh/sessions")
STATE = os.path.join(ROOT, "state", "audit", "stuck-turns-state.json")
LOG = os.path.join(ROOT, "state", "audit", "stuck-turns.log")
MIN_AGE = 600
REALERT = 3600


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        open(LOG, "a", encoding="utf-8").write(datetime.datetime.now().isoformat(timespec="seconds") + " " + msg + "\n")
    except Exception:
        pass


def tail_events(f, n=300):
    try:
        out = subprocess.run(f"zstd -dc '{f}' | tail -n {n}", shell=True, capture_output=True, text=True, timeout=120).stdout
    except Exception:
        return []
    evs = []
    for ln in out.splitlines():
        try:
            evs.append(json.loads(ln))
        except Exception:
            pass
    return evs


def is_candidate(f, now):
    evs = tail_events(f)
    if not evs:
        return None
    last = evs[-1]
    age = now - (last.get("time", 0) / 1000.0)
    t = last.get("type")
    if t == "turn/end":
        return None
    # 未 settled job → 在忙
    jobs = {}
    for o in evs:
        d = o.get("data") or {}
        jid = d.get("jobId")
        if not jid:
            continue
        if o.get("type") == "job/registered":
            jobs[jid] = True
        elif o.get("type") == "job/settled":
            jobs.pop(jid, None)
    if jobs:
        return None
    # pending tool/call
    if t == "tool/call":
        nm = (last.get("data") or {}).get("name")
        if nm == "wait_agent":
            return None  # 等输入（正常）
        if any(o.get("type") == "tool/result" and (o.get("data") or {}).get("toolCallId") == (last.get("data") or {}).get("callId") for o in evs):
            return None  # 已有结果（时序竞态）；否则可能是卡住的 tool
    if age < MIN_AGE:
        return None
    if t in ("job/settled", "step/end", "session/end-seed", "session/end", "workspace/changes"):
        return None
    return {"ts": last.get("time", 0) / 1000.0, "type": t, "age_min": age / 60.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = time.time()
    cands = []
    for f in glob.glob(os.path.join(BASE, "*", "session-*", "session.v4.jsonl.zstd")):
        try:
            if now - os.path.getmtime(f) > 6 * 3600 + 3600:
                continue  # mtime 超 6h 的不看（当时长渲染/换日）
        except Exception:
            continue
        sid = os.path.basename(os.path.dirname(f))
        c = is_candidate(f, now)
        if c:
            cands.append((sid, c))
    st = {}
    try:
        st = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        pass
    # 已恢复的会话清 state
    cur = {s for s, _ in cands}
    for s in list(st):
        if s not in cur:
            st.pop(s, None)
    fresh = []
    for sid, c in cands:
        last = float((st.get(sid) or {}).get("last_alert") or 0)
        if now - last >= REALERT:
            fresh.append((sid, c))
    lines = []
    for sid, c in cands:
        when = datetime.datetime.fromtimestamp(c["ts"]).strftime("%H:%M")
        lines.append(f"{sid[:20]} 最后活动 {when}（{c['type']}，{c['age_min']:.0f}min）")
    log(f"candidates={len(cands)} fresh={len(fresh)} :: " + "; ".join(lines))
    if a.dry:
        print(f"CANDIDATES {len(cands)}: " + "; ".join(lines))
        return 0
    if fresh:
        body = ("疑似卡 open turn：" + "；".join(lines) +
                "。queued 消息不会唤醒，恢复法=对该会话发一条 **steer**（delivery=steer），不要重启会话/DSH；"
                "watchdog 不自动 steer（避免打断大 turn）。")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "normal",
                            "--title", "会话卡 open turn（需发 steer）", "--body", body],
                           capture_output=True, text=True, timeout=240)
        log(f"ALERT rc={r.returncode} {(r.stdout or '')[:120]}")
        for sid, c in fresh:
            st[sid] = {"last_alert": now, "last_ts": c["ts"], "type": c["type"], "age_min": round(c["age_min"], 1)}
    try:
        json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
    print(f"stuck_turns candidates={len(cands)} fresh={len(fresh)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
