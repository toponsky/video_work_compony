#!/usr/bin/env python3
"""把各部门会话里 Owner 最近的指令抽出来，供 standup 交叉核对部门自报。

用法：
  python3 scripts/dept_digest.py            # 最近 24 小时
  python3 scripts/dept_digest.py --hours 48
只读，不改任何文件。
"""
import argparse, glob, json, os, re, time

DEPTS = {
    "市场部": "session-a3e51eca-763f-4066-ba67-9e767395f32b",
    "产品部": "session-9ad42e24-025d-4aea-99ba-d2b162880145",
    "开发部": "session-9bed8730-c7c9-4a4e-b62e-9bf62c9476ef",
    "IT部":   "session-149b13cc-3d8a-4f7d-a162-26a2f5dbd9d5",
    "财务部": "session-94e8bc23-1cc1-4038-b432-5ec266fa3c33",
}
CACHE = os.path.expanduser("~/.dsh/storages/session_projcache/sessions")

def load(sid):
    p = os.path.join(CACHE, f"{sid}.json")
    if not os.path.exists(p): return None
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return None

def digest(sid, hours):
    d = load(sid)
    if not d: return None
    rows = (d.get("record") or {}).get("rows") or {}
    to = (rows.get("turnOutline") or {}).get("val") or {}
    turns = to.get("turns") or []
    cutoff = time.time() - hours * 3600
    mt = os.path.getmtime(os.path.join(CACHE, f"{sid}.json"))
    out = []
    for t in turns[-12:]:
        pr = (t.get("prompt") or "").strip()
        rs = (t.get("response") or "").strip()
        if not pr: continue
        out.append({"turn": t.get("turn"), "prompt": pr[:220], "reply": rs[:220]})
    return {"mtime": mt, "turns": out, "total": len(turns)}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--hours", type=float, default=24.0)
    a = ap.parse_args()
    print(f"# 部门指令摘要（最近 {a.hours:g} 小时）\n")
    for name, sid in DEPTS.items():
        d = digest(sid, a.hours)
        if not d:
            print(f"## {name}（{sid[:13]}…）— 读不到会话文件\n"); continue
        print(f"## {name} · 共 {d['total']} 轮 · 文件更新 {time.strftime('%m-%d %H:%M', time.localtime(d['mtime']))}")
        for t in d["turns"][-4:]:
            print(f"  - Owner #{t['turn']}: {t['prompt'][:160]}")
        print()

if __name__ == "__main__":
    main()
