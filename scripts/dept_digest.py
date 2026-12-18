#!/usr/bin/env python3
"""把各部门会话里 Owner 最近的原话抽出来，供 standup 交叉核对部门自报。

用法：
  python3 scripts/dept_digest.py            # 最近 24 小时
  python3 scripts/dept_digest.py --hours 48
  python3 scripts/dept_digest.py --limit 20
只读，不改任何文件。

2026-12-10 修四个缺陷（Owner 指令）：
  1. DEPTS 补 R&D 组；
  2. --hours 真正按消息时间过滤（旧版算了 cutoff 却没用）；
  3. 纳入 steer / 插话消息（Owner 消息统一从 `agent/inbox/spliced` 取，
     普通消息与 next-step steer 都在这里，旧版只读 turn 起始 prompt，会漏）；
  4. 输出真实消息序号（event seq + 时间），不再把「轮次号」当 Owner 序号。
数据源：原始会话记录 ~/.dsh/sessions/*/<sid>/session.v4.jsonl.zstd（zstd 流式解压）；
        找不到时回退到 session_projcache（只含 turn 起始 prompt，会漏 steer，输出会标注）。
"""
import argparse, glob, json, os, subprocess, time

DEPTS = {
    "市场部": "session-a3e51eca-763f-4066-ba67-9e767395f32b",
    "产品部": "session-9ad42e24-025d-4aea-99ba-d2b162880145",
    "开发部": "session-9bed8730-c7c9-4a4e-b62e-9bf62c9476ef",
    "IT部":   "session-149b13cc-3d8a-4f7d-a162-26a2f5dbd9d5",
    "财务部": "session-94e8bc23-1cc1-4038-b432-5ec266fa3c33",
    "R&D组":  "session-ff065aa9-2694-43c4-8817-9ed16ac0e453",
    "审查部": "session-9a82955c-c225-4f93-a412-37e699116332",
}
SESS_ROOT = os.path.expanduser("~/.dsh/sessions")
PROJCACHE = os.path.expanduser("~/.dsh/storages/session_projcache/sessions")
# 只认 Owner 真人消息；tool-session / tool-jobs / schedule 是 agent 转述或定时任务，不算 Owner 原话
OWNER_SOURCES = {"user"}


def transcript_path(sid):
    hits = glob.glob(os.path.join(SESS_ROOT, "*", sid, "session.v4.jsonl.zstd"))
    return hits[0] if hits else None


def read_events(path):
    """流式解压 zstd JSONL，逐行 yield 事件。"""
    p = subprocess.Popen(["zstd", "-dc", path], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace")
    try:
        for line in p.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception:
                continue
    finally:
        p.stdout.close()
        p.wait()


def owner_messages_from_transcript(path, cutoff_ms):
    out, seen = [], set()
    for e in read_events(path):
        if e.get("type") != "agent/inbox/spliced":
            continue
        t = e.get("time") or 0
        if t < cutoff_ms:
            continue
        for m in (e.get("data") or {}).get("inserted") or []:
            if m.get("role") != "user":
                continue
            if (m.get("source") or {}).get("kind") not in OWNER_SOURCES:
                continue
            txt = "".join(c.get("text", "") for c in (m.get("content") or [])
                          if c.get("type") == "text").strip()
            if not txt:
                continue
            key = (e.get("seq"), txt[:120])
            if key in seen:
                continue
            seen.add(key)
            out.append({"seq": e.get("seq"), "time": t, "text": txt})
    out.sort(key=lambda x: (x["time"], x["seq"] or 0))
    return out


def owner_messages_fallback(sid, cutoff_ms):
    """旧缓存回退：只有 turn 起始 prompt，无时间戳、无 steer；用文件 mtime 估算。"""
    p = os.path.join(PROJCACHE, f"{sid}.json")
    if not os.path.exists(p):
        return None
    d = json.load(open(p, encoding="utf-8"))
    to = ((d.get("record") or {}).get("rows") or {}).get("turnOutline") or {}
    turns = (to.get("val") or {}).get("turns") or []
    out = []
    for t in turns:
        pr = (t.get("prompt") or "").strip()
        if pr:
            out.append({"seq": t.get("seq"), "time": 0, "text": pr})
    return out, os.path.getmtime(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=24.0)
    ap.add_argument("--limit", type=int, default=12, help="每个部门最多列几条")
    a = ap.parse_args()
    cutoff_ms = (time.time() - a.hours * 3600) * 1000
    now_s = time.strftime("%Y-%m-%d %H:%M")
    print(f"# 部门指令摘要（最近 {a.hours:g} 小时 · 生成 {now_s} · 只取 Owner 真人消息 source=user）\n")

    for name, sid in DEPTS.items():
        tp = transcript_path(sid)
        if tp:
            msgs = owner_messages_from_transcript(tp, cutoff_ms)
            print(f"## {name} · Owner {len(msgs)} 条（窗口内，含 steer）")
            if not msgs:
                print("  - （窗口内没有 Owner 消息）")
            for i, m in enumerate(msgs[-a.limit:], start=1):
                ts = time.strftime("%m-%d %H:%M", time.localtime(m["time"] / 1000)) if m["time"] else "?"
                txt = " ".join(m["text"].split())[:160]
                print(f"  - Owner #{i}（seq={m['seq']} {ts}）：{txt}")
            print()
            continue

        fb = owner_messages_fallback(sid, cutoff_ms)
        if fb is None:
            print(f"## {name} — 读不到会话记录（无 transcript 也无 projcache）\n")
            continue
        msgs, mt = fb
        print(f"## {name} — ⚠ 原始记录缺失，回退 projcache（只含 turn 起始 prompt，会漏 steer）")
        print(f"   文件更新 {time.strftime('%m-%d %H:%M', time.localtime(mt))}，共 {len(msgs)} 条 prompt")
        for i, m in enumerate(msgs[-a.limit:], start=1):
            txt = " ".join(m["text"].split())[:160]
            print(f"  - Owner #{i}（seq={m['seq']}）：{txt}")
        print()


if __name__ == "__main__":
    main()
