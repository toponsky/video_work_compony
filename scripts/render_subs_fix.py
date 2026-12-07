#!/usr/bin/env python3
"""字幕长句换行修复 + 重烧片（2026-12-02 夜间批次）。

问题：h3_drama4 的 ASS 头没写 WrapStyle，libass 默认不在 CJK 上自动换行，
29 字的第 3 镜台词会顶出画面左右两侧（首字被切掉）。
做法：给 subs.ass 补 WrapStyle: 0 → 用 withaudio.mp4 重烧字幕 + 钩子 + AI 标识 → add_end_hook。

用法：python3 scripts/render_subs_fix.py <spec.json>
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def esc(t):
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "").replace("%", "\\%")


def main():
    spec_path = sys.argv[1]
    spec = json.load(open(spec_path, encoding="utf-8"))
    slug = spec["slug"]
    d = os.path.join(ROOT, "content/output", slug)
    subs = os.path.join(d, "subs.ass")
    subs_fix = os.path.join(d, "subs_wrap.ass")
    base = os.path.join(d, "withaudio.mp4")
    out = os.path.join(d, "final_wrap.mp4")
    if not (os.path.exists(subs) and os.path.exists(base)):
        sys.exit(f"缺 {subs} 或 {base}")

    txt = open(subs, encoding="utf-8").read()
    if "WrapStyle" not in txt:
        txt = txt.replace("PlayResY: 1920", "PlayResY: 1920\nWrapStyle: 0", 1)

    # libass 对纯中文长句不做自动换行（实测 WrapStyle:0 也不换），这里按标点手动插 \\N，
    # 每行控制在 16 字以内，避免顶出画面被切掉首字。
    def wrap_line(text, limit=16):
        if len(text) <= limit:
            return text
        mid = len(text) // 2
        cuts = [m.end() for m in re.finditer(r"[。！？，；]", text)]
        if not cuts:
            return text[:mid] + "\\N" + text[mid:]
        best = min(cuts, key=lambda c: abs(c - mid))
        return text[:best] + "\\N" + text[best:]

    out_lines = []
    for ln in txt.splitlines():
        if ln.startswith("Dialogue:"):
            head, sep, body = ln.partition(",,0,0,0,,")
            if sep:
                ln = head + sep + wrap_line(body)
        out_lines.append(ln)
    txt = "\n".join(out_lines) + "\n"
    open(subs_fix, "w", encoding="utf-8").write(txt)

    hook = spec.get("hook", "")
    vf = (f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,ass={subs_fix},"
          f"drawtext=fontfile='{FONT}':text='{esc(hook)}':"
          f"fontcolor=white:fontsize=58:box=1:boxcolor=black@0.75:boxborderw=22:"
          f"x=(w-text_w)/2:y=150:enable='lt(t,1.6)',"
          f"drawtext=fontfile='{FONT}':text='AI 生成':"
          f"fontcolor=white@0.85:fontsize=32:box=1:boxcolor=black@0.45:boxborderw=10:x=40:y=h-80")
    r = sh(["ffmpeg", "-y", "-i", base, "-vf", vf, "-c:v", "libx264", "-crf", "19", "-preset", "medium",
            "-c:a", "copy", "-movflags", "+faststart", out])
    if not os.path.exists(out):
        sys.exit("重烧失败：" + (r.stderr or "")[-400:])

    if spec.get("end_hook"):
        r = sh([sys.executable, os.path.join(ROOT, "scripts/add_end_hook.py"), "--video", out,
                "--text", spec["end_hook"], "--hold", str(spec.get("end_hold", 1.3)), "--y", "0.12"])
        print("end_hook", r.returncode == 0)

    old = os.path.join(d, "final.presubfix.mp4")
    if os.path.exists(os.path.join(d, "final.mp4")) and not os.path.exists(old):
        os.replace(os.path.join(d, "final.mp4"), old)
    os.replace(out, os.path.join(d, "final.mp4"))
    print("re-rendered", os.path.join(d, "final.mp4"))


if __name__ == "__main__":
    main()
