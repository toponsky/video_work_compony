#!/usr/bin/env python3
"""给 company 条目生成缩略图并把成片传到 Pi，回填 cover/url。
用法：python3 scripts/upload_assets.py [--day 2026-11-25]
"""
import argparse, json, os, subprocess, tempfile, urllib.request, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080"
SSH = "pi5@192.168.178.132"
REMOTE = "/opt/videostats/data/assets"

def last_method(slug, root):
    """从 state/publish-channels.log 取该 slug 最后一次发布方式（api/ui）。"""
    pth = os.path.join(root, "state", "publish-channels.log")
    m = None
    if os.path.exists(pth):
        for line in open(pth, encoding="utf-8"):
            parts = line.split()
            if len(parts) >= 3 and parts[1] == slug:
                m = parts[2]
    return m

def patch(slug, body):
    req = urllib.request.Request(f"{PI}/api/company/{slug}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="PATCH")
    urllib.request.urlopen(req, timeout=15).read()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=None)
    ap.add_argument("--force", action="store_true", help="已有封面/链接也重传（默认跳过）")
    a = ap.parse_args()
    data = json.load(urllib.request.urlopen(PI + "/api/company", timeout=15))
    items = [i for i in data["items"] if (not a.day or i["day"] == a.day)]
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "covers"), exist_ok=True)
    os.makedirs(os.path.join(tmp, "videos"), exist_ok=True)
    todo = []
    seen_paths = {}
    for it in items:
        vp = it.get("video_path")
        if not vp: continue
        local = os.path.join(ROOT, vp)
        if not os.path.exists(local): continue
        if not a.force and it.get("cover") and it.get("url"):
            continue
        # 两条目指向同一个源文件 = 必然串号（2026-12-02 /videos/32 被 /videos/33 覆盖）
        prev = seen_paths.get(vp)
        if prev:
            print(f"COLLISION {it['slug']} 与 {prev} 共用 video_path={vp}，跳过；先修登记路径", flush=True)
            continue
        seen_paths[vp] = it["slug"]
        rid = it["id"]
        cover = os.path.join(tmp, "covers", f"{rid}.jpg")
        subprocess.run(["ffmpeg", "-y", "-ss", "1", "-i", local, "-frames:v", "1",
                        "-vf", "scale=360:-2", cover], capture_output=True)
        shutil.copy(local, os.path.join(tmp, "videos", f"{rid}.mp4"))
        todo.append((it, rid))
    if not todo:
        print("nothing to upload"); return
    subprocess.run(["scp", "-q", "-r", os.path.join(tmp, "covers"), os.path.join(tmp, "videos"), f"{SSH}:{REMOTE}/"], check=True)
    for it, rid in todo:
        body = {"cover": f"/covers/{rid}.jpg", "url": f"/videos/{rid}.mp4"}
        if it.get("status") == "published":
            if not it.get("publish_method"):
                m = last_method(it["slug"], ROOT)
                if m: body["publish_method"] = m
            if not it.get("versions_json"):
                body["versions_json"] = json.dumps(
                    [{"label": it.get("variant") or "v1", "url": f"/videos/{rid}.mp4"}], ensure_ascii=False)
        # 制作工时：h3_drama4 落在成片目录的 prod.json（中台「制作生产」列）
        vp = it.get("video_path") or ""
        prodp = os.path.join(os.path.dirname(os.path.join(ROOT, vp)), "prod.json")
        if os.path.exists(prodp):
            try:
                pd = json.load(open(prodp, encoding="utf-8"))
                if pd.get("started_at"):
                    body["prod_started_at"] = pd["started_at"]
                    if pd.get("finished_at"):
                        import datetime as _dt
                        a = _dt.datetime.fromisoformat(pd["started_at"])
                        b = _dt.datetime.fromisoformat(pd["finished_at"])
                        body["prod_span_s"] = int((b - a).total_seconds())
            except Exception as e:
                print("PROD_SKIP", it["slug"], str(e)[:80])
        patch(it["slug"], body)
        # 验证链接真能播：2026-11-27 中台换版丢了 /videos 路由，链接全变成 HTML 首页
        ok = False
        try:
            rq = urllib.request.Request(f"{PI}/videos/{rid}.mp4", headers={"Range": "bytes=0-1023"})
            with urllib.request.urlopen(rq, timeout=15) as resp:
                ok = (resp.headers.get("Content-Type") or "").startswith("video/")
        except Exception:
            ok = False
        print("ok" if ok else "LINK_FAIL", it["slug"], f"/videos/{rid}.mp4")
    shutil.rmtree(tmp, ignore_errors=True)

if __name__ == "__main__":
    main()
