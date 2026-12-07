# -*- coding: utf-8 -*-
"""多人镜人数收敛：反复出种子直到 Qwen3.5 点数命中目标孩子数。

为什么需要：Qwen-Image-Edit 合成「2 男孩 + 1 女孩」约一半概率多画一个孩子，
单次 prompt 加硬约束治不住，靠多种子 + 自动点数挑选最省人力。

用法（在项目 scripts/ 下，与 qwen_src.py 同级）：
    $ python3 group_shot_autopick.py s21 s23 s26 --target 3 --tries 4

依赖项目模块暴露的接口（qwen_src.py 结构，见 skill 正文 pitfall 90）：
    REFS: dict[str, tuple[local_path, win_input_name]]
    JOBS: dict[str, tuple[list[str], int, str]]   # (refs, seed, desc)
    build(key, refs, seed, desc) -> payload
    upload(local, win_name) -> bool
    submit(payload, key) -> {"prompt_id": ...}
    wait_done(prompt_id, timeout) -> history dict | None
    b64_pull(win_path, local) -> (ok, info)
    OUT_WIN, ROOT

⚠️ QC 只作粗筛：单数字在含成年人/水景的镜里会报 5/8/22 的噪声。
   最终裁决用「带 sNN 标签的缩略图拼板」让用户扫一遍。
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import qwen_src as q  # noqa: E402  项目内的 Qwen 静帧模块

QC_DIR = os.environ.get("QC_DIR", "/home/pi5/ai_cartoon/croc_hippo_bunny/_resources/scripts")
QC_SCRIPT = os.environ.get("QC_SCRIPT", "qc_reverse.py")
QC_PROMPT = "画面里有几个小孩（儿童）？成年人不算。只回答一个数字。"

HARD = (
    "\n**画面里的小孩必须正好是 {n} 个：两个男孩（黄色长袖衬衫 / 蓝白条纹衬衫）和一个女孩；"
    "女孩只有一个，不要第二个女孩，不要第四个孩子，不要画额外的小朋友。**"
)


def qc_kids_count(path: str) -> int:
    """用 Qwen3.5 数小孩；返回 -1 表示没解析出数字（噪声，不可当结论）。"""
    env = dict(os.environ, QC_CUSTOM=QC_PROMPT)
    r = subprocess.run(
        [sys.executable, "-u", QC_SCRIPT, path],
        cwd=QC_DIR, capture_output=True, text=True, timeout=300, env=env,
    )
    txt = r.stdout
    if "</think>" in txt:
        txt = txt.split("</think>")[-1]
    nums = re.findall(r"\d+", txt)
    return int(nums[0]) if nums else -1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("shots", nargs="+")
    ap.add_argument("--target", type=int, default=3, help="期望的小孩数量")
    ap.add_argument("--tries", type=int, default=3, help="每镜最多出几个种子")
    ap.add_argument("--refs", default="BOYS2,ELLA", help="除背景外的参考代号，逗号分隔")
    args = ap.parse_args()
    extra = [r for r in args.refs.split(",") if r]

    shots = [k for k in args.shots if k in q.JOBS]
    missing = sorted(set(args.shots) - set(shots))
    if missing:
        print(f"SKIP unknown keys: {missing}")

    need = set(extra)
    for k in shots:
        need.add(q.JOBS[k][0][0])           # 背景固定取 JOBS 第一项
    for r in need:
        local, win = q.REFS[r]
        if not q.upload(local, win):
            print(f"[{r}] upload FAIL")
            return

    report = {}
    hard = HARD.format(n=args.target)
    for key in shots:
        bg = q.JOBS[key][0][0]
        desc = q.JOBS[key][2]
        base = 91000 + int(re.sub(r"\D", "", key) or 0) * 10
        picked = None
        for i in range(args.tries):
            payload = q.build(key, [bg] + extra, base + i, desc + hard)
            payload["15"]["inputs"]["filename_prefix"] = f"autopick/{key}_{i}"
            res = q.submit(payload, key)
            if "prompt_id" not in res:
                print(f"[{key}#{i}] SUBMIT FAIL {json.dumps(res)[:120]}")
                continue
            hist = q.wait_done(res["prompt_id"], timeout=1200)
            imgs = [x for n in (hist or {}).get("outputs", {}).values() for x in n.get("images", [])]
            if not imgs:
                print(f"[{key}#{i}] no image")
                continue
            tmp = f"{q.ROOT}/source/{key}_try{i}.png"
            ok, _ = q.b64_pull(q.OUT_WIN + imgs[0]["filename"], tmp)
            if not ok:
                print(f"[{key}#{i}] pull FAIL")
                continue
            n = qc_kids_count(tmp)
            print(f"[{key}#{i}] kids={n}")
            if n == args.target:
                os.replace(tmp, f"{q.ROOT}/source/{key}.png")
                picked = i
                break
        report[key] = picked
        print(f"[{key}] PICK={'try%d' % picked if picked is not None else 'NONE'}")

    print("SUMMARY", json.dumps(report, ensure_ascii=False))
    bad = [k for k, v in report.items() if v is None]
    if bad:
        print("NEEDS_RECOMPOSE:", bad, "→ 收窄构图（减到 2 个孩子/近景/背身），别再掷种子")


if __name__ == "__main__":
    main()
