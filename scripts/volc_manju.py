#!/usr/bin/env python3
"""漫剧「火山整片版」：按集时长切 15 秒片段，逐条提交 Doubao-Seedance-2.0，最后拼接。

背景（company/17-manju.md §7）：第 1 集要做「本地 3 版 + 火山 1 版」对照，
火山整片 240 秒 ≈ 1 元/秒 ≈ 240 元（实测 15 秒 14.94 元）；单条最长 15 秒，所以要切成 16 条再拼。

用法：
  # 先看要花多少钱、每条写什么（不花钱）
  python3 scripts/volc_manju.py --spec content/day18/m-ep01-final.json --style A --dry

  # 只跑第 1 条做验证（约 15 元，1 元/秒）
  python3 scripts/volc_manju.py --spec ... --style A --test 1

  # 整片约 13–16 条（≈1 元/秒，约 195–240 元）
  python3 scripts/volc_manju.py --spec ... --style A --clips 16

说明：
  · 火山只吃公网图片 URL，我们的静帧在局域网里，所以**不带参考图**，角色一致性靠文字锚点。
    这也是它只能当「画面对照版」、不能当交付版的原因。
  · 生成的片段自带音轨；默认保留（对照看整体观感），`--mute` 可静音后再拼。
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

STYLE = {
    "A": "thick oil-paint illustration, visible brushstrokes, strong chiaroscuro and rim light, deep warm brown and ink palette, cinematic, period-accurate Song dynasty setting",
    "B": "Japanese anime cel-shading, clean line art, high saturation, soft gradient lighting, period-accurate Song dynasty setting",
    "C": "photorealistic semi-live-action render, natural skin with visible pores, cinematic shallow depth of field, period-accurate Song dynasty setting",
}
# 人物文字锚点（火山没有参考图，只能靠这几句锁人）
CAST = {
    "zhiwei": "a 22-year-old woman with a pale oval face, cold gaze, a tiny mole under her left eye, black hair in a simple bun with one silver hairpin, wearing a dai-blue (dark teal) jacket",
    "liushi": "a woman in her forties with a round face, thin arched eyebrows, a false warm smile, hair in a heavy bun with gold pins, wearing a deep purple brocade jacket",
    "zhirou": "an 18-year-old girl with a pointed chin, almond eyes, a pouty mouth, hair in a small side bun, wearing a pale lilac dress",
    "shenfu": "a middle-aged official, only seen from the side or back",
}
COST_PER_SEC = 0.996   # 2026-12-02 实测：15 秒扣 14.94 元（不是 0.5 元/秒）


def shots_timeline(spec):
    """[(start, end, shot), ...]，用每镜的 sec。"""
    t = 0.0
    out = []
    for s in spec["shots"]:
        sec = float(s.get("sec") or 10)
        out.append((t, t + sec, s))
        t += sec
    return out, t


def seg_prompt(style, seg_shots, idx, total):
    who = []
    for _, _, s in seg_shots:
        w = s.get("who") or "zhiwei"
        if w not in who:
            who.append(w)
    cast = "; ".join(CAST.get(w, CAST["zhiwei"]) for w in who)
    parts = []
    for _, _, s in seg_shots:
        cam = s.get("camera") or ""
        parts.append(f"{s.get('subject','')}{(' ' + cam + '.') if cam else ''}")
    body = " ".join(parts)
    return (f"{STYLE[style]}. Vertical 9:16 cinematic period drama, Song dynasty China, snow and candlelight. "
            f"Cast: {cast}. "
            f"Beat {idx + 1} of {total}: {body} "
            f"Continuous live motion, natural acting, no on-screen text, no watermark, no extra people.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--style", default="A")
    ap.add_argument("--out", default=None, help="输出目录，默认 content/output/<slug>/volc")
    ap.add_argument("--clip", type=float, default=15.0, help="单条最长（火山上限 15 秒）")
    ap.add_argument("--clips", type=int, default=0, help="总条数；0 = 按片长自动算")
    ap.add_argument("--test", type=int, default=0, help="只跑前 N 条（验证用）")
    ap.add_argument("--mute", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--concat", action="store_true", help="全部跑完后拼接")
    a = ap.parse_args()

    spec = json.load(open(a.spec, encoding="utf-8"))
    tl, total = shots_timeline(spec)
    n = a.clips or max(1, int(round(total / a.clip)))
    slug = spec.get("slug") or os.path.splitext(os.path.basename(a.spec))[0]
    outdir = a.out or os.path.join(ROOT, "content", "output", slug, "volc")
    os.makedirs(outdir, exist_ok=True)

    segs = []
    for k in range(n):
        s0, s1 = total * k / n, total * (k + 1) / n
        inner = [x for x in tl if x[1] > s0 + 0.01 and x[0] < s1 - 0.01] or [tl[min(len(tl) - 1, k)]]
        segs.append((k, inner))
    cost = n * a.clip * COST_PER_SEC
    print(f"片长 {total:.1f}s → 切 {n} 条 × {a.clip:g}s → 预计 {cost:.0f} 元（{COST_PER_SEC} 元/秒）", flush=True)
    if a.dry:
        for k, inner in segs:
            print(f"\n--- clip {k+1}/{n}  镜 {[x[2]['i'] for x in inner]}")
            print(seg_prompt(a.style, inner, k, n))
        return

    limit = a.test or n
    made = []
    for k, inner in segs[:limit]:
        dst = os.path.join(outdir, f"v{k+1:02d}.mp4")
        if os.path.exists(dst) and os.path.getsize(dst) > 100000:
            print(f"skip existing {os.path.basename(dst)}", flush=True)
            made.append(dst)
            continue
        pf = os.path.join(tempfile.mkdtemp(), f"p{k+1}.txt")
        open(pf, "w", encoding="utf-8").write(seg_prompt(a.style, inner, k, n))
        print(f"[{k+1}/{limit}] 提交火山…", flush=True)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "volc_render.py"),
                            "--prompt-file", pf, "--out", dst, "--duration", str(int(a.clip)),
                            "--ratio", "9:16"], capture_output=True, text=True, timeout=2400)
        print((r.stdout or "").strip()[-300:], flush=True)
        if os.path.exists(dst):
            made.append(dst)
        else:
            print(f"clip {k+1} 失败：{r.stderr[-300:]}", flush=True)

    if a.concat and len(made) == n:
        lst = os.path.join(outdir, "list.txt")
        open(lst, "w", encoding="utf-8").write("\n".join(f"file '{p}'" for p in made))
        final = os.path.join(outdir, "volc-full.mp4")
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", final])
        print("拼接完成", final, flush=True)
    print(f"完成 {len(made)}/{n} 条，花费约 {len(made) * a.clip * COST_PER_SEC:.0f} 元", flush=True)


if __name__ == "__main__":
    main()
