#!/usr/bin/env python3
"""YouTube 指标抓取（2026-12-16 CFO 定 B：ego 只读 Studio；不点任何按钮）。

背景：YouTube OAuth refresh token 12-09 起失效（HTTP 400）→ YouTube 数据 7 天没入库（incident 2026-12-16-youtube-collect-dead）；
      ep1 48h AVD、D-20261216-11 的「12h 播放<100 / 48h AVD<60s」判死线都需要 YouTube 口径数据。

用法：python3 scripts/yt_metrics.py [--dry]
产出：state/youtube-metrics.json  {"captured_at": "...", "url": "...", "rows":[...], "raw_text": "...", "note": "..."}
     抓不到（未登录/超时/页面结构变化）→ {"captured_at", "error": "...", "note": "未核（不许猜）"}
**只读**：只 goto + evaluate(innerText)，不点击、不上传、不修改。
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "state", "youtube-metrics.json")

JS = r'''
const PROFILE_NAME = "视频翻拍公司";
const wanted = (await profiles()).find((x) => x.name === PROFILE_NAME);
const wantId = wanted ? wanted.id : "Profile 2";
const spaces = await listTaskSpaces();
const pick = spaces.find((s) => s.profileId === wantId && /youtube|yt/i.test(s.name || ""))
  || spaces.find((s) => s.profileId === wantId);
const task = pick ? await taskSpace(pick.id) : await taskSpace("youtube-studio", { profileId: wantId });
const p = (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));
await p.goto("https://studio.youtube.com/").catch(() => {});
await p.waitForTimeout(11000);
let url = "";
try { url = await p.evaluate(() => location.href); } catch (e) { url = ""; }
let txt = "";
try { txt = await p.evaluate(() => (document.body ? document.body.innerText : "")); } catch (e) { txt = ""; }
console.log("YT_URL:" + url);
console.log("YT_TEXT_START");
console.log((txt || "").slice(0, 30000));
console.log("YT_TEXT_END");
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now().isoformat(timespec="seconds")
    rec = {"captured_at": now, "source": "ego_studio_readonly", "rows": []}
    try:
        r = subprocess.run(["ego-browser", "nodejs"], input=JS, capture_output=True, text=True, timeout=180)
        out = (r.stdout or "") + "\n" + (r.stderr or "")
    except Exception as e:
        rec["error"] = f"ego 调用失败：{str(e)[:120]}"
        out = ""
    m = re.search(r"YT_URL:(\S*)", out)
    if m:
        rec["url"] = m.group(1)
    mt = re.search(r"YT_TEXT_START\n(.*?)\nYT_TEXT_END", out, re.S)
    txt = mt.group(1) if mt else ""
    rec["raw_text_len"] = len(txt)
    if not txt.strip():
        rec.setdefault("error", "Studio 页面没有可取文本（未登录 / 超时 / 选择器失效）")
        rec["note"] = "未核（不猜）：需要 ego 会话已登 YouTube Studio"
    else:
        # 只做**可判定的最少解析**：找「点击率 / CTR」「平均观看时长」「平均观看百分比」等行，取紧随其后的值
        # （Studio 结构会变 → 解析不到就留 raw_text，标 need_parse；核心是 captured_at + 原文可回溯）
        lines = [l.strip() for l in txt.splitlines() if l.strip()]
        rec["raw_text"] = "\n".join(lines[:400])
        picked = {}
        keys = ["观看次数", "views", "平均观看时长", "平均观看百分比", "点击率", "曝光次数", "impressions",
                "average view duration", "Average view duration", "Average percentage viewed", "CTR"]
        for i, l in enumerate(lines):
            for k in keys:
                if l == k or l.startswith(k):
                    for nxt in lines[i + 1:i + 4]:
                        if nxt and not any(x in nxt for x in ["观看", "平均", "点击", "曝光", "views"]):
                            picked.setdefault(k, nxt)
                            break
        rec["fields"] = picked
        if not picked:
            rec["note"] = "抓到页面文本但未解析出指标（Studio 结构改动？）→ 未核；raw_text 可人工核"
        else:
            rec["note"] = "ego Studio 只读抓取（值来自页面文本；AVD=平均观看时长）"
    if a.dry:
        print(json.dumps({k: rec[k] for k in ("captured_at", "url", "raw_text_len", "error", "fields", "note") if k in rec},
                         ensure_ascii=False))
    else:
        json.dump(rec, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"WROTE {OUT}｜captured_at={now}｜text_len={rec.get('raw_text_len', 0)}｜error={rec.get('error', '-')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
