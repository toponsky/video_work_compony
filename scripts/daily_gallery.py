#!/usr/bin/env python3
"""每日成片页 v2：把当天**所有生产物**按故事线汇成一页（剧本/分镜/提示词/静帧/逐镜片段/成片），
带时间戳，传到中台 /videos/stories/<北京日期>/。

用法：
  python3 scripts/daily_gallery.py                    # 今天（北京日）
  python3 scripts/daily_gallery.py --day 2026-12-02
  python3 scripts/daily_gallery.py --no-upload        # 只生成本地包

体积控制（Pi 是 SD 卡，不能塞原片）：
  成片/片段 → H.264 720p 预览（约 1/8 体积）；静帧 → JPEG 1080 宽；
  剧本、分镜、提示词 → 直接嵌在 HTML 里（不占空间）。

分组：manju-* → 漫剧；mv*/song → 音乐 MV；*-w0* → 职场；*-i0* → 生活真相；compare-*/volc → 平台对照；其余 drama → 真人线。
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "content/output")
GALLERY = os.path.join(ROOT, "content/gallery")
PI = "pi5@192.168.178.132"
REMOTE = "/opt/videostats/data/assets/videos/stories"
URL = "http://192.168.178.132:8080/videos/stories"


def beijing_day():
    return (dt.datetime.utcnow() + dt.timedelta(hours=8)).date().isoformat()


def window(day):
    start = dt.datetime.fromisoformat(day + "T00:00:00") - dt.timedelta(hours=8)
    return start.timestamp(), (start + dt.timedelta(days=1)).timestamp()


def fresh(p, w):
    try:
        return w[0] <= os.path.getmtime(p) < w[1]
    except OSError:
        return False


def classify(slug):
    s = slug.lower()
    # 2026-12-07 起 slug 变成「日期-线-编号-名」：20261207-mv05-zhouyi / 20261207-i10-egg
    # 先把日期前缀剥掉，后面的编号规则才认得出来
    s = re.sub(r"^\d{8}[-_]", "", s)
    if "manju" in s:
        return "manju"
    if s.startswith("mv") or "song" in s or re.search(r"(^|[-_])mv\d+", s):
        return "mv"
    if "volc" in s or "compare" in s:
        return "compare"
    if "work" in s or re.search(r"(^|[-_])w\d\d", s):      # day21-w01 / 20261204-w25
        return "work"
    if "insight" in s or re.search(r"(^|[-_])i\d\d", s):    # day21-i01 / 20261207-i10
        return "insight"
    if "comedy" in s or re.search(r"(^|[-_])c\d\d", s):     # 20261207-c01-diet（搞笑）
        return "comedy"
    return "drama"


SECTIONS = {
    "insight": ("新线《生活里的小真相》", "信息差反转：4 镜 / 14–16 秒，第 3 镜给画面证据"),
    "comedy": ("搞笑线", "生活段子，41 秒左右的短剧"),
    "work": ("职场线《办公室那点事》", "同一结构换人群"),
    "drama": ("真人线（含 60 秒连载）", "婆媳冲突短剧 / 连载"),
    "manju": ("漫剧 · 古风宅斗 + 女性复仇《赤金缠丝镯》", "每集 18 镜 / 约 3 分钟"),
    "mv": ("音乐 MV", "原创歌 + 数字人 + 多机位"),
    "compare": ("平台对照（本地 / RunningHub / 火山）", "同一素材，不同平台的观感与成本"),
}


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def preview_video(src, dst, short_side=720):
    """转 720p 预览（竖屏按短边 720）；已存在且比源新就跳过。"""
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return True
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height", "-of", "csv=p=0", src])
    try:
        w, h = [int(x) for x in (r.stdout.strip().split(",")[:2])]
    except Exception:
        w, h = 1080, 1920
    if h >= w:
        vf = f"scale=-2:{short_side}"
    else:
        vf = f"scale={short_side}:-2"
    has_audio = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                     "stream=index", "-of", "csv=p=0", src]).stdout.strip() != ""
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", vf,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p"]
    if has_audio:
        cmd += ["-c:a", "aac", "-b:a", "96k"]
    else:
        cmd += ["-an"]
    cmd += ["-movflags", "+faststart", dst]
    run(cmd)
    return os.path.exists(dst)


def preview_still(src, dst, width=1080):
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return True
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", f"scale={width}:-2", "-q:v", "4", dst])
    return os.path.exists(dst)


def find_spec(slug):
    if "manju" in slug.lower():
        cand = os.path.join(ROOT, "content/day18/m-ep01-final.json")
        if os.path.exists(cand):
            try:
                return cand, json.load(open(cand, encoding="utf-8"))
            except Exception:
                pass
    for p in glob.glob(os.path.join(ROOT, "content/day*/*.json")):
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if d.get("slug") == slug:
            return p, d
    return None, None


def esc(s):
    return (str(s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def spec_block(slug):
    p, d = find_spec(slug)
    if not d:
        return ""
    shots = d.get("shots") or []
    rows = []
    for i, s in enumerate(shots, 1):
        rows.append(
            f"<tr><td>{i}</td><td>{esc(s.get('line',''))}</td>"
            f"<td>{esc(s.get('action') or s.get('camera') or '')[:80]}</td>"
            f"<td>{s.get('sec','')}</td></tr>")
    prompts = []
    for i, s in enumerate(shots, 1):
        pr = (s.get("compose") or {}).get("prompt") or s.get("subject") or ""
        neg = (s.get("compose") or {}).get("neg") or ""
        prompts.append(f"<details><summary>镜 {i} 提示词</summary><pre>{esc(pr)}</pre>"
                       + (f"<pre class='neg'>NEG: {esc(neg)}</pre>" if neg else "") + "</details>")
    return (f"<details class='spec'><summary>剧本 / 分镜（{len(shots)} 镜）：{esc(d.get('hook',''))}</summary>"
            f"<p class='sub'>类型 {esc(d.get('type',''))} ｜ 结尾钩子 {esc(d.get('end_hook',''))} ｜ "
            f"底牌 {esc(d.get('reveal_line',''))}</p>"
            f"<table><tr><th>#</th><th>台词</th><th>动作 / 运镜</th><th>秒</th></tr>{''.join(rows)}</table>"
            f"<div class='prompts'>{''.join(prompts)}</div></details>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=None)
    ap.add_argument("--no-upload", action="store_true")
    a = ap.parse_args()
    day = a.day or beijing_day()
    w = window(day)
    pkg = os.path.join(GALLERY, day)
    os.makedirs(pkg, exist_ok=True)

    stories = {}   # (k, slug) -> dict
    for slug in sorted(os.listdir(OUT)):
        d = os.path.join(OUT, slug)
        if not os.path.isdir(d) or slug in ("pub", "manju-ep01"):
            continue
        final = os.path.join(d, "final.mp4")
        stills = sorted(glob.glob(os.path.join(d, "stills", "*.png")))
        clips = sorted(glob.glob(os.path.join(d, "clips", "*.mp4")))
        has = (os.path.exists(final) and fresh(final, w)) or any(fresh(s, w) for s in stills)
        if not has:
            continue
        k = classify(slug)
        sd = os.path.join(pkg, k, slug)
        os.makedirs(sd, exist_ok=True)
        item = {"slug": slug, "k": k, "final": None, "stills": [], "clips": [], "ts": 0}
        if os.path.exists(final) and fresh(final, w):
            dst = os.path.join(sd, "final.mp4")
            if preview_video(final, dst):
                item["final"] = os.path.basename(dst)
                item["ts"] = max(item["ts"], os.path.getmtime(final))
        for s in stills:
            if not fresh(s, w):
                continue
            dst = os.path.join(sd, os.path.basename(s).replace(".png", ".jpg"))
            if preview_still(s, dst):
                item["stills"].append(os.path.basename(dst))
                item["ts"] = max(item["ts"], os.path.getmtime(s))
        for c in clips:
            if not fresh(c, w):
                continue
            dst = os.path.join(sd, os.path.basename(c))
            if preview_video(c, dst):
                item["clips"].append(os.path.basename(dst))
                item["ts"] = max(item["ts"], os.path.getmtime(c))
        stories[(k, slug)] = item

    # 漫剧三版
    mr = os.path.join(OUT, "manju-ep01")
    if os.path.isdir(mr):
        for style in ("A", "B", "C"):
            f = os.path.join(mr, style, "final.mp4")
            stills = sorted(glob.glob(os.path.join(mr, style, "s*.png")))
            clips = sorted(glob.glob(os.path.join(mr, style, "clips", "*.mp4")))
            if not (os.path.exists(f) and fresh(f, w)):
                continue
            slug = f"manju-ep01-{style}"
            sd = os.path.join(pkg, "manju", slug)
            os.makedirs(sd, exist_ok=True)
            item = {"slug": slug, "k": "manju", "final": None, "stills": [], "clips": [], "ts": 0}
            dst = os.path.join(sd, "final.mp4")
            if preview_video(f, dst):
                item["final"] = os.path.basename(dst)
                item["ts"] = os.path.getmtime(f)
            for s in stills:
                dst = os.path.join(sd, os.path.basename(s).replace(".png", ".jpg"))
                if preview_still(s, dst, 720):
                    item["stills"].append(os.path.basename(dst))
            for c in clips[:18]:
                dst = os.path.join(sd, os.path.basename(c))
                if preview_video(c, dst, 540):
                    item["clips"].append(os.path.basename(dst))
            stories[("manju", slug)] = item

    # 平台对照
    for cmpdir in sorted(glob.glob(os.path.join(ROOT, "reviews", "compare-*"))):
        if not os.path.isdir(cmpdir):
            continue
        for f in sorted(os.listdir(cmpdir)):
            p = os.path.join(cmpdir, f)
            if not os.path.isfile(p) or not fresh(p, w):
                continue
            sd = os.path.join(pkg, "compare")
            os.makedirs(sd, exist_ok=True)
            if f.endswith((".mp4", ".gif")):
                dst = os.path.join(sd, f)
                if f.endswith(".mp4"):
                    preview_video(p, dst, 540)
                else:
                    shutil.copy2(p, dst)
            elif f.endswith(".png"):
                dst = os.path.join(sd, f.replace(".png", ".jpg"))
                preview_still(p, dst, 720)

    # HTML
    blocks = []
    for k, (title, sub) in SECTIONS.items():
        group = {s: v for (kk, s), v in stories.items() if kk == k}
        extras = sorted(glob.glob(os.path.join(pkg, k, "*"))) if os.path.isdir(os.path.join(pkg, k)) else []
        if not group and not extras:
            continue
        h = [f'<section><h2>{esc(title)}</h2><p class="sub">{esc(sub)}</p>']
        for slug, it in sorted(group.items(), key=lambda x: -x[1]["ts"]):
            ts = time.strftime("%m-%d %H:%M", time.localtime(it["ts"])) if it["ts"] else ""
            h.append(f'<div class="story"><h3>{esc(slug)} <span class="meta">{ts}</span></h3>')
            if it["final"]:
                h.append(f'<div class="card"><div class="name">成片</div>'
                         f'<video controls preload="none" src="{k}/{esc(slug)}/{esc(it["final"])}"></video></div>')
            if it["stills"]:
                h.append('<details><summary>分镜静帧（%d 张）</summary><div class="grid">' % len(it["stills"]))
                for s in it["stills"]:
                    h.append(f'<a href="{k}/{esc(slug)}/{esc(s)}" target="_blank"><img loading="lazy" src="{k}/{esc(slug)}/{esc(s)}"></a>')
                h.append("</div></details>")
            if it["clips"]:
                h.append('<details><summary>逐镜片段（%d 段）</summary><div class="grid">' % len(it["clips"]))
                for c in it["clips"]:
                    h.append(f'<div class="clip"><video controls preload="none" src="{k}/{esc(slug)}/{esc(c)}"></video>'
                             f'<div class="name">{esc(c)}</div></div>')
                h.append("</div></details>")
            h.append(spec_block(slug))
            h.append("</div>")
        if k == "compare" and extras:
            h.append('<div class="grid">')
            for p in extras:
                n = os.path.basename(p)
                if n.endswith((".mp4", ".gif")):
                    h.append(f'<div class="clip"><video controls preload="none" src="compare/{esc(n)}"></video><div class="name">{esc(n)}</div></div>')
                elif n.endswith(".jpg"):
                    h.append(f'<a href="compare/{esc(n)}" target="_blank"><img loading="lazy" src="compare/{esc(n)}"></a>')
            h.append("</div>")
        h.append("</section>")
        blocks.append("\n".join(h))

    total = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(pkg) for f in fs)
    html = f"""<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>成片页 · {day}</title>
<style>
body{{background:#111;color:#eee;font-family:-apple-system,"PingFang SC",sans-serif;margin:0;padding:20px}}
h1{{font-size:22px}} h2{{font-size:18px;margin-top:30px;border-left:4px solid #e8b04b;padding-left:10px}}
h3{{font-size:15px;color:#ddd;margin:14px 0 8px}} .meta{{color:#777;font-size:12px;font-weight:400}}
.sub{{color:#999;font-size:13px;margin:4px 0 10px}}
.story{{border:1px solid #222;border-radius:8px;padding:12px;margin-bottom:16px}}
.card,.clip{{display:inline-block;vertical-align:top;margin:0 12px 12px 0;width:240px}}
.clip video{{width:240px}} .clip .name{{font-size:11px;color:#888}}
.name{{font-size:13px;color:#ddd;margin-bottom:6px}}
video,img{{width:240px;border-radius:6px;background:#000}}
.grid{{display:flex;flex-wrap:wrap;gap:8px}}
.grid img{{width:150px}}
details{{margin:8px 0}} summary{{cursor:pointer;color:#e8b04b;font-size:13px}}
table{{border-collapse:collapse;font-size:12px;margin-top:8px}}
td,th{{border:1px solid #2a2a2a;padding:4px 8px;text-align:left;vertical-align:top}}
pre{{white-space:pre-wrap;font-size:11px;color:#aaa;background:#000;padding:8px;border-radius:4px}}
.neg{{color:#a55}} .foot{{color:#666;font-size:12px;margin-top:30px}}
</style></head><body>
<h1>{day} 成片页</h1>
<p class="sub">生成 {time.strftime('%Y-%m-%d %H:%M')} · {len(stories)} 个故事 · 共 {total/2**20:.0f} MB</p>
{''.join(blocks)}
<p class="foot">入口：<a style="color:#e8b04b" href="{URL}/{day}/">{URL}/{day}/</a></p>
</body></html>"""
    open(os.path.join(pkg, "index.html"), "w", encoding="utf-8").write(html)
    print(f"本地：{pkg} · {len(stories)} 故事 · {total/2**20:.0f} MB")
    if a.no_upload:
        return
    subprocess.run(["ssh", "-o", "ConnectTimeout=10", PI, f"mkdir -p {REMOTE}"], check=True)
    subprocess.run(["scp", "-q", "-r", pkg, f"{PI}:{REMOTE}/"], check=True)
    print(f"线上：{URL}/{day}/")


if __name__ == "__main__":
    main()
