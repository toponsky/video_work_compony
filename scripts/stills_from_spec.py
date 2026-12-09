#!/usr/bin/env python3
"""从 spec 批量出首帧/尾帧静帧（qwen_compose，ComfyUI 合成）。

用法：
  python3 scripts/stills_from_spec.py --spec content/2026-12-07/c03-midnight-v2.json --out-dir content/output/20261207-c03-midnight
  python3 scripts/stills_from_spec.py --spec ... --shots 1,2 --keep   # 已有的不重出

产物：<out-dir>/stills/s01.png（首帧）、s01_end.png（尾帧，spec 有 end_prompt 才出）
每张出完立刻跑 still_gate 的单张判脚不好做，统一出完后跑：
  python3 scripts/still_gate.py --dir <out-dir>/stills --sign 开发部
"""
import argparse, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QWEN = os.path.join(ROOT, "scripts", "qwen_compose.py")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--shots", default="")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--seed-offset", type=int, default=0)
    ap.add_argument("--denoise", type=float, default=1.0, help="传给 qwen_compose；立绘类镜头用 0.85 保留背景")
    ap.add_argument("--char", default="", help="覆盖 spec 里的人物卡（用某张已出的静帧当人物参考更稳）")
    ap.add_argument("--scene", default="", help="覆盖场景图")
    ap.add_argument("--engine", default="linseek", choices=["linseek","qwen"], help="图源：Owner 2026-12-09 起默认 linseek（GPT Image 2.6 Sunburst）")
    ap.add_argument("--w", type=int, default=864)
    ap.add_argument("--h", type=int, default=1536)
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    slug = spec["slug"]
    outdir = a.out_dir or os.path.join(ROOT, "content/output", slug)
    stills = os.path.join(outdir, "stills")
    os.makedirs(stills, exist_ok=True)
    idx = [int(x) for x in a.shots.split(",") if x.strip()] or list(range(1, len(spec["shots"]) + 1))

    for i in idx:
        shot = spec["shots"][i - 1]
        c = shot["compose"]
        seed = int(shot.get("seed", 42)) + a.seed_offset
        jobs = [("s%02d.png" % i, c.get("prompt"), shot.get("end_prompt") is not None and "first")]
        if shot.get("end_prompt"):
            jobs.append(("s%02d_end.png" % i, shot["end_prompt"], "end"))
        for fname, prompt, kind in jobs:
            out = os.path.join(stills, fname)
            if a.keep and os.path.exists(out) and os.path.getsize(out) > 100_000:
                print(f"[stills] {fname} 已存在，跳过", flush=True)
                continue
            if a.engine == "linseek":
                # Owner 2026-12-09：图片改用 LinSeek GPT Image 2.6 Sunburst（本地 qwen/h3 停用）
                # 站外只接受 1024x1024 / 1024x1536 / 1536x1024，出图后按目标比例 center-crop
                pf = os.path.join(stills, f"_{fname}.prompt.txt")
                open(pf, "w", encoding="utf-8").write((prompt or "") + "\n")
                raw = os.path.join(stills, f"_{fname}.raw.png")
                lc = [sys.executable, os.path.join(ROOT, "scripts", "linseek_image.py"),
                      "--prompt-file", pf, "--out", raw, "--size", "1024x1536"]
                ref = a.char or c.get("char")
                if ref:
                    lc += ["--ref", ref]
                t0 = time.time()
                print(f"[stills] {fname} (linseek) ...", flush=True)
                r = subprocess.run(lc, capture_output=True, text=True)
                if r.returncode != 0 or not os.path.exists(raw):
                    print((r.stdout or "")[-500:], flush=True); print((r.stderr or "")[-500:], flush=True)
                    sys.exit(f"[stills] {fname} linseek 失败")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf",
                                f"scale={a.w}:{a.h}:force_original_aspect_ratio=increase,crop={a.w}:{a.h}",
                                out], check=True)
                os.remove(raw)
                print(f"[stills] {fname} ok {time.time() - t0:.0f}s", flush=True)
                continue

            cmd = [sys.executable, QWEN,
                   "--scene", a.scene or c["scene"], "--char", a.char or c["char"],
                   "--prompt", prompt, "--out", out,
                   "--seed", str(seed + (0 if kind == "first" else 1)),
                   "--w", str(a.w), "--h", str(a.h)]
            if c.get("neg"):
                cmd += ["--neg", c["neg"]]
            # 双人镜头：spec 里 compose.prop 是第二个人（image3），必须传，不然模型自己编一个
            prop = c.get("prop") or ""
            if prop:
                cmd += ["--prop", prop]
            if a.denoise != 1.0:
                cmd += ["--denoise", str(a.denoise)]
            t0 = time.time()
            print(f"[stills] {fname} seed={seed + (0 if kind == 'first' else 1)} ...", flush=True)
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0 or not os.path.exists(out):
                print((r.stdout or "")[-800:], flush=True)
                print((r.stderr or "")[-800:], flush=True)
                sys.exit(f"[stills] {fname} 失败")
            print(f"[stills] {fname} ok {time.time() - t0:.0f}s", flush=True)

    print(f"[stills] 完成 -> {stills}", flush=True)


if __name__ == "__main__":
    main()
