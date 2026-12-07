#!/usr/bin/env python3
"""市场扫描：按关键词抓平台笔记/视频，按互动量排，用于「这个赛道有多大」类判断。

用法（token 只从环境变量读，不落盘）：
  TIKHUB_TOKEN=... python3 scripts/market_scan_xhs.py --keywords 漫剧,AI漫剧 --pages 2 --out research/x.json

设计意图：
  - 只做「读」：抓搜索页的公开字段（标题/作者/赞藏评/时长/发布时间），不抓用户隐私
  - 按次计费（约 $0.007/次），每次调用都计数并打印，方便 CFO 记配额
  - 输出 JSON 给后续分析，同时打印一张人看的摘要表
"""
import argparse, json, os, ssl, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = ssl.create_default_context()

BASE = "https://api.tikhub.io"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
TZ = ZoneInfo("Europe/Dublin")
CALLS = {"n": 0}
TOKEN = (os.environ.get("TIKHUB_TOKEN") or "").strip()
if not TOKEN:
    sys.exit("缺 TIKHUB_TOKEN 环境变量")
if not TOKEN.lower().startswith("bearer "):
    TOKEN = "Bearer " + TOKEN


def call(path, params=None, retries=8):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    last = None
    for _ in range(retries):
        CALLS["n"] += 1
        req = urllib.request.Request(url, headers={
            "Authorization": TOKEN, "Accept": "application/json", "User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=45, context=CTX) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code in (402, 401, 403):   # 余额/鉴权问题，重试没意义
                break
        except Exception as e:
            last = str(e)
        time.sleep(4)   # tikhub 小红书接口偶发 400「Request failed. Please retry.」，实测第 3 次能通
    return {"_error": last}


def num(v):
    try:
        if isinstance(v, (int, float)):
            return float(v)
        t = "".join(c for c in str(v) if c.isdigit() or c == ".")
        return float(t) if t else 0.0
    except Exception:
        return 0.0


def dur_fmt(v):
    if v is None:
        return 0.0
    t = str(v).strip()
    if ":" in t:
        try:
            sec = 0.0
            for p in t.split(":"):
                sec = sec * 60 + float(p)
            return round(sec, 1)
        except ValueError:
            return 0.0
    return round(num(t) / (1000.0 if num(t) > 600 else 1.0), 1)


def scan_xhs(kw, pages):
    out, sid, srid = [], "", ""
    for page in range(1, pages + 1):
        d = call("/api/v1/xiaohongshu/app_v2/search_notes",
                 {"keyword": kw, "page": page, "search_id": sid, "search_session_id": srid})
        if d.get("_error") or d.get("code") != 200:
            print(f"  ! xhs「{kw}」p{page} 失败: {d.get('_error') or d.get('code')}", flush=True)
            break
        data = d["data"]["data"]
        sid = data.get("search_id") or sid
        srid = data.get("search_session_id") or srid
        items = data.get("items") or []
        if not items:
            break
        for cell in items:
            n = cell.get("note") or cell
            u = n.get("user") or {}
            out.append({
                "keyword": kw, "note_id": n.get("id"),
                "title": (n.get("title") or n.get("desc") or "").strip().replace("\n", " ")[:110],
                "author": u.get("nickname"), "author_id": u.get("userid"),
                "likes": int(num(n.get("liked_count"))), "comments": int(num(n.get("comments_count"))),
                "collects": int(num(n.get("collected_count"))), "shares": int(num(n.get("shared_count"))),
                "duration_s": dur_fmt(n.get("video_duration")),
                "type": n.get("type") or ("video" if n.get("video_duration") else "note"),
                "published_at": datetime.fromtimestamp((n.get("timestamp") or 0) / 1000.0, TZ).isoformat()
                if n.get("timestamp") else None,
            })
        time.sleep(1.2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keywords", required=True, help="逗号分隔")
    ap.add_argument("--pages", type=int, default=2)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    kws = [k.strip() for k in a.keywords.split(",") if k.strip()]
    rows = []
    for kw in kws:
        print(f"[xhs] {kw} …", flush=True)
        got = scan_xhs(kw, a.pages)
        print(f"  → {len(got)} 条", flush=True)
        rows += got

    # 去重（同一篇被多个关键词搜到，保留首次）
    seen, uniq = set(), []
    for r in rows:
        if r["note_id"] in seen:
            continue
        seen.add(r["note_id"]); uniq.append(r)

    uniq.sort(key=lambda r: -(r["likes"] + r["collects"] * 2))
    print(f"\n总数 {len(rows)} → 去重 {len(uniq)}｜tikhub 调用 {CALLS['n']} 次（约 ${CALLS['n']*0.007:.2f}）\n")
    print(f"{'赞':>7} {'藏':>7} {'评':>6} {'时长':>6}  作者 / 标题")
    for r in uniq[:30]:
        print(f"{r['likes']:>7} {r['collects']:>7} {r['comments']:>6} {r['duration_s']:>6.0f}s  "
              f"{(r['author'] or '?')[:12]} / {r['title'][:44]}")

    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump({"scanned_at": datetime.now(TZ).isoformat(), "keywords": kws,
                   "calls": CALLS["n"], "items": uniq},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"\n写入 {a.out}")


if __name__ == "__main__":
    main()
