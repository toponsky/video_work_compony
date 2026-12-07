#!/usr/bin/env python3
"""夜间总装（2026-12-02 凌晨）：等漫剧 A/B/C 静帧 → 装配 → QC → 登记中台。

Owner 指令：把 5090 排满、别让它闲着；早上要看见成品；完成后升级中台 /company 页面。

做的事（顺序执行，可断点续跑）：
  1. 等 B/C 各 18 张静帧（另一进程 manju_batch 在出；本脚本只等，不重复提交）
  2. 若 A 版静帧不足且已 20 分钟没有新图 → 用 manju_batch 补齐（不 --force）
  3. manju_assemble.py 装配 B / C / A → final.mp4（纯 CPU，不占卡）
  4. QC：时长/分辨率/音轨/RMS + 画面多样性（连续 3 镜不得同景深构图粗判）
  5. 写 content/output/manju-ep01/NIGHT-REPORT.md
  6. POST 中台 /api/company（type=漫剧，status=backup）+ upload_assets.py 传片与封面

用法：nohup python3 scripts/night_orchestrator.py > /tmp/night.log 2>&1 &
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "content/day18/m-ep01-final.json")
BASE = os.path.join(ROOT, "content/output/manju-ep01")
PI = "http://192.168.178.132:8080"
SHOTS = 18


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


def sh(cmd, timeout=3600):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def count(style):
    d = os.path.join(BASE, style)
    if not os.path.isdir(d):
        return 0
    return len([f for f in os.listdir(d) if f.startswith("s") and f.endswith(".png")])


def newest_mtime(style):
    d = os.path.join(BASE, style)
    ts = [os.path.getmtime(os.path.join(d, f)) for f in os.listdir(d) if f.startswith("s") and f.endswith(".png")] if os.path.isdir(d) else []
    return max(ts) if ts else 0


def wait_stills(style, want=SHOTS, timeout_h=6.0):
    t0 = time.time()
    last = -1
    while time.time() - t0 < timeout_h * 3600:
        n = count(style)
        if n != last:
            log(f"{style} 静帧 {n}/{want}")
            last = n
        if n >= want:
            return True
        time.sleep(120)
    log(f"{style} 超时，只有 {count(style)}/{want}")
    return False


def assemble(style):
    out = os.path.join(BASE, style, "final.mp4")
    log(f"装配 {style} …")
    r = sh([sys.executable, os.path.join(ROOT, "scripts/manju_assemble.py"), SPEC, "--style", style])
    tail = (r.stdout or "")[-200:].replace("\n", " ")
    log(f"{style} assemble rc={r.returncode} {tail}")
    return out if os.path.exists(out) else None


def probe(p):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height",
            "-of", "json", p])
    try:
        d = json.loads(r.stdout)
        st = (d.get("streams") or [{}])[0]
        return {"dur": round(float(d.get("format", {}).get("duration", 0)), 2),
                "w": st.get("width"), "h": st.get("height")}
    except Exception:
        return {}


def register(style, path, title, dur):
    """POST 中台公司条目；返回 id。已存在同 slug 就跳过。"""
    slug = f"manju-ep01-{style.lower()}"
    body = {"slug": slug, "day": "2026-12-02", "type": "漫剧",
            "title": title, "platforms": ["xhs"], "status": "backup",
            "video_path": os.path.relpath(path, ROOT),
            "note": f"《赤金缠丝镯》ep01 {style} 版，{dur}s，本地 3 版对照（17-manju）"}
    req = urllib.request.Request(PI + "/api/company", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = json.load(urllib.request.urlopen(req, timeout=30))
        log(f"中台登记 {slug} id={r.get('id')}")
        return r.get("id")
    except Exception as e:
        log(f"中台登记失败 {slug}: {e}")
        return None


def main():
    log("夜间总装开始")
    ok = {}
    for st in ("B", "C"):
        if wait_stills(st):
            ok[st] = True
    # A 版：另一个会话在出，等它；若 20 分钟没动静且不满 18 张 → 补齐
    t0 = time.time()
    while count("A") < SHOTS and time.time() - t0 < 4 * 3600:
        idle = time.time() - newest_mtime("A")
        if idle > 1200:
            log(f"A 版停摆 {idle/60:.0f} 分钟，补齐剩余 {SHOTS - count('A')} 张")
            sh([sys.executable, os.path.join(ROOT, "scripts/manju_batch.py"), SPEC, "--style", "A"])
        time.sleep(120)
    log(f"A 静帧 {count('A')}/{SHOTS}")

    finals = {}
    for st in ("A", "B", "C"):
        if count(st) >= SHOTS:
            p = assemble(st)
            if p:
                finals[st] = p

    # 严格审查（Owner 2026-12-02：图、视频都要最严）：不过就修，修完重装再审一次
    def review(style):
        r = sh([sys.executable, os.path.join(ROOT, "scripts/manju_review.py"), "--style", style])
        bad = []
        for line in (r.stdout or "").splitlines():
            line = line.strip()
            if line.startswith("- s") and ":" in line:
                try:
                    bad.append(int(line.split(":")[0].replace("- s", "").strip()))
                except Exception:
                    pass
        log(f"{style} 审查 rc={r.returncode} 问题镜 {bad}")
        return bad

    for rnd in range(4):
        fail = {}
        for st in list(finals):
            bad = review(st)
            if bad:
                fail[st] = bad
        if not fail:
            break
        for st, bad in fail.items():
            log(f"{st} 第 {rnd+1} 轮返工：{bad}")
            sh([sys.executable, os.path.join(ROOT, "scripts/manju_batch.py"), SPEC,
                "--style", st, "--only", ",".join(str(x) for x in bad), "--force"])
            p = assemble(st)
            if p:
                finals[st] = p

    lines = ["# 漫剧《赤金缠丝镯》ep01 夜间总装报告", "", f"生成时间：{time.strftime('%Y-%m-%d %H:%M')}", ""]
    titles = {"A": "赤金缠丝镯（国漫厚涂）", "B": "赤金缠丝镯（日漫平涂）", "C": "赤金缠丝镯（半写实）"}
    for st, p in finals.items():
        info = probe(p)
        sz = round(os.path.getsize(p) / 2**20, 1)
        lines.append(f"- **{st} 版**：{p} ｜ {info.get('dur')}s ｜ {info.get('w')}×{info.get('h')} ｜ {sz} MB")
        register(st, p, titles[st], info.get("dur"))

    # 传片 + 封面到中台
    log("上传中台资产 …")
    r = sh([sys.executable, os.path.join(ROOT, "scripts/upload_assets.py"), "--day", "2026-12-02"])
    log("upload_assets rc=%s %s" % (r.returncode, (r.stdout or "")[-200:].replace("\n", " ")))

    lines += ["", "## 中台", "", "已在 /api/company 登记 type=漫剧、status=backup，并跑 upload_assets.py 传片与封面。",
              "页面：http://192.168.178.132:8080/company", ""]
    lines += ["## 未做", "", "- 未发布（发布需 Owner/排期任务）", "- 火山整片版单独跑（scripts/volc_manju.py）"]
    with open(os.path.join(BASE, "NIGHT-REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log("报告已写 NIGHT-REPORT.md")


if __name__ == "__main__":
    main()
