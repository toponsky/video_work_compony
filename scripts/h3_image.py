#!/usr/bin/env python3
"""MiniMax H3 图像模型出图（文生图 / 带参考图）。2026-12-01 接入公司生图线。

两条线分工（见 company/03-sop-video.md §3.10）：
  · 分镜静帧 → qwen_compose.py（场景+人物卡保真，跨镜一致）
  · 封面 / 头图 / 脸卡 / 角色定妆 / 情绪板 → 本脚本（质感更好、一次出多张）

用法：
  # 1) 文生图（封面、情绪板）
  python3 scripts/h3_image.py --prompt "…" --out cover.png --w 1080 --h 1920 --seeds 3

  # 2) 带参考图（场景 + 人物卡，prompt 里用 <Picture 1>=场景 / <Picture 2>=人物）
  python3 scripts/h3_image.py --scene assets/scenes/living-room-v2.png \
      --char assets/characters/mother.png --prompt "…" --out s.png --w 864 --h 1536

  # 3) 只要基底模型，不挂风格 LoRA
  python3 scripts/h3_image.py --prompt "…" --out x.png --no-lora

选项：
  --w/--h      输出像素（会被对齐到 32 的倍数；不给则按 --ar/--mp 由 ResolutionSelector 算）
  --seeds N    一次出 N 张（1–4），输出 out_1.png … out_N.png；给 --out 不带 _n 后缀时自动加
  --steps      默认 6（lcm）；--cfg 默认 1
  --lora       默认 KOOK-Minimax-H3-image-尘星；--lora-strength 默认 0.8
  --timeout    单次等待上限（秒），默认 900

注意：
  · 模型按 2048×2048 面积调优，**不要默认用 16MP**——只是放大，不快也不更准。
  · 带参考图时场景/人脸都会漂移（实测），所以本脚本只用于封面/定妆类交付物；
    分镜静帧仍走 qwen_compose.py，且出完必须过 G0（scripts/still_gate.py）。
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

HOST = "http://192.168.178.104:8188"
UNET = "minimax_h3\\minimax_h3_image_pruned_int8_convrot.safetensors"
CLIP = "minimax_h3\\qwen3vl_32b_minimax_h3_int8_convrot.safetensors"
VAE = "minimax_h3\\minimax_h3_image_vae_fp16.safetensors"
LORA = "MiniMax-h3\\KOOK-Minimax-H3-image-尘星.safetensors"


def upload(path):
    """上传本地图片到 ComfyUI input（uuid 前缀唯一名，避免多会话撞名覆盖）。"""
    boundary = "----h3img" + uuid.uuid4().hex
    data = open(path, "rb").read()
    name = uuid.uuid4().hex[:10] + "_" + os.path.basename(path)
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n".encode()
            + f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\n"
              f"Content-Type: image/png\r\n\r\n".encode()
            + data + b"\r\n" + f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(HOST + "/upload/image", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    return json.load(urllib.request.urlopen(req, timeout=180))["name"]


def build(args, refs, seeds):
    """refs = [(name, image_input_node_id), ...]，按顺序成为 <Picture 1..n>。"""
    g = {
        "35": {"class_type": "UNETLoader", "inputs": {"unet_name": UNET, "weight_dtype": "default"}},
        "36": {"class_type": "CLIPLoader", "inputs": {"clip_name": CLIP, "type": "minimax", "device": "default"}},
        "39": {"class_type": "VAELoader", "inputs": {"vae_name": VAE}},
    }
    model = ["35", 0]
    if not args.no_lora:
        g["77"] = {"class_type": "LoraLoaderModelOnly",
                   "inputs": {"lora_name": args.lora, "strength_model": args.lora_strength, "model": model}}
        model = ["77", 0]

    cond_inputs = {"clip": ["36", 0], "prompt": args.prompt}
    if args.w and args.h:
        w, h = (int(args.w) // 32) * 32, (int(args.h) // 32) * 32
        cond_inputs.update({"width": w, "height": h})
    else:
        g["32"] = {"class_type": "ResolutionSelector",
                   "inputs": {"aspect_ratio": args.ar, "megapixels": args.mp, "multiple": 32}}
        cond_inputs.update({"width": ["32", 0], "height": ["32", 1]})

    if refs:
        images = {}
        for i, (path, nid) in enumerate(refs, 1):
            g[nid] = {"class_type": "LoadImage", "inputs": {"image": upload(path)}}
            images[f"image_{i}"] = [nid, 0]
        cond_inputs["vae"] = ["39", 0]          # 有 VAE 才会把参考图锚成参考 latent
        cond_inputs["images"] = images

    g["54"] = {"class_type": "MiniMaxH3ImageConditioning", "inputs": cond_inputs}
    g["62"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["54", 0]}}

    for k, seed in enumerate(seeds):
        sid, kid, did, oid = str(1000 + k * 4), str(1001 + k * 4), str(1002 + k * 4), str(1003 + k * 4)
        g[sid] = {"class_type": "KSampler", "inputs": {
            "seed": seed, "steps": args.steps, "cfg": args.cfg,
            "sampler_name": args.sampler, "scheduler": args.scheduler, "denoise": 1,
            "model": model, "positive": ["54", 0], "negative": ["62", 0], "latent_image": ["54", 1]}}
        g[did] = {"class_type": "VAEDecode", "inputs": {"samples": [sid, 0], "vae": ["39", 0]}}
        g[oid] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"h3img_{k}", "images": [did, 0]}}
    return g


# --- GPU 互斥闸（2026-12-07 Owner 批方案 A；见 scripts/gpu_gate.py）---
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import gpu_gate
except Exception:
    gpu_gate = None

def main():
    if gpu_gate and not gpu_gate.acquire("comfy"):
        sys.exit(9)
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scene", help="参考图 1 = <Picture 1>，通常是被编辑的场景")
    ap.add_argument("--char", help="参考图 2 = <Picture 2>，人物卡")
    ap.add_argument("--prop", help="参考图 3 = <Picture 3>，道具/第二个人物")
    # 节点的 images 输入是 COMFY_AUTOGROW_V3（可自动增长），所以能挂远超 3 张参考。
    # 顺序：--scene=Picture 1、--char=Picture 2、--prop=Picture 3，--refs 依次往后排。
    ap.add_argument("--refs", nargs="*", default=[], help="参考图 4 起，按顺序成为 <Picture 4..n>")
    ap.add_argument("--w", type=int); ap.add_argument("--h", type=int)
    ap.add_argument("--ar", default="9:16 (Portrait Widescreen)")
    ap.add_argument("--mp", type=float, default=1.33)
    ap.add_argument("--seeds", type=int, default=1, help="一次出几张（1–4）")
    ap.add_argument("--steps", type=int, default=6)
    ap.add_argument("--cfg", type=float, default=1.0)
    ap.add_argument("--sampler", default="lcm")
    ap.add_argument("--scheduler", default="sgm_uniform")
    ap.add_argument("--lora", default=LORA)
    ap.add_argument("--lora-strength", type=float, default=0.8)
    ap.add_argument("--no-lora", action="store_true")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()

    n = max(1, min(4, a.seeds))
    base_seed = int(time.time()) % 100000000
    seeds = [base_seed + i * 7919 for i in range(n)]

    refs = []
    for i, p in enumerate(list((a.scene, a.char, a.prop)) + list(a.refs), 1):
        if not p:
            continue
        if not os.path.exists(p):
            sys.exit(f"参考图不存在：{p}")
        refs.append((p, str(40 + i)))

    g = build(a, refs, seeds)
    body = json.dumps({"prompt": g, "client_id": "h3-image"})
    req = urllib.request.Request(HOST + "/prompt", data=body.encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        pid = json.load(urllib.request.urlopen(req, timeout=60))["prompt_id"]
    except urllib.error.HTTPError as e:
        print("VALIDATION_FAIL", e.read().decode()[:800])
        sys.exit(1)
    print(f"submitted {pid}（{n} 张，参考图 {len(refs)} 张）", flush=True)

    t0 = time.time()
    saved = []
    while time.time() - t0 < a.timeout:
        try:
            h = json.load(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=30))
        except Exception:
            time.sleep(4)
            continue
        if pid in h:
            outdir = os.path.dirname(os.path.abspath(a.out)) or "."
            stem, ext = os.path.splitext(os.path.basename(a.out))
            ext = ext or ".png"
            for node in (h[pid].get("outputs") or {}).values():
                for im in node.get("images") or []:
                    q = urllib.parse.urlencode({"filename": im["filename"],
                                                "subfolder": im.get("subfolder", ""),
                                                "type": im.get("type", "output")})
                    data = urllib.request.urlopen(f"{HOST}/view?{q}", timeout=180).read()
                    dst = os.path.join(outdir, f"{stem}_{len(saved) + 1}{ext}" if n > 1
                                       else os.path.basename(a.out))
                    open(dst, "wb").write(data)
                    saved.append(dst)
                    print("saved", dst, f"{len(data) // 1024} KB", flush=True)
            print(f"耗时 {time.time() - t0:.1f}s", flush=True)
            break
        time.sleep(3)
    if not saved:
        print("TIMEOUT / 无输出", flush=True)
        sys.exit(2)


if __name__ == "__main__":
    main()
