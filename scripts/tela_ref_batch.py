#!/usr/bin/env python3
"""批量 tela 渲染（参考图锁脸，不走逐镜首帧）。

用途：如 12-21 翻拍条1 A 案（30 镜快切）——每镜给 h3_prompt + seed + 参考图（≤4 张），
用 tela_run 的 --ref 锁脸出 clip，不经 tela_shot（tela_shot 只吃 stills/sNN.png 首帧）。

约定（spec）：
  spec["shots"][i] 可含：
    h3_prompt / prompt   —— 必填（写了就直接用；否则拼 action+camera）
    seed                 —— 必填（或 spec["seed"]）
    ref                  —— 字符串或列表；相对仓库根（或绝对）；缺省用 spec["refs"]
    dur 或 frames        —— 目标时长；frames 优先；缺省 frames = quantize(dur)
    ref_size             —— "704x1280"（可选）
  spec["refs"]           —— 全局参考图列表（≤4）
  spec["ref_px"]         —— 参考图缩放（可选，如 "1280"）

量化：frames = max(17, min(362, (round(sec*24)//17)*17))（与 tela_shot.frames_for 一致）

用法：
  python3 scripts/tela_ref_batch.py --spec content/2026-12-21/xxx.json \
      --out-dir content/output/xxx --shots 1-30 --steps 25 --size 704x1280 \
      --audio generate --concurrency 1 --retry 1
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TELA_RUN = os.path.expanduser("~/.agents/skills/tela/scripts/tela_run.py")


def quantize(sec):
    f = int(round(float(sec) * 24))
    return max(17, min(362, (f // 17) * 17 or 17))


def parse_shots(spec_shots, spec):
    a = spec
    out = []
    for i, sh in enumerate(spec_shots, 1):
        prompt = (sh.get("h3_prompt") or sh.get("prompt") or "").strip()
        if not prompt:
            parts = [sh.get("action") or "", sh.get("camera") or ""]
            prompt = "\n".join([p for p in parts if p]).strip()
        if not prompt:
            raise SystemExit(f"shot {i}: 缺 h3_prompt/prompt")
        seed = sh.get("seed", a.get("seed"))
        refs = sh.get("refs") or sh.get("ref", a.get("refs")) or []
        if isinstance(refs, str):
            refs = [refs]
        if not refs and not a.get("allow_no_ref"):
            raise SystemExit(f"shot {i}: 缺 ref（锁脸参考图）")
        fr = sh.get("frames")
        if not fr:
            fr = quantize(sh.get("dur") or a.get("dur") or 1.5)
        out.append({"n": i, "prompt": prompt, "seed": seed, "refs": refs,
                    "frames": int(fr), "ref_size": sh.get("ref_size") or a.get("ref_px")})
    return out


def select(shots, sel):
    if not sel:
        return shots
    keep = []
    for part in sel.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            keep.extend(range(int(a), int(b) + 1))
        elif part:
            keep.append(int(part))
    ks = set(keep)
    return [s for s in shots if s["n"] in ks]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--shots", default="", help="如 1-30 或 1,3,5-8；空=全部")
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--size", default="704x1280")
    ap.add_argument("--audio", default="generate")
    ap.add_argument("--wait-lock", type=int, default=3600)
    ap.add_argument("--retry", type=int, default=1)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--keep", action="store_true", help="已存在的 clip 跳过")
    ap.add_argument("--allow-no-ref", action="store_true",
                    help="允许部分镜无 ref（纯文生镜；如 growup 总账 6 镜）")
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    shots = select(parse_shots(spec["shots"], spec), a.shots)
    clips = os.path.join(a.out_dir, "clips")
    os.makedirs(clips, exist_ok=True)
    fails = []
    t_all = time.time()
    for s in shots:
        out = os.path.join(clips, f"t{s['n']:02d}.mp4")
        if a.keep and os.path.exists(out) and os.path.getsize(out) > 100_000:
            print(f"[batch] s{s['n']} 已存在，跳过", flush=True)
            continue
        pf = os.path.join(clips, f"p{s['n']:02d}.txt")
        open(pf, "w", encoding="utf-8").write(s["prompt"] + "\n")
        cmd = [sys.executable, TELA_RUN, "--prompt-file", pf,
               "--frames", str(s["frames"]), "--steps", str(a.steps),
               "--audio", a.audio, "--size", a.size, "--seed", str(s["seed"]),
               "--out", out, "--wait-lock", str(a.wait_lock)]
        for r in s["refs"]:
            p = r if os.path.isabs(r) else os.path.join(ROOT, r)
            cmd += ["--ref", p + (":" + s["ref_size"] if s.get("ref_size") else "")]
        if a.dry_run:
            print("[batch] DRY", " ".join(cmd), flush=True)
            continue
        ok = False
        for attempt in range(a.retry + 1):
            t0 = time.time()
            print(f"[batch] s{s['n']} 起 ({s['frames']}f, seed {s['seed']}, {len(s['refs'])} refs)"
                  + (f" retry {attempt}" if attempt else ""), flush=True)
            r = subprocess.run(cmd, capture_output=True, text=True)
            good = (r.returncode == 0 and os.path.exists(out) and os.path.getsize(out) > 100_000)
            print(f"[batch] s{s['n']} {'OK' if good else 'FAIL'} {time.time()-t0:.0f}s", flush=True)
            if good:
                ok = True
                break
            tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-3:]
            print("[batch] tail:", " | ".join(tail)[-300:], flush=True)
        if not ok:
            fails.append(s["n"])
    print(f"[batch] DONE {len(shots)-len(fails)}/{len(shots)} ok, fails={fails}, {time.time()-t_all:.0f}s",
          flush=True)
    if fails:
        sys.exit(2)


if __name__ == "__main__":
    main()
