#!/usr/bin/env python3
"""Flux.2-Klein GGUF 批量文生图（角色卡/背景）→ 提交 → 轮询 → 取回本地

新项目开工：改 STYLE/NEG/ROOT 和 JOBS 表，然后
    python3 flux_klein_batch.py               # 跑全部 job
    python3 flux_klein_batch.py char_hippo    # 只跑指定 job

依赖：Pi5 有 ssh 免密到 Windows ComfyUI 机；ComfyUI 在 8188。
输出：Windows output/<prefix>_00001_.png（用户在你 ComfyUI 界面直接看）
      本地 ROOT/_resources/shared/{characters,backgrounds}/<job>.png（留档）
"""
import json, subprocess, sys, os, time, base64, urllib.request

WIN = "liuyi@192.168.178.104"
COMFY = "http://192.168.178.104:8188"
ROOT = "/home/pi5/ai_cartoon/<project>"

STYLE = ("Pixar-style 3D animation, chubby stylized character design, soft rounded shapes, "
         "bright saturated colors, subsurface skin shading, cinematic soft lighting, "
         "high quality CGI render, Disney Pixar inspired")
NEG = ("realistic, photorealistic, dark, horror, scary, sharp angles, thin, gritty, anime, "
       "2D flat, low quality, blurry, deformed, bad anatomy, extra limbs, missing limbs, "
       "text, watermark, signature, ugly face, bad face, multiple characters, group, crowd")

# 角色卡 1280x1664 纯灰底；背景 1280x720 空场景（无动物，前置留白）
JOBS = {
    "char_example": dict(size=(1280, 1664), seed=10101, prefix="ep01/char_example", prompt=(
        STYLE + ", a cute chubby cartoon <ANIMAL> standing upright facing camera, neutral friendly "
        "expression, <KEY TRAITS IN CAPS: BRIGHT GRASS-GREEN SKIN, CREAM BELLY>, full body visible "
        "head to toe, even soft lighting, clean plain light gray studio background, "
        "high quality character reference, 1280x1664")),
    "bg_example": dict(size=(1280, 720), seed=40404, prefix="ep01/bg_example", prompt=(
        STYLE + ", wide establishing shot of <PLACE>, <LIGHT/MOOD>, open space in the center of "
        "frame, NO animals, NO characters, empty scene, no text, no signs, 1280x720")),
}


def payload(job):
    w, h = job["size"]
    return {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "Flux\\Flux.2-Klein\\flux-2-klein-9b-BF16.gguf"}},
        "1b": {"class_type": "CLIPLoader", "inputs": {"clip_name": "Flux.2-Klein\\qwen_3_8b_fp8mixed.safetensors",
                                                     "type": "flux2", "device": "default"}},
        "1c": {"class_type": "VAELoader", "inputs": {"vae_name": "Flux\\flux2-vae.safetensors"}},
        "2": {"class_type": "CLIPTextEncode", "inputs": {"text": job["prompt"], "clip": ["1b", 0]}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"text": NEG, "clip": ["1b", 0]}},
        "4": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "5": {"class_type": "FluxGuidance", "inputs": {"conditioning": ["2", 0], "guidance": 3.5}},
        "6": {"class_type": "KSampler", "inputs": {"seed": job["seed"], "steps": 28, "cfg": 1.0,
              "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0, "model": ["1", 0],
              "positive": ["5", 0], "negative": ["3", 0], "latent_image": ["4", 0]}},
        "7": {"class_type": "VAEDecode", "inputs": {"samples": ["6", 0], "vae": ["1c", 0]}},
        "8": {"class_type": "SaveImage", "inputs": {"images": ["7", 0], "filename_prefix": job["prefix"]}},
    }


def sh(cmd, timeout=300):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def submit(key, job):
    local = f"{ROOT}/ep01/workflows/{key}.json"
    os.makedirs(os.path.dirname(local), exist_ok=True)
    json.dump({"prompt": payload(job), "client_id": "batch"}, open(local, "w"), ensure_ascii=False, indent=1)
    rc, out = sh(f"scp -O {local} {WIN}:D:/tmp_flux_{key}.json")
    if rc != 0:
        print(f"[{key}] scp FAIL {out[:200]}"); return None
    rc, out = sh(f'ssh {WIN} "cmd /c curl -s -X POST http://127.0.0.1:8188/prompt -d @D:\\\\tmp_flux_{key}.json"')
    try:
        r = json.loads(out.strip().splitlines()[-1])
    except Exception:
        print(f"[{key}] POST bad resp {out[:300]}"); return None
    if "prompt_id" not in r:                       # node_errors 非空 = 失败，不能标记完成
        print(f"[{key}] POST err {json.dumps(r, ensure_ascii=False)[:400]}"); return None
    return r["prompt_id"]


def wait(pid, timeout=900):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=15) as f:
                h = json.load(f)
        except Exception:
            time.sleep(10); continue
        if pid in h:
            files = []
            for node in h[pid].get("outputs", {}).values():
                for im in node.get("images", []):
                    files.append((im.get("subfolder", "") + "/" + im["filename"]).lstrip("/"))
            return files
        time.sleep(8)
    return None


def pull(win_rel, dst):
    """Windows output 相对路径 → 本地文件。scp 拉不动，用 PowerShell base64。"""
    win = "D:\\Comfy_UI\\ComfyUI\\output\\" + win_rel.replace("/", "\\")
    ps = "powershell -Command \"[Convert]::ToBase64String([IO.File]::ReadAllBytes('%s'))\"" % win
    rc, out = sh(f'ssh {WIN} "{ps}"', timeout=300)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(base64.b64decode(out.strip()))
    from PIL import Image
    im = Image.open(dst)
    return im.size


def main():
    for key in (sys.argv[1:] or list(JOBS)):
        job = JOBS[key]
        pid = submit(key, job)
        if not pid:
            continue
        print(f"[{key}] submitted {pid}", flush=True)
        files = wait(pid)
        if not files:
            print(f"[{key}] TIMEOUT", flush=True); continue
        kind = "backgrounds" if key.startswith("bg") else "characters"
        dst = f"{ROOT}/_resources/shared/{kind}/{key}.png"
        size = pull(files[0], dst)
        print(f"[{key}] DONE {files[0]} -> {dst} {size}", flush=True)


if __name__ == "__main__":
    main()
