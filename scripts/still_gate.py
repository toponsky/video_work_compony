#!/usr/bin/env python3
"""G0 静帧预审 —— 出片前逐张看脚（2026-12-01 立，源头见 company/09-qc.md §11.5）。

为什么有这一步：静帧就是 H3 的首帧，静帧的错会被整镜继承。
2026-12-01 b16 镜1 静帧里婆婆一条腿抬在半空（脚悬在茶几上方），
H3 忠实地把这根腿带到片尾，首帧和末帧都是「单脚悬浮」——
QC 签核单上 G4 只写了「深色皮鞋可见」，于是过了闸、登记成 backup。

用法：
  python3 scripts/still_gate.py --dir content/output/<slug>/stills
  python3 scripts/still_gate.py --dir content/output/<slug>/stills --sign 开发部   # 看过之后签核
  python3 scripts/still_gate.py --video content/output/<slug>/final.mp4 --shots 3
输出：
  <dir>/still_feet_sheet.png   每张静帧的下半身裁图拼成一条，人工必须看
  stdout                       逐张判定：A 双脚落地 / B 有脚离地 / C 脚缺失或截断 / ? 判不了
返回码：
  0 保留（当前不返回 0：VLM 的「A」不可信，见下）
  1 出现 B/C（阻塞：不许拿这张静帧去跑 H3）
  2 其余情况（必须人工看拼图后，在 06-qc.md 签「静帧已看 + 双脚落地」）

VLM 只给提示，不给结论：实测它会把「一条腿抬在茶几上方」答成 A。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

HOST = "http://192.168.178.104:8188"
# company/25 引擎申请制（2026-12-10）：占 5090 的调用必须走执行会话；--local-only 时不碰 ComfyUI
LOCAL_ONLY = False
Q = ("描述画面里人物的脚，一句话，不要评价画面质量：\n"
     "有几只脚可见、是否都踩在地面上、有没有一条腿抬起或悬空、有没有脚被切掉。\n"
     "例：两只鞋都踩在地面上，没有抬腿。 / 一只脚悬空在茶几上方，另一只脚着地。")

def upload(path):
    b = "----sg" + uuid.uuid4().hex
    data = open(path, "rb").read()
    name = uuid.uuid4().hex[:10] + "_" + os.path.basename(path)
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
            + f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
              f"Content-Type: image/png\r\n\r\n".encode()
            + data + b"\r\n" + f"--{b}--\r\n".encode())
    req = urllib.request.Request(HOST + "/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(req, timeout=180))["name"]


def ask(img, question=Q):
    g = {"1": {"class_type": "LoadImage", "inputs": {"image": img}},
         "2": {"class_type": "AILab_QwenVL", "inputs": {
             "model_name": "Qwen3-VL-8B-Instruct", "quantization": "4-bit (VRAM-friendly)",
             "attention_mode": "auto", "preset_prompt": "🖼️ Detailed Analysis",
             "custom_prompt": question, "max_tokens": 64,
             "keep_model_loaded": True, "seed": 42, "image": ["1", 0]}},
         "3": {"class_type": "PreviewAny", "inputs": {"source": ["2", 0]}}}
    req = urllib.request.Request(HOST + "/prompt",
                                 data=json.dumps({"prompt": g, "client_id": "stillgate"}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        pid = json.load(urllib.request.urlopen(req, timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("VALIDATION", e.read().decode()[:300], file=sys.stderr)
        return None
    t0 = time.time()
    while time.time() - t0 < 420:
        try:
            h = json.load(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=20))
        except Exception:
            time.sleep(2)
            continue
        if pid in h:
            for node in h[pid].get("outputs", {}).values():
                if isinstance(node, dict) and node.get("text"):
                    t = node["text"]
                    return str(t[0] if isinstance(t, list) else t).strip()
            return ""
        time.sleep(2)
    return None


def lower_crop(src, dst, frac=0.55):
    """裁下半身（默认下 55%），统一宽度，供拼图人工看。"""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    w, h = im.size
    im = im.crop((0, int(h * (1 - frac)), w, h))
    tw = 420
    im = im.resize((tw, int(im.size[1] * tw / w)))
    im.save(dst)


def sheet(images, out, captions=None):
    from PIL import Image, ImageDraw
    tiles = []
    for p in images:
        tmp = os.path.join(tempfile.mkdtemp(), "c.png")
        lower_crop(p, tmp)
        tiles.append((os.path.basename(p), Image.open(tmp)))
    pad, cap = 12, 34
    hmax = max(t[1].size[1] for t in tiles)
    W = pad + sum(t[1].size[0] + pad for t in tiles)
    canvas = Image.new("RGB", (W, hmax + cap + pad), (18, 18, 18))
    d = ImageDraw.Draw(canvas)
    x = pad
    for name, im in tiles:
        canvas.paste(im, (x, cap))
        d.text((x + 4, 10), name, fill=(255, 220, 120))
        x += im.size[0] + pad
    canvas.save(out)
    return out


def from_stills(paths):
    image_list = sorted(paths)
    out = os.path.join(os.path.dirname(image_list[0]), "still_feet_sheet.png")
    sheet(image_list, out)
    print(f"[sheet] {out}")
    codes = []
    for p in image_list:
        try:
            up = None if LOCAL_ONLY else upload(p)
        except Exception as e:
            print(f"{os.path.basename(p)}\tUPLOAD_FAIL {e}")
            codes.append("?")
            continue
        ans = None if LOCAL_ONLY else ask(up)
        if ans is None:
            code = "?"
        else:
            code = "?"   # VLM 不改判定，只给提示文本
        codes.append(code)
        print(f"{os.path.basename(p)}\t{code}\t{ans[:40] if ans else 'no-answer'}")
    return codes, out


def from_video(video, shots):
    d = tempfile.mkdtemp()
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "csv=p=0", video], capture_output=True, text=True).stdout.strip() or 0)
    seg = dur / max(1, shots)
    frames = []
    for i in range(shots):
        for tag, t in (("first", i * seg + 0.15), ("last", (i + 1) * seg - 0.35)):
            p = os.path.join(d, f"s{i + 1:02d}_{tag}.png")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video,
                            "-frames:v", "1", p], check=True)
            frames.append(p)
    out = os.path.join(os.path.dirname(os.path.abspath(video)), "feet_sheet.png")
    sheet(frames, out)
    print(f"[sheet] {out}")
    codes = []
    for p in frames:
        up = None if LOCAL_ONLY else upload(p)
        ans = None if LOCAL_ONLY else ask(up)
        code = "?"   # VLM 不改判定，只给提示文本
        codes.append(code)
        print(f"{os.path.basename(p)}\t{code}\t{(ans or '')[:40]}")
    return codes, out


def main():
    global LOCAL_ONLY
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", help="静帧目录（跑 *.png，除 still_feet_sheet.png）")
    ap.add_argument("--video", help="成片，按镜抽首/末帧")
    ap.add_argument("--shots", type=int, default=3)
    ap.add_argument("--sign", help="人工看过脚之后签核（写 stills/.feet-checked，解锁 h3_drama4.py）")
    ap.add_argument("--note", default="", help="签核备注：看到了什么")
    ap.add_argument("--local-only", action="store_true", dest="local_only",
                    help="只做本地裁剪+拼图+写戳，不向 ComfyUI 提交 QwenVL（company/25：占 5090 须走执行会话）")
    a = ap.parse_args()
    LOCAL_ONLY = bool(getattr(a, "local_only", False))
    if a.dir:
        paths = [os.path.join(a.dir, f) for f in sorted(os.listdir(a.dir))
                 if f.lower().endswith((".png", ".jpg")) and "sheet" not in f]
        if not paths:
            print("no stills"); return 2
        codes, out = from_stills(paths)
    elif a.video:
        codes, out = from_video(a.video, a.shots)
    else:
        print("need --dir or --video"); return 2
    print("-" * 40)
    print("A 双脚落地 / B 有脚离地 / C 脚缺失 / ? 判不了")
    print("verdict:", "".join(codes))
    # VLM 只当提示：2026-12-01 实测它会把「一条腿抬在茶几上方」答成「也着地」，不可作为判据。
    # 脚本的职责只有一件——把脚部裁图摆到眼前，让人必须看到。
    if a.sign and a.dir:
        stamp = os.path.join(a.dir, ".feet-checked")
        with open(stamp, "w", encoding="utf-8") as f:
            f.write(f"signed_by={a.sign}\nsigned_at={time.strftime('%Y-%m-%dT%H:%M:%S')}\n"
                    f"sheet={os.path.basename(out)}\n"
                    f"verdict=人工已看：{a.note or '（未填具体判定）'}\n"
                    f"note=签署人需在 --note 里写清看到了什么；脚不入画的镜头写「本镜脚不入画，改判构图/道具」\n")
        print("SIGNED", stamp, "by", a.sign)
        print("h3_drama4.py 现在可以开跑；静帧改过之后必须重新 --sign")
        return 0
    print("NEEDS_HUMAN：逐张看拼图", out, "，确认双脚落地后加 --sign <审查人> 签核，才能开 H3")
    return 2


if __name__ == "__main__":
    sys.exit(main())
