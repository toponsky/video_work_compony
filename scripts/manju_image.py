#!/usr/bin/env python3
"""漫剧通用文生图（Z-Image Turbo，8 步）——用于人物定妆图、场景板。

为什么单独写一个：`comfy_gen.py` 的负向词把「人脸/手/肤色」全禁了（那是给信息图用的），
出不了人物。这里不预设风格，prompt 由调用方给全（含画风锚点）。

用法：
  python3 scripts/manju_image.py --prompt "..." --neg "..." --out a.png [--w 864 --h 1536] [--seed 1] [--steps 8]

产物落在 --out 指定路径；失败返回非 0。
"""
import argparse, json, os, sys, time, urllib.parse, urllib.request, uuid

HOST = "http://192.168.178.104:8188"


def graph(pos, neg, seed, w, h, steps, cfg):
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "Qwen\\z_image_turbo_bf16.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "Qwen\\qwen_3_4b.safetensors", "type": "qwen_image"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "Z-image-vae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": pos, "clip": ["2", 0]}},
        "5": {"class_type": "CLIPTextEncode", "inputs": {"text": neg, "clip": ["2", 0]}},
        "6": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "7": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "seed": seed, "steps": steps, "cfg": cfg,
                                                   "sampler_name": "euler", "scheduler": "simple",
                                                   "positive": ["4", 0], "negative": ["5", 0],
                                                   "latent_image": ["6", 0], "denoise": 1.0}},
        "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["3", 0]}},
        "9": {"class_type": "SaveImage", "inputs": {"images": ["8", 0], "filename_prefix": "manju"}},
    }


def free_gpu():
    """只在卡空闲时清显存；有任务在跑就直接排队，不打断别人（2026-12-01 规则）。"""
    try:
        from comfy_queue import free_gpu as _free
        _free()
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", required=True)
    ap.add_argument("--neg", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--w", type=int, default=864)
    ap.add_argument("--h", type=int, default=1536)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--cfg", type=float, default=1.0)
    ap.add_argument("--timeout", type=int, default=1200)
    a = ap.parse_args()

    free_gpu()
    g = graph(a.prompt, a.neg, a.seed, a.w, a.h, a.steps, a.cfg)
    req = urllib.request.Request(HOST + "/prompt", data=json.dumps({"prompt": g, "client_id": "manju"}).encode(),
                                 headers={"Content-Type": "application/json"})
    pid = json.load(urllib.request.urlopen(req, timeout=60))["prompt_id"]
    t0 = time.time()
    while time.time() - t0 < a.timeout:
        h = json.load(urllib.request.urlopen(f"{HOST}/history/{pid}", timeout=30))
        if pid in h:
            outs = h[pid].get("outputs", {})
            for node in outs.values():
                for k, v in node.items():
                    if k == "images" and v:
                        img = v[0]
                        q = urllib.parse.urlencode({"filename": img["filename"],
                                                    "subfolder": img.get("subfolder", ""),
                                                    "type": img.get("type", "output")})
                        with urllib.request.urlopen(f"{HOST}/view?{q}", timeout=120) as r:
                            data = r.read()
                        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
                        open(a.out, "wb").write(data)
                        print(f"saved {a.out} ({len(data)//1024}KB, {time.time()-t0:.0f}s, seed={a.seed})")
                        return
            break
        time.sleep(3)
    print("FAILED no image", file=sys.stderr)
    sys.exit(1)


if __name__ == "__main__":
    main()
