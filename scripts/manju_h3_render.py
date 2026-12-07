#!/usr/bin/env python3
"""漫剧动效：每镜「静帧 + 配音」喂给 H3，生成会动、有表情、口型对得上的片段。

与 manju_assemble.py 的区别：
  - assemble 是静帧 + 推镜（动态漫画，Owner 否了）
  - 本脚本走 H3 图生视频，人物有动作和表情变化，再混合干净音轨（丢 H3 原声）

用法：
  python3 scripts/manju_h3_render.py content/day18/m-ep01-final.json --style A
  python3 scripts/manju_h3_render.py ... --only 3,16 --force
产物：content/output/manju-ep01/<style>-motion/clips/cXX.mp4（断点续跑）
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STYLE = {
    "A": "thick oil-paint illustration, visible brushstrokes, strong chiaroscuro and rim light, "
         "deep warm brown and ink palette, cinematic, period-accurate Song dynasty hanfu",
    "B": "Japanese anime cel-shading, clean line art, high saturation, soft gradient lighting",
    "C": "photorealistic semi-live-action render, natural skin with visible pores, cinematic shallow depth of field",
}


def sh(cmd, timeout=3600):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def write_prompt(s, style, out_path):
    # subject 只给景别和光线，action 才是位移与表情的来源。
    # 只用 subject 实测动作幅度 2-6%（判不合格），必须把 action 写进驱动描述。
    act = s.get("action") or ""
    body = (f"{act}. Framing: {s['subject']}. Her chest rises and falls, she blinks naturally, "
            f"lips move as she speaks.")
    p = ("For the target video, at 0.00 seconds into the target video, <Picture 1> (from [Shot 1]) is fully referenced.\n\n"
         f"integrated_multimodal_description: [Shot 1] {STYLE[style]}. The person in <Picture 1> stays in the same room, "
         f"preserving face, hair, clothing, room and lighting. {body} No other people.\n\n"
         "overall_soundscape: quiet room tone only.\nnon_diegetic_music: none.\n")
    open(out_path, "w", encoding="utf-8").write(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--style", default="A")
    ap.add_argument("--only", default="")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    src = os.path.join(ROOT, "content", "output", "manju-ep01", a.style)
    out = os.path.join(ROOT, "content", "output", "manju-ep01", f"{a.style}-motion")
    os.makedirs(os.path.join(out, "clips"), exist_ok=True)
    only = {int(x) for x in a.only.split(",") if x.strip()} if a.only else None

    done = 0
    for s in spec["shots"]:
        i = s["i"]
        if only and i not in only:
            continue
        clip = os.path.join(out, "clips", f"c{i:02d}.mp4")
        if os.path.exists(clip) and not a.force:
            print(f"  s{i:02d} 已有", flush=True)
            continue
        still = os.path.join(src, f"s{i:02d}.png")
        vo = os.path.join(src, "vo", f"v{i:02d}.wav")
        if not os.path.exists(still):
            print(f"  s{i:02d} 缺静帧，跳过", flush=True); continue
        pf = f"/tmp/h3m_{a.style}_{i:02d}.txt"
        write_prompt(s, a.style, pf)
        audio = vo if os.path.exists(vo) else "none"
        # 镜长：H3 上限 15 秒。驱动音频只有两三秒时它会按 5 秒出片（实测），
        # 所以把音轨补静音到目标长度，H3 就按目标时长生成，台词位置不变。
        target = min(15.0, max(s["sec"] * 1.25, 8.0))
        if audio != "none":
            padded = f"/tmp/h3m_{a.style}_{i:02d}_pad.wav"
            sh(["ffmpeg", "-y", "-v", "error", "-i", audio, "-af", "apad",
                "-t", f"{target:.2f}", "-ar", "48000", "-ac", "1", padded])
            if os.path.exists(padded) and os.path.getsize(padded) > 2000:
                audio = padded
        cmd = [sys.executable, os.path.join(ROOT, "scripts", "h3_audio_drive.py"),
               "--image", still, "--audio", audio, "--prompt", pf, "--out", clip,
               "--w", "640", "--h", "1152", "--seed", str(770000 + i)]
        if audio == "none":
            cmd += ["--seconds", str(target)]
        r = sh(cmd, timeout=3600)
        ok = os.path.exists(clip)
        print(f"{'OK ' if ok else 'ERR'} s{i:02d} {s['scene']}/{s.get('who')} "
              f"{(str(os.path.getsize(clip)//1024)+'KB') if ok else (r.stdout or r.stderr)[-120:]}", flush=True)
        done += ok
    print(f"完成 {done} 镜 -> {out}")


if __name__ == "__main__":
    main()
