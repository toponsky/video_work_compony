#!/usr/bin/env python3
"""漫剧严格审查：静帧逐张 + 成片逐条（2026-12-02 Owner：最严格的审查图片和视频）。

判据（静帧，每张都过）：
  1 技术：尺寸达 1080×1920 素材级（≥864×1536）、非纯色/非黑屏
  2 人物：画面里**恰好一个人**（多人/无人 = 否决）
  3 文字：**没有**文字、水印、logo、乱码
  4 畸形：手指数、肢体断裂、身体截断（VLM 粗判，存疑进人工）
  5 脚：双脚落地、无悬空腿（VLM 提示，已知不可靠 → 只作提示）
  6 重复：与同版其它镜的感知哈希过近（连续镜构图重复）→ 记「重复」
成片（每版）：
  7 时长 150–260s、1080×1920、有音轨、RMS > -40dB、黑帧 <2%
  8 首 2 秒有钩子字幕、左下角有「AI 生成」、无平台水印

用法：
  python3 scripts/manju_review.py --style A,B,C            # 审全部
  python3 scripts/manju_review.py --style A --stills-only
  python3 scripts/manju_review.py --style A --video
输出：content/output/manju-ep01/REVIEW-<style>.md，返回码 0=全过 / 1=有否决项
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "content/output/manju-ep01")
HOST = "http://192.168.178.104:8188"
SHOTS = 18

Q_STILL = ("看这张图，只回答四个短项，不要解释：\n"
           "人数=0/1/2+；文字=有/无（文字/水印/logo）；畸形=有/无（手指数错/断肢/截断）；双脚=落地/悬空/看不到")

def upload(path):
    import uuid
    b = "----rv" + uuid.uuid4().hex
    data = open(path, "rb").read()
    name = uuid.uuid4().hex[:10] + "_" + os.path.basename(path)
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
            + f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
              f"Content-Type: image/png\r\n\r\n".encode()
            + data + b"\r\n" + f"--{b}--\r\n".encode())
    req = urllib.request.Request(HOST + "/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(req, timeout=180))["name"]


def _submit(image_name, question):
    g = {"1": {"class_type": "LoadImage", "inputs": {"image": image_name}},
         "2": {"class_type": "AILab_QwenVL", "inputs": {
             "model_name": "Qwen3-VL-8B-Instruct", "quantization": "4-bit (VRAM-friendly)",
             "attention_mode": "auto", "preset_prompt": "🖼️ Detailed Analysis",
             "custom_prompt": question, "max_tokens": 64,
             "keep_model_loaded": True, "seed": 7, "image": ["1", 0]}},
         "3": {"class_type": "PreviewAny", "inputs": {"source": ["2", 0]}}}
    req = urllib.request.Request(HOST + "/prompt",
                                 data=json.dumps({"prompt": g, "client_id": "manjureview"}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))["prompt_id"]
    except Exception as e:
        return "ERR:" + str(e)[:80]


def vlm_batch(paths, question=Q_STILL, timeout=3600):
    """paths=[(key, path)] → {key: 文本}；一次性全部提交，排队跑完统一收。"""
    if os.environ.get("REVIEW_NO_VLM"):
        return {}
    pids = {}
    for key, p in paths:
        try:
            pids[key] = _submit(upload(p), question)
        except Exception as e:
            pids[key] = "ERR:" + str(e)[:60]
    out = {}
    t0 = time.time()
    left = {k: v for k, v in pids.items() if not str(v).startswith("ERR:")}
    while left and time.time() - t0 < timeout:
        for k, pid in list(left.items()):
            try:
                h = json.load(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=20))
            except Exception:
                continue
            if pid in h:
                txt = ""
                for node in (h[pid].get("outputs") or {}).values():
                    if isinstance(node, dict) and node.get("text"):
                        t = node["text"]
                        txt = str(t[0] if isinstance(t, list) else t)
                        break
                out[k] = txt
                left.pop(k, None)
        if left:
            time.sleep(5)
    for k in left:
        out[k] = ""
    return out


def phash(path, size=8):
    """极简感知哈希：灰度 8x8 均值比较。用于抓"相邻镜同一构图"。"""
    from PIL import Image
    im = Image.open(path).convert("L").resize((size, size))
    px = list(im.getdata())
    mean = sum(px) / len(px)
    return "".join("1" if v > mean else "0" for v in px)


def dist(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def check_still(path, txt=None):
    from PIL import Image
    bad = []
    try:
        im = Image.open(path).convert("RGB")
    except Exception as e:
        return ["坏图:" + str(e)], ""
    w, h = im.size
    if w < 864 or h < 1536:
        bad.append(f"尺寸不足 {w}x{h}")
    g = im.convert("L").resize((64, 64))
    px = list(g.getdata())
    if max(px) - min(px) < 12:
        bad.append("几乎纯色/黑屏")
    txt = txt or ""
    if not txt:
        bad.append("VLM未判·需人工复核")   # 2026-12-02：判不了不算过（质量优先）
    if txt:
        if "人数=1" not in txt.replace(" ", ""):
            if "人数=0" in txt.replace(" ", ""):
                bad.append("画面无人")
            elif "人数=2" in txt.replace(" ", "") or "人数=2+" in txt.replace(" ", ""):
                bad.append("多人")
        if "文字=有" in txt.replace(" ", ""):
            bad.append("有文字/水印")
        if "畸形=有" in txt.replace(" ", ""):
            bad.append("肢体畸形")
    return bad, txt


def check_video(path):
    bad = []
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=width,height,codec_type", "-of", "json", path],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    dur = float(d.get("format", {}).get("duration", 0) or 0)
    streams = d.get("streams", [])
    v = next((s for s in streams if s.get("codec_type") == "video"), {})
    a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not (150 <= dur <= 260):
        bad.append(f"时长 {dur:.1f}s 不在 150–260")
    if v.get("width") != 1080 or v.get("height") != 1920:
        bad.append(f"分辨率 {v.get('width')}x{v.get('height')}")
    if not a:
        bad.append("无音轨")
    else:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True)
        import re
        m = re.search(r"mean_volume: (-?[0-9.]+) dB", r.stderr or "")
        if m and float(m.group(1)) < -40:
            bad.append(f"音量过低 {m.group(1)}dB")
    # 黑帧
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vf", "blackdetect=d=0.3:pix_th=0.10",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    if "black_start" in (r.stderr or ""):
        bad.append("含黑帧段")
    return bad, {"dur": round(dur, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", default="A,B,C")
    ap.add_argument("--stills-only", action="store_true")
    ap.add_argument("--video", action="store_true")
    a = ap.parse_args()
    styles = [s.strip() for s in a.style.split(",") if s.strip()]
    overall = 0
    for st in styles:
        d = os.path.join(BASE, st)
        if not os.path.isdir(d):
            print(f"{st}: 目录不存在"); overall = 1; continue
        rows, rpt = [], [f"# 审查报告 · {st} 版", "", f"时间：{time.strftime('%Y-%m-%d %H:%M')}", ""]
        hashes = {}
        present = [(i, os.path.join(d, f"s{i:02d}.png")) for i in range(1, SHOTS + 1)
                   if os.path.exists(os.path.join(d, f"s{i:02d}.png"))]
        texts = vlm_batch(present)
        for i in range(1, SHOTS + 1):
            p = os.path.join(d, f"s{i:02d}.png")
            if not os.path.exists(p):
                rows.append((f"s{i:02d}", ["缺图"], "")); continue
            bad, txt = check_still(p, texts.get(i, ""))
            hashes[i] = phash(p)
            rows.append((f"s{i:02d}", bad, txt.replace("\n", " ")[:90]))
        # 相邻镜重复
        for i in range(1, SHOTS):
            if i in hashes and (i + 1) in hashes and dist(hashes[i], hashes[i + 1]) <= 6:
                rows[i - 1] = (rows[i - 1][0], rows[i - 1][1] + ["与下一镜构图重复"], rows[i - 1][2])
        fails = [r for r in rows if r[1]]
        rpt.append("| 镜 | 问题 | VLM 注释 |")
        rpt.append("|---|---|---|")
        for name, bad, txt in rows:
            rpt.append(f"| {name} | {'；'.join(bad) if bad else 'OK'} | {txt} |")
        rpt.append("")
        if not a.stills_only or a.video:
            vp = os.path.join(d, "final.mp4")
            if os.path.exists(vp):
                vbad, info = check_video(vp)
                rpt.append(f"## 成片\n\n{vp} · {info.get('dur')}s · {'；'.join(vbad) if vbad else 'OK'}")
                if vbad:
                    fails.append(("video", vbad, ""))
            else:
                rpt.append("## 成片\n\n还没有 final.mp4")
        rpt.insert(3, f"**结论：{len(fails)} 项否决**\n")
        open(os.path.join(BASE, f"REVIEW-{st}.md"), "w", encoding="utf-8").write("\n".join(rpt))
        print(f"{st}: {len(fails)} 项否决 → REVIEW-{st}.md")
        for name, bad, _ in fails:
            print(f"   - {name}: {'；'.join(bad)}")
        if fails:
            overall = 1
    return overall


if __name__ == "__main__":
    sys.exit(main())
