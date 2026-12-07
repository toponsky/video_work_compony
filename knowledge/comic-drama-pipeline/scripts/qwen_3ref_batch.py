"""Qwen-Image-Edit 2511 三参考批量合成器（新项目只改 REFS + JOBS）

流程：参考图 scp 到 Windows input/ → API 提交 → 轮询 history → base64 拉回本地
用法：python3 qwen_3ref_batch.py <shot_key> [...]

约定：
  - 三槽 = 2 角色/道具卡 + 1 背景；卡必须纯色底（见 SKILL.md pitfall 52）
  - prompt 三句「保持」收尾：保持图1… + 保持图2… + 完全保留图像3…
  - 输出归档为 <SRC>/<shot>.png；Windows 侧保留 _00001_/_00002_ 版本号供用户指认
"""
import json, subprocess, sys, os, time, base64, urllib.request

WIN = os.environ.get("WIN_HOST", "liuyi@192.168.178.104")
COMFY = os.environ.get("COMFY_URL", "http://192.168.178.104:8188")
TPL_PATH = os.environ.get("QREF_TPL", "/home/pi5/ai_cartoon/happy_children/_resources/comfy_ui_api/qwen-3ref/qwen_shot01.json")
SHARED = os.environ.get("SHARED_DIR", "/home/pi5/ai_cartoon/croc_hippo_bunny/_resources/shared")
SRC = os.environ.get("SRC_DIR", "/home/pi5/ai_cartoon/croc_hippo_bunny/ep01/source")
WF = os.environ.get("WF_DIR", "/home/pi5/ai_cartoon/croc_hippo_bunny/ep01/workflows")
PREFIX = os.environ.get("PREFIX", "chb/ep01")   # 输出子目录，务必带集号，勿截断镜名

TPL = json.load(open(TPL_PATH))
TEMPLATE = TPL.get("prompt", TPL)

# 代号 → (本地相对路径, Windows input 文件名)
REFS = {
    "CROC": ("characters/char_croco_normal.png", "chb_croc.png"),
    "CROC_ANGRY": ("characters/char_croco_rage_v2.png", "chb_croc_angry.png"),
    "HIPPO": ("characters/char_hippo_v2.png", "chb_hippo.png"),
    "BUNNY": ("characters/char_bunny_v3.png", "chb_bunny.png"),
    "BG_RIVER": ("backgrounds/bg_river_sunset.png", "chb_bg_river.png"),
    "BG_DESERT": ("backgrounds/bg_desert_day.png", "chb_bg_desert.png"),
}

# refs 顺序 = 图像1/2/3
JOBS = {
    "s01": dict(refs=["HIPPO", "BUNNY", "BG_RIVER"], seed=9201, prompt=(
        "图像3的黄昏河面上，图像1中的胖河马仰躺在水里打盹，肚子像浮岛露出水面。"
        "图像2中的白兔站在河马肚子上蹦跳，一只耳朵折下来。"
        "右下角水面只露出**一只鳄鱼的两只眼睛和两个鼻孔**，看不到鳄鱼头部与身体。"
        "保持图像1河马的蓝灰色皮肤、头上的粉色头花和花裙子。"
        "保持图像2白兔的雪白毛发、折角耳朵和胡萝卜项链。"
        "完全保留图像3的黄昏河面背景与夕阳光照。"
        "画面里只有河马和兔子两个完整角色，没有其他动物。")),
}


def sh(cmd, timeout=300):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def b64_pull(winpath, dst):
    """Windows→Pi 取图：scp 对盘符路径不可靠，用 PowerShell base64 + 本地解码。
    注意必须列表式调用（shell=True 时内层单引号会被 /bin/sh 吃掉）。"""
    ps = 'powershell -Command "[Convert]::ToBase64String([IO.File]::ReadAllBytes(\'%s\'))"' % winpath
    r = subprocess.run(["ssh", WIN, ps], capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not r.stdout.strip():
        return False, (r.stdout + r.stderr)[:150]
    data = base64.b64decode(r.stdout.strip())
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "wb").write(data)
    return True, f"{len(data)}B"


def upload_refs(keys):
    for k in keys:
        rel, win = REFS[k]
        rc, out = sh(f'scp -O "{SHARED}/{rel}" "{WIN}:D:/Comfy_UI/ComfyUI/input/{win}"')
        print(f"  upload {k} -> input/{win} rc={rc}", flush=True)


def main():
    keys = sys.argv[1:]
    if not keys:
        print(__doc__); return
    upload_refs(sorted({r for k in keys for r in JOBS[k]["refs"]}))
    for k in keys:
        job = JOBS[k]
        pr = json.loads(json.dumps(TEMPLATE))
        for node, ref in zip(["5", "6", "7"], job["refs"]):
            pr[node]["inputs"]["image"] = REFS[ref][1]
        pr["8"]["inputs"]["prompt"] = job["prompt"]
        pr["13"]["inputs"].update({"seed": job["seed"], "steps": 8, "cfg": 1.0})
        pr["15"]["inputs"]["filename_prefix"] = f"{PREFIX}/{k}"
        os.makedirs(WF, exist_ok=True)
        local = f"{WF}/{k}.json"
        json.dump({"prompt": pr, "client_id": "qr"}, open(local, "w"), ensure_ascii=False)
        rc, out = sh(f"scp -O {local} {WIN}:D:/tmp_q_{k}.json")
        if rc != 0:
            print(f"[{k}] scp FAIL", flush=True); continue
        rc, out = sh(f'ssh {WIN} "cmd /c curl -s -X POST http://127.0.0.1:8188/prompt -d @D:\\\\tmp_q_{k}.json"')
        try:
            r = json.loads(out.strip().splitlines()[-1])
        except Exception:
            print(f"[{k}] bad resp {out[:250]}", flush=True); continue
        if "prompt_id" not in r:
            print(f"[{k}] SUBMIT FAIL {json.dumps(r, ensure_ascii=False)[:400]}", flush=True); continue
        pid = r["prompt_id"]
        print(f"[{k}] submitted {pid}", flush=True)
        # 轮询
        t0 = time.time()
        files = None
        while time.time() - t0 < 900:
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
                break
            time.sleep(8)
        if not files:
            print(f"[{k}] TIMEOUT", flush=True); continue
        print(f"[{k}] DONE {files}", flush=True)
        for f in files:
            win = "D:\\Comfy_UI\\ComfyUI\\output\\" + f.replace("/", "\\")
            ok, info = b64_pull(win, f"{SRC}/{k}.png")
            print(f"[{k}] local -> {SRC}/{k}.png ok={ok} {info}", flush=True)


if __name__ == "__main__":
    main()
