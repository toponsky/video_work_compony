#!/usr/bin/env python3
"""tela 出镜适配层：把我们的 spec（首帧/尾帧/action/台词）翻译成 tela 调用。

2026-12-07 Owner 定：H3 视频一律走 tela（MV 数字人口型与 H3 生图仍走 ComfyUI）。

用法：
  python3 scripts/tela_shot.py --spec content/2026-12-07/c01-diet-v2.json --shots 1
  python3 scripts/tela_shot.py --spec ... --shots 1,2,3 --concat --out-dir content/output/xxx

参数：
  --steps 25（正式）/ 8（草稿）
  --audio generate|none|forced
  --size 704x1280
"""
import argparse, json, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TELA_RUN = os.path.expanduser("~/.agents/skills/tela/scripts/tela_run.py")


def frames_for(seconds):
    f = int(round(seconds * 24))
    return max(17, min(362, (f // 17) * 17 or 17))


def shot_prompt(shot):
    """优先用 spec 里由 pro 按 H3 官方三字段（时间锚/(S1)/<d>/语速）写好的 h3_prompt。

    2026-12-07：旧写法（action + camera + 一句 "She speaks in Mandarin…"）没有时间锚、
    没有说话人 ID、没有声线/语速，H3 原生出声靠运气——文档 §3/§4 明确要求这些。
    """
    if (shot.get("h3_prompt") or "").strip():
        return shot["h3_prompt"].strip()

    parts = []
    act = (shot.get("action") or "").strip()
    cam = (shot.get("camera") or "").strip()
    if act:
        parts.append(act)
    if cam:
        parts.append(f"Camera: {cam}.")
    line = (shot.get("line") or "").strip()
    if line:
        parts.append(f'She speaks in Mandarin Chinese, one continuous take: "{line}"')
    parts.append("No subtitles, no on-screen text, no second person.")
    return " ".join(parts)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--shots", default="", help="逗号分隔；空=全部")
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--steps", type=int, default=25)
    ap.add_argument("--audio", default="generate")
    ap.add_argument("--size", default="704x1280")
    ap.add_argument("--concat", action="store_true")
    ap.add_argument("--keep", action="store_true", help="已存在的镜不重出")
    ap.add_argument("--wait-lock", type=int, default=1800, help="等 GPU 锁的上限秒数")
    ap.add_argument("--allow-no-end", action="store_true", help="允许没有尾帧（只做首帧驱动，非默认）")
    a = ap.parse_args()

    spec_path = a.spec if os.path.isabs(a.spec) else os.path.join(ROOT, a.spec)
    spec = json.load(open(spec_path, encoding="utf-8"))
    slug = spec["slug"]
    outdir = a.out_dir or os.path.join(ROOT, "content/output", slug)
    clips = os.path.join(outdir, "clips")
    stills = os.path.join(outdir, "stills")
    os.makedirs(clips, exist_ok=True)

    idx = [int(x) for x in a.shots.split(",") if x.strip()] or list(range(1, len(spec["shots"]) + 1))
    made = []
    for i in idx:
        shot = spec["shots"][i - 1]
        out = os.path.join(clips, f"t{i:02d}.mp4")
        if a.keep and os.path.exists(out) and os.path.getsize(out) > 200_000:
            print(f"[tela] s{i} 已存在，跳过", flush=True)
            made.append(out)
            continue
        first = os.path.join(stills, f"s{i:02d}.png")
        last = os.path.join(stills, f"s{i:02d}_end.png")
        if not os.path.exists(first):
            sys.exit(f"缺首帧 {first}")
        # 2026-12-07 Owner 定：视频一律用「首尾帧」驱动。
        # 缺尾帧不许静默退化成只锁首帧——那样动作落点和人物都会漂。
        if not os.path.exists(last) and not a.allow_no_end:
            sys.exit(f"缺尾帧 {last}：首尾帧驱动是本线硬要求（首帧/尾帧/动作三种提示词分开写）。"
                     f"补 end_prompt 出尾帧；确实只做首帧就显式加 --allow-no-end")
        pf = os.path.join(clips, f"p{i:02d}.txt")
        open(pf, "w", encoding="utf-8").write(shot_prompt(shot) + "\n")
        fr = frames_for(float(shot.get("dur", 10.5)))
        cmd = [sys.executable, TELA_RUN, "--prompt-file", pf, "--first-frame", first,
               "--frames", str(fr), "--steps", str(a.steps), "--audio", a.audio,
               "--size", a.size, "--seed", str(shot.get("seed", 42)), "--out", out, "--wait-lock", str(a.wait_lock)]
        if os.path.exists(last):
            cmd += ["--last-frame", last]
        print(f"[tela] s{i}: {fr} 帧 / {a.steps} 步 / {'首尾帧' if os.path.exists(last) else '仅首帧'}", flush=True)
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True)
        tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-3:]
        print("\n".join(tail), flush=True)
        if r.returncode != 0 or not os.path.exists(out):
            sys.exit(f"[tela] s{i} 失败")
        print(f"[tela] s{i} done {time.time()-t0:.0f}s", flush=True)
        made.append(out)

    if a.concat and len(made) >= 2:
        lst = os.path.join(clips, "concat.txt")
        open(lst, "w").write("".join(f"file '{os.path.abspath(m)}'\n" for m in made))
        final = os.path.join(outdir, "final-tela.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                        "-c:v", "libx264", "-crf", "20", "-preset", "medium",
                        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final], check=True)
        print("[tela] concat ->", final, flush=True)


if __name__ == "__main__":
    main()
