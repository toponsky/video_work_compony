#!/usr/bin/env python3
"""MiniMax H3 ref2va 批量提交器（漫剧/动画短片通用）

用法:
    python3 h3_ref2va_batch.py <shot_key> [<shot_key> ...]

改这三处即可用于新集:
    ROOT   — 项目根目录（产物落 ROOT/epXX/video/<key>.mp4）
    PREFIX — Windows output 子目录（如 chb/ep01）
    REFS   — 代号 → Windows input/ 下的文件名
    JOBS   — 每镜: refs(1–4 个代号)/dur(4–15s)/seed/ prompt(六段英文)

已知坑（都已在本脚本里处理）:
  1) width/height/length 必须走节点链（ResolutionSelector + ComfyMathExpression + PrimitiveFloat），
     直接传数值 → tuple index out of range。模板来自 UI 的 Export (API)。
  2) SaveVideo 的输出挂在 history 的 "images" 键，文件名带 .mp4；按后缀筛。
  3) Windows→Pi 用 scp -O 会报 protocol error，改走 PowerShell base64 + subprocess 列表式调用
     （shell=True 会吃掉内层单引号）。
  4) 提交前确认参考图已在 Windows input/：scp -O 上传方向正常。
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request

WIN = "liuyi@192.168.178.104"          # Windows ComfyUI 主机
COMFY = "http://192.168.178.104:8188"
ROOT = "/home/pi5/ai_cartoon/<project>"  # ← 改
PREFIX = "<prefix>/ep01"                  # ← 改（Windows output 子目录）
EP = "ep01"
TPL_PATH = "/home/pi5/.hermes/skills/creative/minimax-h3-prompt/templates/h3-ref2va-api-template.json"

REFS = {
    # "代号": "Windows input/ 下的文件名",
    # "CROC": "chb_croc.png",
    # "HIPPO": "chb_hippo.png",
    # "BUNNY": "chb_bunny.png",
    # "BG_RIVER": "chb_bg_river.png",
}

JOBS = {
    # "s02": dict(refs=["CROC", "HIPPO", "BUNNY", "BG_RIVER"], dur=10, seed=20250077, prompt="""subject_definitions:
    # ...
    # summary:
    # ...
    # retention_analysis:
    # ...
    # detailed_description:
    # ...
    # overall_soundscape:
    # ...
    # non_diegetic_music:
    # ..."""),
}

REF_NODES = ["137", "139", "140", "141"]   # ref_images.ref_image_0..3 对应的 LoadImage 节点


def sh(cmd, timeout=300):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def b64_pull(winpath, dst, timeout=900):
    """Windows 文件 → 本地（base64 走 ssh，避开 scp -O 的 depth-path 坑）"""
    ps = 'powershell -Command "[Convert]::ToBase64String([IO.File]::ReadAllBytes(\'%s\'))"' % winpath
    r = subprocess.run(["ssh", WIN, ps], capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0 or not r.stdout.strip():
        return False, (r.stdout + r.stderr)[:200]
    data = base64.b64decode(r.stdout.strip())
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(data)
    return True, f"{len(data)/1e6:.1f}MB"


def build(job, prefix, tpl):
    pr = json.loads(json.dumps(tpl))
    for i, node in enumerate(REF_NODES):
        if i < len(job["refs"]):
            pr[node]["inputs"]["image"] = REFS[job["refs"][i]]
        else:                      # 少于 4 个参考时删掉多余槽位
            pr.pop(node, None)
            pr["136"]["inputs"].pop(f"ref_images.ref_image_{i}", None)
    pr["136"]["inputs"]["prompt"] = job["prompt"]
    pr["132"]["inputs"]["value"] = job["dur"]     # 秒 → ComfyMathExpression 换算帧数
    pr["129"]["inputs"]["noise_seed"] = job["seed"]
    pr["92"]["inputs"]["filename_prefix"] = prefix
    return {"prompt": pr, "client_id": "h3batch"}


def submit(key, job, tpl):
    prefix = f"{PREFIX}/{key}"
    local = f"{ROOT}/{EP}/workflows/h3_{key}.json"
    os.makedirs(os.path.dirname(local), exist_ok=True)
    json.dump(build(job, prefix, tpl), open(local, "w"), ensure_ascii=False, indent=1)
    rc, out = sh(f"scp -O {local} {WIN}:D:/tmp_h3_{key}.json")
    if rc != 0:
        return None, f"scp {out[:150]}"
    rc, out = sh(f'ssh {WIN} "cmd /c curl -s -X POST http://127.0.0.1:8188/prompt -d @D:\\\\tmp_h3_{key}.json"')
    try:
        r = json.loads(out.strip().splitlines()[-1])
    except Exception:
        return None, f"bad {out[:300]}"
    if "prompt_id" not in r:
        return None, json.dumps(r, ensure_ascii=False)[:500]
    return r["prompt_id"], None


def wait(pid, timeout=5400):
    """返回 output 相对路径；None=超时；''=完成但没有 mp4"""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=20) as f:
                h = json.load(f)
        except Exception:
            time.sleep(20)
            continue
        if pid in h:
            for out in h[pid].get("outputs", {}).values():
                for im in out.get("images", []):
                    if str(im.get("filename", "")).endswith(".mp4"):
                        return (im.get("subfolder", "") + "/" + im["filename"]).lstrip("/")
            return ""
        time.sleep(15)
    return None


def main():
    tpl = json.load(open(TPL_PATH))
    tpl = tpl.get("prompt", tpl)
    keys = sys.argv[1:]
    if not keys:
        print(__doc__)
        return
    for k in keys:
        job = JOBS[k]
        pid, err = submit(k, job, tpl)
        if not pid:
            print(f"[{k}] SUBMIT FAIL {err}", flush=True)
            continue
        print(f"[{k}] submitted {pid} dur={job['dur']}s refs={job['refs']}", flush=True)
        f = wait(pid)
        if f is None:
            print(f"[{k}] TIMEOUT", flush=True)
            continue
        if f == "":
            print(f"[{k}] completed but no mp4 in outputs", flush=True)
            continue
        print(f"[{k}] DONE {f}", flush=True)
        win = "D:\\Comfy_UI\\ComfyUI\\output\\" + f.replace("/", "\\")
        ok, info = b64_pull(win, f"{ROOT}/{EP}/video/{k}.mp4")
        print(f"[{k}] local -> {EP}/video/{k}.mp4 ok={ok} {info}", flush=True)


if __name__ == "__main__":
    main()
