#!/usr/bin/env python3
"""小红书单条笔记：读页面数据 + 下载视频/图片。

用法：
  python3 scripts/xhs_note.py "https://www.rednote.com/discovery/item/<id>?xsec_token=..." 
  python3 scripts/xhs_note.py <note_id> --out research/xhs-refs/myslug

产出：<out>/video.mp4、<out>/note.json（作者、赞/藏/评/转、时长、分辨率、原始 URL）。
登录态：ego 空间 `xhs-note-test`（profile「视频翻拍公司」），无 `--out` 时落到 /tmp/xhs-<note_id>/。
"""
import argparse, json, os, subprocess, sys, urllib.parse

SPACE = "xhs-note-test"
PROFILE = "Profile 2"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

NODE_JS = r"""
const target = __TARGET__;
let task;
try { task = await taskSpace("__SPACE__"); }
catch (e) { task = await taskSpace("__SPACE__", { profileId: "__PROFILE__" }); }
const p = task.page("p1");
try { await p.goto(target, { timeout: 45000 }); }
catch (e) { console.log("__ERR__" + e.message.slice(0, 200)); process.exit(0); }
await p.waitForFunction(() => {
  const m = window.__INITIAL_STATE__ && window.__INITIAL_STATE__.note
    && window.__INITIAL_STATE__.note.noteDetailMap;
  return m && Object.keys(m).length > 0;
}, undefined, { timeout: 25000 }).catch(() => {});
// 媒体流信息要等播放器起播才注入：先让它播（静音），再等 h264 或 .mp4 请求出现
await p.evaluate(() => {
  const v = document.querySelector("video");
  if (v && v.paused) { v.muted = true; v.play && v.play().catch(() => {}); }
}).catch(() => {});
await p.waitForFunction(() => {
  const s = window.__INITIAL_STATE__;
  const map = (s && s.note && s.note.noteDetailMap) || {};
  const k = Object.keys(map)[0];
  const h = map[k] && map[k].note && map[k].note.video && map[k].note.video.media
    && map[k].note.video.media.stream && map[k].note.video.media.stream.h264;
  const perf = performance.getEntriesByType("resource").some((r) => /\.mp4/.test(r.name));
  return (h && h.length > 0) || perf;
}, undefined, { timeout: 20000 }).catch(() => {});
await p.waitForTimeout(1000);
const out = await p.evaluate(() => {
  const s = window.__INITIAL_STATE__ || {};
  const map = (s.note && s.note.noteDetailMap) || {};
  const keys = Object.keys(map);
  const raw = map[keys[0]] || {};
  const note = raw.note || raw;
  const media = (note.video && note.video.media) || {};
  const pick = (arr) => (arr || []).map((x) => ({
    url: x.masterUrl || x.backupUrls && x.backupUrls[0], width: x.width, height: x.height,
    size: x.size, duration: x.duration,
  }));
  return {
    note_id: keys[0] || null,
    page_url: location.href,
    login_wall: location.href.includes("/login"),
    type: note.type || null,
    title: note.title || "",
    desc: note.desc || "",
    time_ms: note.time || null,
    ip_location: note.ipLocation || "",
    author: note.user ? { nickname: note.user.nickname, user_id: note.user.userId, red_id: note.user.redId } : null,
    interact: note.interactInfo ? {
      liked: note.interactInfo.likedCount, collected: note.interactInfo.collectedCount,
      comment: note.interactInfo.commentCount, shared: note.interactInfo.shareCount,
    } : null,
    tags: (note.tagList || []).map((t) => t.name),
    images: (note.imageList || []).map((i) => i.urlDefault || i.urlPre || (i.infoList && i.infoList[0] && i.infoList[0].url)),
    h264: pick(media.stream && media.stream.h264),
    h265: pick(media.stream && media.stream.h265),
    mp4_urls: [...new Set(performance.getEntriesByType("resource").map((r) => r.name)
      .filter((n) => /\.mp4/.test(n)))],
  };
});
console.log("__JSON__" + JSON.stringify(out));
"""


def parse_target(arg: str):
    """URL 或纯 note_id → (note_id, 要打开的 url)。"""
    if arg.startswith("http"):
        u = urllib.parse.urlparse(arg)
        m = u.path.rstrip("/").split("/")[-1]
        return m, arg
    return arg, f"https://www.rednote.com/discovery/item/{arg}"


def run_node(url: str):
    js = (NODE_JS.replace("__TARGET__", json.dumps(url))
                .replace("__SPACE__", SPACE)
                .replace("__PROFILE__", PROFILE))
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=180)
    out = (r.stdout or "") + (r.stderr or "")
    for line in out.splitlines():
        if line.startswith("__JSON__"):
            return json.loads(line[len("__JSON__"):])
    raise SystemExit("页面数据没取到：\n" + out[-500:])


def download(url: str, dest: str):
    subprocess.run(["curl", "-sL", "--fail", "-m", "300", "-A", UA,
                    "-H", "Referer: https://www.rednote.com/", "-o", dest, url], check=True)
    return os.path.getsize(dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="笔记 URL 或 note_id")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    note_id, url = parse_target(a.target)
    meta = run_node(url)
    if meta.get("login_wall"):
        raise SystemExit("被踢到登录页：登录态失效，需在 ego 空间里重扫")
    out_dir = a.out or os.path.join("/tmp", f"xhs-{note_id}")
    os.makedirs(out_dir, exist_ok=True)

    saved = None
    have_video = meta.get("type") == "video" and (meta.get("h264") or meta.get("mp4_urls"))
    if have_video:
        if meta.get("h264"):
            best = max(meta["h264"], key=lambda x: x.get("size") or 0)
            url_video = best["url"]
        else:
            url_video = meta["mp4_urls"][0]
        saved = os.path.join(out_dir, "video.mp4")
        size = download(url_video, saved)
        meta["downloaded"] = {"path": saved, "bytes": size, "url": url_video}
    elif meta.get("type") == "normal":
        saved = []
        for i, u in enumerate(meta.get("images") or []):
            if not u:
                continue
            ext = ".webp" if ".webp" in u else ".jpg"
            path = os.path.join(out_dir, f"img-{i+1:02d}{ext}")
            download(u, path)
            saved.append(path)
        meta["downloaded"] = {"images": saved}

    with open(os.path.join(out_dir, "note.json"), "w") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print(json.dumps({
        "note_id": note_id, "type": meta.get("type"), "author": (meta.get("author") or {}).get("nickname"),
        "desc": (meta.get("desc") or "")[:60], "interact": meta.get("interact"),
        "video": meta.get("downloaded"), "note_json": os.path.join(out_dir, "note.json"),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
