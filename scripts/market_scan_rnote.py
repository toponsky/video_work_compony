#!/usr/bin/env python3
"""小红书漫剧/短剧市场扫描（rnote.dev 蒲公英内容广场）。

为什么用蒲公英而不是搜索页：
  - 搜索页只给赞藏评，**没有播放量**；蒲公英的 noteInfo 带 readNum（阅读/播放）、videoDuration、fansNum
  - 榜单是「近 N 日热门」，比搜索页综合排序更接近「现在什么最火」

用法：
  export RN_KEY=sk-xxx
  python3 scripts/market_scan_rnote.py --keywords 漫剧,AI漫剧 --days 7 --pages 3 \
      --out research/xhs-comic-hot-<date>.json

计费：$0.02/次（蒲公英接口），脚本结束打印调用数，并把本次花费按 7.2 折成人民币
记进中台成本台账（category=rnote）。
"""
import argparse, json, os, ssl, sys, time, urllib.error, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = ssl.create_default_context()

BASE = "https://rnote.dev"
TZ = ZoneInfo("Europe/Dublin")
CALLS = {"n": 0, "billed": 0}
KEY = (os.environ.get("RN_KEY") or os.environ.get("RNOTE_KEY") or "").strip()
if not KEY:
    sys.exit("缺 RN_KEY 环境变量（rnote API key，不入库、不写文件）")


def call(path, body=None, retries=6):
    """蒲公英接口偶发 503（服务暂时不可用，billed=false），退避重试。"""
    data = json.dumps(body or {}).encode()
    for i in range(retries):
        CALLS["n"] += 1
        r = urllib.request.Request(BASE + path, data=data, method="POST",
                                   headers={"X-API-Key": KEY, "Accept": "application/json",
                                            "Content-Type": "application/json",
                                            "User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(r, timeout=60, context=CTX) as x:
                d = json.loads(x.read().decode())
            if d.get("billed"):
                CALLS["billed"] += 1
            return d
        except urllib.error.HTTPError as e:
            if e.code in (503, 502, 504):
                time.sleep(5 + i * 2)
                continue
            if e.code in (401, 402, 403):
                sys.exit(f"鉴权/余额问题 HTTP {e.code}：{e.read(200).decode(errors='replace')[:200]}")
            time.sleep(3)
        except Exception:
            time.sleep(3)
    return {"_error": "retry exhausted"}


def square(kw, days, pages, page_size=34):
    """蒲公英·内容广场（榜 1 = 小红书热门），按关键词过滤。"""
    out = []
    for page in range(1, pages + 1):
        d = call("/api/v2/pgy/content/square",
                 {"biz_type": 1, "page_num": page, "page_size": page_size,
                  "search_word": kw, "date_range": days})
        if d.get("_error"):
            print(f"  ! {kw} p{page}: {d['_error']}", flush=True)
            break
        # 结构：data.data(noteList) —— 两层 data 是这家的固定包法
        nl = (((d.get("data") or {}).get("data") or {}).get("noteList")) or []
        if not nl:
            break
        for it in nl:
            n, u = it.get("noteInfo") or {}, it.get("userInfo") or {}
            out.append({
                "keyword": kw,
                "note_id": n.get("noteId"),
                "title": (n.get("title") or "").strip().replace("\n", " "),
                "read": int(n.get("readNum") or 0),
                "like": int(n.get("likeNum") or 0),
                "fav": int(n.get("favNum") or 0),
                "cmt": int(n.get("cmtNum") or 0),
                "dur_s": n.get("videoDuration") or 0,
                "publish": n.get("notePublishTime"),
                "note_type": n.get("noteType"),
                "url": n.get("noteLink"),
                "author": u.get("nickName"),
                "author_id": u.get("userId"),
                "fans": int(u.get("fansNum") or 0),
            })
        time.sleep(0.6)
    return out


def log_cost(note):
    """把本次消耗记进 /api/cost（measured）。失败只告警，不阻塞扫描。"""
    usd = CALLS["billed"] * 0.02
    if usd <= 0:
        return
    now = datetime.now(TZ)
    body = {"ts": now.isoformat(), "day": now.date().isoformat(), "category": "rnote",
            "item": f"rnote · {now.date().isoformat()} {now:%H:%M} {note}", "amount_cny": round(usd * 7.2, 3),
            "detail": f"{CALLS['billed']} 次蒲公英调用，${usd:.2f} × 7.2", "source": "measured"}
    req = urllib.request.Request("http://192.168.178.132:8080/api/cost",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=6).read()
        print(f"已记成本 ¥{usd*7.2:.2f}（rnote）")
    except Exception as e:
        print(f"⚠️ 成本未记账：{e}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keywords", required=True, help="逗号分隔")
    ap.add_argument("--days", type=int, default=7, choices=[3, 7, 14, 30])
    ap.add_argument("--pages", type=int, default=3, help="每关键词页数（每页 34）")
    ap.add_argument("--out", default=None)
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()

    kws = [k.strip() for k in a.keywords.split(",") if k.strip()]
    rows = []
    for kw in kws:
        print(f"[pgy] {kw} …", flush=True)
        got = square(kw, a.days, a.pages)
        print(f"   → {len(got)} 条", flush=True)
        rows += got

    seen, uniq = set(), []
    for r in rows:
        if r["note_id"] in seen:
            continue
        seen.add(r["note_id"]); uniq.append(r)

    print(f"\n总数 {len(rows)} → 去重 {len(uniq)}｜调用 {CALLS['n']} 次（计费 {CALLS['billed']}，约 ${CALLS['billed']*0.02:.2f}）\n")

    uniq.sort(key=lambda r: -r["read"])
    print(f"{'阅读':>9} {'赞':>8} {'藏':>8} {'时长':>6} {'粉丝':>8} {'赞/粉':>7}  标题")
    for r in uniq[:a.top]:
        ratio = f"{r['like']/r['fans']:.1f}" if r["fans"] else "-"
        print(f"{r['read']:>9} {r['like']:>8} {r['fav']:>8} {r['dur_s']:>5}s {r['fans']:>8} {ratio:>7}  "
              f"{(r['author'] or '?')[:10]} / {r['title'][:38]}")

    log_cost("square " + ",".join(kws))

    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump({"scanned_at": datetime.now(TZ).isoformat(), "keywords": kws, "days": a.days,
                   "calls": CALLS["n"], "billed": CALLS["billed"], "items": uniq},
                  open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"\n写入 {a.out}")


if __name__ == "__main__":
    main()
