#!/usr/bin/env python3
"""把 assets/lines/_variants 与 _voicevar 里的候选上传到 Pi 并注册为 v2..v5。
完成后发一次邮件（带选择页链接）。--email 才发。
"""
import argparse, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "http://192.168.178.132:8080"
PI = "pi5@192.168.178.132"
PAGE = f"{API}/assets"

def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--email", action="store_true"); a = ap.parse_args()
    vdir = os.path.join(ROOT, "assets", "lines", "_variants")
    qdir = os.path.join(ROOT, "assets", "lines", "_qwenvar")
    adir = os.path.join(ROOT, "assets", "lines", "_voicevar")
    # 1) 上传
    for d, sub in ((vdir, "lines/_variants"), (qdir, "lines/_qwenvar"), (adir, "lines/_voicevar")):
        if os.path.isdir(d) and os.listdir(d):
            subprocess.run(["rsync", "-az", d + "/", f"{PI}:/opt/videostats/data/assets/videos/{sub}/"], check=True)
    # 2) 注册
    n = 0
    for d, sub in ((vdir, "_variants"), (qdir, "_qwenvar"), (adir, "_voicevar")):
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            base, ext = os.path.splitext(f)
            parts = base.split("__")
            if len(parts) != 4: continue
            line, cat, slug, ver = parts
            url = f"/videos/lines/{sub}/{f}"
            post("/api/assets/option", {"line": line, "category": cat, "slug": slug,
                                        "opt_key": ver, "url": url, "note": "自动生成候选"})
            n += 1
    print("注册候选", n)
    # 3) 统计
    lines = json.load(urllib.request.urlopen(API + "/api/assets/lines", timeout=15))["lines"]
    print(json.dumps(lines, ensure_ascii=False))
    if a.email:
        body = ("资产候选已生成完毕，共注册 %d 个候选（每条线每个资产 5 个）。\n\n" % n +
                "去这里逐个点选（每行最后一列就是你的选择）：\n%s\n\n" % PAGE +
                "选完立即生效，今晚 01:00 的生产会按你的选择执行。\n" +
                "没选的资产会让生产停工并再发一次提醒。\n\n当前状态：\n" +
                "\n".join(f"  - {l['line']}: {l['items']} 项资产，未选 {l['unselected']}" for l in lines))
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "notify_email.py"),
                        "--subject", "【视频翻拍公司】资产候选已就绪，请逐项点选",
                        "--body", body], timeout=120)
        print("邮件已发（一次）")

if __name__ == "__main__":
    main()
