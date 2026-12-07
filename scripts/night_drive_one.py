#!/usr/bin/env python3
"""并行提交单镜 H3 驱动（复用 h3_drama4.drive 的提示词写法）。
用法：python3 scripts/night_drive_one.py <spec.json> <shot_index>
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import h3_drama4  # noqa: E402


def main():
    spec_path, idx = sys.argv[1], int(sys.argv[2])
    spec = json.load(open(spec_path, encoding="utf-8"))
    slug = spec["slug"]
    shot = spec["shots"][idx - 1]
    outdir = os.path.join(ROOT, "content/output", slug)
    still = os.path.join(outdir, "stills", f"s{idx:02d}.png")
    vo = os.path.join(outdir, "vo", f"v{idx:02d}.wav")
    clip = os.path.join(outdir, "clips", f"c{idx:02d}.mp4")
    if os.path.exists(clip):
        print("skip exists", clip, flush=True)
        return
    ok = h3_drama4.drive(
        still, vo,
        shot.get("action", "She looks at the camera."),
        clip,
        shot.get("seed", 81000000 + idx),
        camera=shot.get("camera", "Camera holds a static medium close-up."),
        two=bool(shot.get("two_shot")),
        note=shot.get("drive_note", ""),
        people=shot.get("people"),
    )
    print("drive", slug, idx, ok, flush=True)


if __name__ == "__main__":
    main()
