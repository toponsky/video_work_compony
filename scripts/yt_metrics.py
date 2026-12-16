#!/usr/bin/env python3
"""YouTube 指标抓取（2026-12-16 CFO 定 B：ego 只读 Studio；不点任何按钮）。

背景：YouTube OAuth refresh token 12-09 起失效（HTTP 400）→ YouTube 数据 7 天没入库（见
      state/incidents/2026-12-16-youtube-collect-dead.md）；ep1 的 48h AVD、D-20261216-11 的
      「12h 播放<100 / 48h AVD<60s」判死线都需要 YouTube 口径数据。

用法：python3 scripts/yt_metrics.py [--dry]
产出：state/youtube-metrics.json
      {"captured_at": "...", "url": "...", "rows":[{duration,title,visibility,date,state,views,comments}], "note": ...}
      抓不到 → {"captured_at", "error", "note": "未核（不许猜）"}
**只读**：goto Studio「Channel content」页 → 读 ytcp-video-row 的文本；不点击、不上传、不修改。
AVD/平均观看% 目前需 Studio「Analytics → Content」逐条看（页面为重渲染表格，未解析）→ 该字段标「未核」。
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
const spaces = await listTaskSpaces();
const pick = spaces.find((s) => /youtube|yt/i.test(s.name || "")) || spaces[0];
const task = pick ? await taskSpace(pick.id) : null;
const p = (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));
await p.goto("https://studio.youtube.com/").catch(() => {});
await p.waitForTimeout(6000);
await p.goto("https://studio.youtube.com/channel/UCSZVSRqRCDL1VPnAU42Bi5w/videos/upload").catch(() => {});
await p.waitForTimeout(14000);
const url = await p.evaluate(() => location.href).catch(() => "");
const rows = await p.evaluate(() => {
  const vis = new Set(["Public", "Unlisted", "Private"]);
  const out = [];
  document.querySelectorAll("ytcp-video-row").forEach((el) => {
    const lines = ((el.innerText || "")).split("\n").map((s) => s.trim()).filter(Boolean);
    if (!lines.length) return;
    const dur = /^\d+:\d+$/.test(lines[0]) ? lines[0] : "";
    const title = lines[1] || "";
    let vi = lines.findIndex((l) => vis.has(l));
    const rec = {duration: dur, title: title};
    if (vi >= 0) {
      rec.visibility = lines[vi];
      rec.date = lines[vi + 1] || "";
      rec.state = lines[vi + 2] || "";
      rec.views = lines[vi + 3] || "";
      rec.comments = lines[vi + 4] || "";
    }
    out.push(rec);
  });
  return out;
});
console.log("YT_URL:" + url);
console.log("YT_ROWS:" + JSON.stringify(rows));
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now().isoformat(timespec="seconds")
    rec = {"captured_at": now, "source": "ego_studio_readonly", "rows": [], "avd": "未核（需 Studio Analytics → Content 逐条看）"}
    out = ""
    try:
        r = subprocess.run(["ego-browser", "nodejs"], input=JS, capture_output=True, text=True, timeout=200)
        out = (r.stdout or "") + "\n" + (r.stderr or "")
    except Exception as e:
        rec["error"] = f"ego 调用失败：{str(e)[:120]}"
    m = re.search(r"YT_URL:(\S*)", out)
    if m:
        rec["url"] = m.group(1)
    mr = re.search(r"YT_ROWS:(.*)", out)
    rows = []
    if mr:
        try:
            rows = json.loads(mr.group(1).strip())
        except Exception:
            rows = []
    if rows:
        rec["rows"] = rows
        rec["note"] = "ego Studio 只读（Channel content 表）；views = Studio 该行 Views 列；AVD 未核"
    else:
        rec.setdefault("error", "没抓到 ytcp-video-row（未登录 / 超时 / Studio 结构变化）")
        rec["note"] = "未核（不猜）"
    if a.dry:
        print(json.dumps({"captured_at": rec["captured_at"], "url": rec.get("url"),
                          "n_rows": len(rows), "sample": rows[:2], "error": rec.get("error")},
                         ensure_ascii=False)[:900])
    else:
        json.dump(rec, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"WROTE {OUT}｜captured_at={now}｜rows={len(rows)}｜error={rec.get('error', '-')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
