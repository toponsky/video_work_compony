"""Qwen3.5-27B 看图质检器（ComfyUI llama_cpp 反向工作流）

用途：源图/角色卡/场景图的客观描述与核查（不看「好不好」，只看「有什么」）。
前置：图必须先在 Windows ComfyUI input/ 里（脚本会自动 scp 上传）。

用法：
  python3 qwen35_qc.py img1.png [img2.png ...]
  QC_MODE=scene python3 qwen35_qc.py shot.png      # 分镜六问（角色数/位置/配件/背景/畸形/观感）
  QC_CUSTOM="一问一物，中文三行：1) ... 2) ... 3) ..." python3 qwen35_qc.py shot.png

关键参数（必须这样设，否则报错或看不清细节）：
  - preset_prompt 不能传空串（枚举值）→ "Empty - Nothing"
  - max_size 默认 256 会把图缩糊 → 质检用 1024
  - 提问写 system_prompt + custom_prompt，答案在 history 的 node 74/87

环境变量：
  WIN_HOST (默认 liuyi@192.168.178.104)，COMFY_URL (默认 http://192.168.178.104:8188)
  REVERSE_TPL  反推工作流 JSON；WIN_INPUT  Windows 侧 input 目录
  OUT_DIR      结果 txt 落盘目录（默认 ./qc_out）
"""
import json, subprocess, sys, os, time, base64, urllib.request

WIN = os.environ.get("WIN_HOST", "liuyi@192.168.178.104")
COMFY = os.environ.get("COMFY_URL", "http://192.168.178.104:8188")
TPL = os.environ.get("REVERSE_TPL", "/home/pi5/ai_cartoon/happy_children/_resources/comfy_ui_api/qwen35-reverse/qwen35_提示词反推.json")
WIN_INPUT = os.environ.get("WIN_INPUT", "D:/Comfy_UI/ComfyUI/input")
OUT = os.environ.get("OUT_DIR", "./qc_out")

CARD_SYS = """你是动画美术质检员。只做客观描述与核查，不要生成 prompt。中文，每项一行，200 字内：
1. 主体是什么角色/动物？数量几个？
2. 主体颜色（皮肤/毛色/肚子）具体是什么？
3. 背景是纯色底还是场景？内容是什么？
4. 3D 动画还是 2D/写实？
5. 有无文字、水印、多余角色、明显畸形（多余肢体/错位眼睛）？
6. 整体观感，有无明显缺陷？
"""

SCENE_SYS = """你是动画分镜质检员。只做客观描述与核查，不要生成 prompt。中文，每项一行，250 字内：
1. 画面几个角色？分别是什么？有无多余或重复角色？
2. 每个角色的位置（左/中/右、前景/远景）、姿态、朝向？
3. 配件细节：每个角色的项链/头饰/服装是否与设定一致？
4. 背景与光线是否符合该场（河里/沙漠/室内...）？有无文字水印？
5. 有无畸形：多余肢体、悬浮、穿模、比例失调？
6. 整体观感，最大问题是什么？
"""


def sh(cmd, timeout=300):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def submit(img_name, tag):
    d = json.load(open(TPL))
    pr = d.get("prompt", d)
    pr["52"]["inputs"]["image"] = img_name          # LoadImage
    node = next(k for k, v in pr.items() if v.get("class_type") == "llama_cpp_instruct_adv")
    sysprompt = os.environ.get("QC_CUSTOM") or (SCENE_SYS if os.environ.get("QC_MODE") == "scene" else CARD_SYS)
    pr[node]["inputs"].update({
        "preset_prompt": "Empty - Nothing",          # 枚举值，空串报 value_not_in_list
        "custom_prompt": "请按系统要求描述并核查这张图。",
        "system_prompt": sysprompt,
        "max_size": 1024,                            # 默认 256 会缩糊
        "seed": int(time.time()) % 10**9,
    })
    local = f"/tmp/qc_{tag}.json"
    json.dump({"prompt": pr, "client_id": "qc"}, open(local, "w"), ensure_ascii=False)
    rc, out = sh(f"scp -O {local} {WIN}:D:/tmp_qc_{tag}.json")
    if rc != 0:
        return None, f"scp {out[:150]}"
    rc, out = sh(f'ssh {WIN} "cmd /c curl -s -X POST {COMFY.replace("192.168.178.104", "127.0.0.1")}/prompt -d @D:\\\\tmp_qc_{tag}.json"')
    try:
        r = json.loads(out.strip().splitlines()[-1])
    except Exception:
        return None, f"bad {out[:250]}"
    return r.get("prompt_id"), json.dumps(r, ensure_ascii=False)[:300]


def fetch_text(pid, timeout=1800):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            with urllib.request.urlopen(f"{COMFY}/history/{pid}", timeout=20) as f:
                h = json.load(f)
        except Exception:
            time.sleep(12); continue
        if pid in h:
            txt = []
            for node in h[pid].get("outputs", {}).values():
                for key in ("text", "string", "ui"):
                    v = node.get(key)
                    if isinstance(v, list):
                        for item in v:
                            if isinstance(item, str):
                                txt.append(item)
                            elif isinstance(item, dict):
                                txt += [str(x) for x in item.values() if isinstance(x, str)]
                    elif isinstance(v, str):
                        txt.append(v)
            return "\n".join(t for t in txt if len(t) > 20)
        time.sleep(10)
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    for p in sys.argv[1:]:
        name = os.path.basename(p)
        tag = os.path.splitext(name)[0]
        rc, out = sh(f"scp -O {p} {WIN}:{WIN_INPUT}/{name}")
        if rc != 0:
            print(f"[{tag}] upload FAIL {out[:150]}", flush=True); continue
        pid, err = submit(name, tag)
        if not pid:
            print(f"[{tag}] submit FAIL {err}", flush=True); continue
        print(f"[{tag}] submitted {pid}", flush=True)
        t = fetch_text(pid) or "FAIL"
        print(f"\n===== {tag} =====\n{t}\n", flush=True)
        open(f"{OUT}/qc_{tag}.txt", "w").write(t)


if __name__ == "__main__":
    main()
