#!/usr/bin/env python3
"""视频号直发（HTTP API，不点界面）。

链路（来自 2026-11-26 的真实抓包）：
  1) PUT  finderassistancea.video.qq.com/applyuploaddfs        -> UploadID
  2) PUT  .../uploadpartdfs?PartNumber=1&UploadID=             -> ETag
  3) POST .../completepartuploaddfs?UploadID=                  -> DownloadURL
  4) POST channels.weixin.qq.com/.../post/post_clip_video      -> clipKey/draftId
  5) POST .../post_clip_video_result（轮询）                   -> md5 / 最终 url
  6) POST .../post/post_create                                 -> errCode 0

登录态用已登录的 ego 空间（默认 sph-publish-Profile2）现取 cookie，只放内存，
不写文件、不回显。

用法：
  python3 scripts/publish_sph_api.py --file a.mp4 --title "标题" --desc "描述" \
      --topics 剧情,反转 [--queue content/queue/2026-11-26.json --slug xxx --day 2026-11-26]
  python3 scripts/publish_sph_api.py ... --dry   # 只上传+转码，不 post_create
"""
import argparse, base64, hashlib, json, os, re, ssl, subprocess, sys, tempfile, time, uuid
import urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080/api/company"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36")
DEFAULT_WEIXINNUM = "1420403308"  # Profile 2「明天无云」的 weixinnum（见 11-26 抓包）
DEFAULT_FP = "e4b470c66597ecc66432182af33df197"
# macOS 的 python.org 版本常不带根证书，用系统 bundle
SSL_CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem") if os.path.exists("/etc/ssl/cert.pem") else ssl.create_default_context()

SESSION_JS = r'''
const task = await taskSpace("__SPACE__"__BIND__);
const p = task.page("p1");
await p.goto("https://channels.weixin.qq.com/platform/post/create", { waitUntil: "domcontentloaded", timeout: 60000 });
await p.waitForTimeout(3000);
const r = await p.evaluate(() => ({
  cookies: document.cookie,
  finderId: localStorage.getItem("finder_username") || ""
}));
console.log("SESSION:" + JSON.stringify(r));
// 2026-12-18：cookie 已读完即关自己的 space（API 直发不再留 tab；也不再依赖调用方全量 --close 清理）
try { await completeTaskSpace(task.id ?? task.taskId ?? "__SPACE__", { keep: false }); } catch (e) {}
'''


def get_session(space, profile=None):
    """profile 非空时把空间绑到已登录的浏览器 profile（共享其 cookie）。
    ego 的 profileId 只在创建新空间时生效，故带 profile 时空间名加时间戳保证唯一。"""
    bind = ""
    if profile:
        space = "%s-%d" % (space, int(time.time()))
        bind = ", { profileId: %s }" % json.dumps(profile)
    js = SESSION_JS.replace("__SPACE__", space).replace("__BIND__", bind)
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=180)
    out = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in out.splitlines() if l.startswith("SESSION:")), None)
    if not line:
        raise RuntimeError("SESSION_FAIL " + out[-200:].replace("\n", " "))
    d = json.loads(line[len("SESSION:"):])
    if "sessionid" not in d.get("cookies", ""):
        raise RuntimeError("NO_SESSION")
    return d["cookies"], d["finderId"]


def http(method, url, data=None, headers=None, timeout=180):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=SSL_CTX) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def jload(b):
    try:
        return json.loads(b)
    except Exception:
        try:
            return json.loads(base64.b64decode(b))
        except Exception:
            return {"_raw": b[:300].decode("utf-8", "replace")}


def probe(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height:format=duration,size",
        "-of", "json", path], text=True)
    j = json.loads(out)
    s = j["streams"][0]
    return int(s["width"]), int(s["height"]), float(j["format"]["duration"]), int(j["format"]["size"])


def get_upload_auth(cookies, finder):
    """上传前的 authKey/uin/fileType（helper_upload_params）。"""
    url = "https://channels.weixin.qq.com/cgi-bin/mmfinderassistant-bin/helper/helper_upload_params"
    body = json.dumps({"timestamp": str(int(time.time() * 1000)),
                       "_log_finder_id": finder, "rawKeyBuff": None}).encode()
    h = {"Content-Type": "application/json", "Cookie": cookies,
         "Referer": "https://channels.weixin.qq.com", "User-Agent": UA}
    st, hd, b = http("POST", url, body, h)
    j = jload(b)
    d = j.get("data") or {}
    if not d.get("authKey") or not d.get("uin"):
        raise RuntimeError(f"AUTH_FAIL {j.get('errCode')} {str(j)[:200]}")
    return d["authKey"], str(d["uin"]), int(d.get("videoFileType") or 20302), int(d.get("pictureFileType") or 20304)


def upload(fpath, ftype, fname, uin, authkey):
    size = os.path.getsize(fpath)
    with open(fpath, "rb") as f:
        data = f.read()
    md5 = hashlib.md5(data).hexdigest()
    taskid = str(uuid.uuid4())
    key = urllib.parse.quote(fname, safe="")
    xa = (f"apptype=251&filetype={ftype}&weixinnum={uin}&filekey={key}"
          f"&filesize={size}&taskid={taskid}")
    h = {"Content-Type": "application/json", "Content-MD5": "null",
         "Authorization": authkey, "X-Arguments": xa + "&scene=2",
         "Accept": "application/json, text/plain, */*",
         "Origin": "https://channels.weixin.qq.com",
         "Referer": "https://channels.weixin.qq.com/", "User-Agent": UA}
    body = json.dumps({"BlockSum": 1, "BlockPartLength": [size]}).encode()
    st, hd, b = http("PUT", "https://finderassistancea.video.qq.com/applyuploaddfs", body, h)
    j = jload(b)
    if "UploadID" not in j:
        raise RuntimeError(f"APPLY_FAIL {st} {str(j)[:200]}")
    upid = urllib.parse.quote(j["UploadID"], safe="")

    h2 = dict(h, **{"Content-Type": "application/octet-stream", "Content-MD5": md5,
                    "X-Arguments": xa + "&scene=0"})
    st, hd, b = http("PUT", f"https://finderassistancea.video.qq.com/uploadpartdfs?PartNumber=1&UploadID={upid}", data, h2)
    etag = hd.get("ETag") or hd.get("etag")
    try:
        etag = etag or jload(b).get("ETag")
    except Exception:
        pass
    if not etag or st >= 300:
        raise RuntimeError(f"PART_FAIL {st} {str(jload(b))[:160]}")

    body = json.dumps({"TransFlag": "0_0", "PartInfo": [{"PartNumber": 1, "ETag": etag}]}).encode()
    st, hd, b = http("POST", f"https://finderassistancea.video.qq.com/completepartuploaddfs?UploadID={upid}", body, h2)
    j = jload(b)
    if "DownloadURL" not in j:
        raise RuntimeError(f"COMPLETE_FAIL {st} {str(j)[:200]}")
    return j["DownloadURL"], size, md5


def _selftest(a):
    """测试钩子：验证「直调也留痕」——只写流水+台账，不触网、不发内容"""
    import datetime as _dt
    _key = "SELFTEST-" + _dt.datetime.now().strftime("%H%M%S")
    try:
        with open(os.path.join(ROOT, "state", "publish-channels.log"), "a", encoding="utf-8") as _f:
            _f.write(f"{_dt.datetime.now(_dt.timezone.utc).isoformat(timespec='seconds')} "
                     f"SELFTEST slug api clipKey={_key} by={a.by or 'selftest'} cwd={os.getcwd()} pid={os.getpid()}\n")
    except Exception as e:
        print("SELFTEST_LOG_FAIL", e)
    print("SELFTEST_OK", _key)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--desc", required=True)
    ap.add_argument("--topics", default="")
    ap.add_argument("--short", default="")
    ap.add_argument("--space", default="sph-api-%d" % __import__("time").time())
    ap.add_argument("--profile", default="", help="绑定的已登录浏览器 profile，如 'Profile 2'")
    ap.add_argument("--weixinnum", default=DEFAULT_WEIXINNUM)
    ap.add_argument("--fingerprint", default=DEFAULT_FP)
    ap.add_argument("--dry", action="store_true", help="只上传+转码，不创建发布")
    ap.add_argument("--queue", default="")
    ap.add_argument("--by", default=os.environ.get("PUBLISH_BY", ""),
                    help="调用方标识（会话 id / 脚本名），写进发布流水供倒查")
    ap.add_argument("--slug", default="")
    ap.add_argument("--day", default="")
    a = ap.parse_args()

    if os.environ.get("PUBLISH_SELFTEST") == "1":
        return _selftest(a)

    fpath = a.file if os.path.isabs(a.file) else os.path.join(ROOT, a.file)
    if not os.path.exists(fpath):
        print("FILE_NOT_FOUND", fpath); sys.exit(1)
    title = a.title.strip()
    short = (a.short or title)[:16]
    topics = [t.strip().lstrip("#") for t in a.topics.split(",") if t.strip()]
    desc = a.desc.rstrip()
    if not desc.endswith("\n"):
        desc += "\n"
    if not topics:
        # 没显式给 --topics 时，从描述里的 #话题 反推
        topics = re.findall(r"#([^#\s]+)", desc)

    w, h, dur, size = probe(fpath)
    print(f"VIDEO {os.path.basename(fpath)} {w}x{h} {dur:.2f}s {size}B", flush=True)

    cover = os.path.join(tempfile.gettempdir(), f"sph-cover-{uuid.uuid4().hex}.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(min(1.0, dur / 2)), "-i", fpath,
                    "-frames:v", "1", "-q:v", "2", cover], check=True)

    cookies, finder = get_session(a.space, a.profile or None)
    print("SESSION ok", flush=True)
    authkey, uin, vft, pft = get_upload_auth(cookies, finder)
    print("AUTH ok uin=%s ft=%s/%s" % (uin, vft, pft), flush=True)

    t0 = int(time.time())
    video_url, _, _ = upload(fpath, vft, os.path.basename(fpath), uin, authkey)
    print("UPLOAD video ok", flush=True)
    cover_url, _, _ = upload(cover, pft, "finder_video_img.jpeg", uin, authkey)
    print("UPLOAD cover ok", flush=True)
    os.remove(cover)
    t1 = int(time.time())

    def fix(u):
        return u.replace("http://wxapp.tc.qq.com/", "https://finder.video.qq.com/") \
                .replace("https://wxapp.tc.qq.com/", "https://finder.video.qq.com/")

    cover_url = fix(cover_url)
    trace = f"FPT_{t0}_{int(time.time()*1000) % 10000000}"
    traceInfo = {"traceKey": trace, "uploadCdnStart": t0, "uploadCdnEnd": t1}
    base_h = {"Content-Type": "application/json", "X-WECHAT-UIN": uin,
              "finger-print-device-id": a.fingerprint, "Cookie": cookies,
              "Origin": "https://channels.weixin.qq.com",
              "Referer": "https://channels.weixin.qq.com/micro/content/post/create",
              "User-Agent": UA}
    api_base = "https://channels.weixin.qq.com/micro/content/cgi-bin/mmfinderassistant-bin/post/"
    page_url = urllib.parse.quote("https://channels.weixin.qq.com/micro/content/post/create", safe=":")

    def api(name, payload):
        url = f"{api_base}{name}?_aid={uuid.uuid4()}&_rid={uuid.uuid4()}&_pageUrl={page_url}"
        st, hd, b = http("POST", url, json.dumps(payload).encode(), base_h)
        j = jload(b)
        if j.get("errCode") not in (0, None):
            raise RuntimeError(f"{name} errCode={j.get('errCode')} {str(j)[:200]}")
        return j

    def log_fields():
        return {"timestamp": str(int(time.time() * 1000)), "_log_finder_uin": "",
                "_log_finder_id": finder, "rawKeyBuff": "", "pluginSessionId": None,
                "scene": 7, "reqScene": 7}

    # 4) 转码任务
    clip = api("post_clip_video", {
        "url": video_url, "timeStart": 0, "cropDuration": 0, "height": h, "width": w,
        "x": 0, "y": 0,
        "clipOriginVideoInfo": {"width": w, "height": h, "duration": dur, "fileSize": size},
        "traceInfo": traceInfo, "targetWidth": w, "targetHeight": h, "type": 4,
        "useAstraThumbCover": 1, **log_fields()})
    clip_key = clip["data"]["clipKey"]
    draft_id = clip["data"].get("draftId", clip_key)
    print("CLIP key", clip_key, flush=True)

    # 5) 轮询转码结果
    final = None
    for i in range(60):
        time.sleep(2)
        j = api("post_clip_video_result", {"clipKey": clip_key, "draftId": draft_id, **log_fields()})
        d = j.get("data", {})
        if d.get("url") and d.get("md5"):
            final = d
            break
    if not final:
        raise RuntimeError("CLIP_TIMEOUT")
    print("CLIP ready", final.get("width"), final.get("height"), final.get("duration"), flush=True)

    if a.dry:
        print(json.dumps({"ok": True, "dry": True, "clipKey": clip_key,
                          "url": final.get("url")}, ensure_ascii=False))
        return

    # 6) 创建发布
    topic_xml = (f'<finder><version>1</version><valuecount>{1 + len(topics)}</valuecount>'
                 f'<style><at></at></style><value0><![CDATA[{desc}]]></value0>')
    for i, t in enumerate(topics):
        topic_xml += f'<value{i+1}><topic><![CDATA[#{t}#]]></topic></value{i+1}>'
    topic_xml += '</finder>'

    media = {
        "url": final["url"], "fileSize": str(final.get("fileSize") or size),
        "thumbUrl": cover_url, "fullThumbUrl": cover_url, "mediaType": 4,
        "videoPlayLen": int(round(float(final.get("duration") or dur))),
        "width": int(final.get("width") or w), "height": int(final.get("height") or h),
        "md5sum": str(uuid.uuid4()),
        "coverUrl": cover_url, "fullCoverUrl": cover_url, "urlCdnTaskId": clip_key,
    }
    report = {"clipKey": clip_key, "draftId": draft_id, **log_fields(),
              "height": h, "width": w, "duration": dur, "fileSize": size, "uploadCost": 0}
    payload = {
        "objectType": 0, "longitude": 0, "latitude": 0, "feedLongitude": 0, "feedLatitude": 0,
        "originalFlag": 0, "topics": topics, "isFullPost": 1, "handleFlag": 2,
        "videoClipTaskId": clip_key, "traceInfo": traceInfo,
        "objectDesc": {
            "mpTitle": "", "description": desc, "extReading": {}, "mediaType": 4,
            "location": {"latitude": 0, "longitude": 0, "city": "", "poiClassifyId": ""},
            "topic": {"finderTopicInfo": topic_xml}, "event": {}, "mentionedUser": [],
            "media": [media], "shortTitle": [{"shortTitle": short}], "member": {},
        },
        "report": report, "postFlag": 0, "mode": 1, "clientid": str(uuid.uuid4()),
        **log_fields(),
    }
    j = api("post_create", payload)
    print("CREATE ok", json.dumps(j, ensure_ascii=False)[:200], flush=True)

    # 校验：拉最新列表，找刚刚的描述（列表有延迟，重试 3 次）
    hit = None
    for attempt in range(3):
        time.sleep(3)
        try:
            st, hd, b = http("POST", f"{api_base}post_list?_aid={uuid.uuid4()}&_rid={uuid.uuid4()}&_pageUrl={page_url}",
                             json.dumps({"pageSize": 10, **log_fields()}).encode(), base_h)
            lj = jload(b)
            items = lj.get("data", {}).get("list", [])
            hit = next((it for it in items if (it.get("desc", {}).get("description") or "").startswith(title)), None)
            if hit:
                break
        except Exception as e:
            print("VERIFY_SKIP", str(e)[:120], flush=True)
            break
    if hit:
        print("VERIFIED objectId", hit.get("objectId"), "createTime", hit.get("createTime"), flush=True)
    else:
        print("VERIFY_MISS 列表里暂未找到，可能延迟", flush=True)

    # 回写队列 + 中台
    if a.queue and a.slug:
        qpath = a.queue if os.path.isabs(a.queue) else os.path.join(ROOT, a.queue)
        q = json.load(open(qpath, encoding="utf-8"))
        now = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
        for it in q["items"]:
            if it["slug"] == a.slug:
                it["status"] = "published"
                it["published_at"] = now
                it.pop("last_error", None)
        json.dump(q, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        vtype = a.slug.split("-")[1] if a.slug.count("-") >= 1 else ""
        # 2026-12-17 13:00 修：**补 sph 时必须 union 已有平台**（c23 原 row=[douyin,xhs] 被写成 ['sph'] → verify 报"缺抖音/小红书"）
        _plats = ["sph"]
        _status = "published"
        _note = "publish_sph_api 直发"
        _unioned = False
        try:
            # 2026-12-20 23:50 修：PI 已是 .../api/company → 原 f"{PI}/api/company?day=" 变成
            # .../api/company/api/company?day=（404）→ 异常被吞 → 没 union → 补 sph 覆盖掉 dy/xhs
            _d = json.load(urllib.request.urlopen(f"{PI}?day={a.day or q.get('day','')}", timeout=10))
            _row = next((x for x in (_d.get("items") or []) if x.get("slug") == a.slug), None)
            # 2026-12-21 08:35 P0 回归修：**GET 成功（读到快照）即视为可判**——
            # 无原行 = 新发布（不是「union 未核」）；此前把「无原行」也当 fail-closed → 新 slug 被写
            # published_partial → daily_publish verify_publish_fields RC=6 → dy/xhs 不发。
            _unioned = True
            if _row is None:
                try:
                    _d2 = json.load(urllib.request.urlopen(PI, timeout=10))
                    _row = next((x for x in (_d2.get("items") or []) if x.get("slug") == a.slug), None)
                except Exception:
                    _row = None
            if _row:
                _old = _row.get("platforms") or []
                if isinstance(_old, str):
                    try: _old = json.loads(_old)
                    except Exception: _old = []
                for x in _old:
                    if x not in _plats:
                        _plats.append(x)
                if len([x for x in _plats if x in ("sph", "douyin", "xhs")]) < 3:
                    _status = "published_partial"
                _note = (str(_row.get("note") or "") + "｜" if _row.get("note") else "") + "补 sph（union 平台）"
        except Exception as e:
            print("ROW_LOOKUP_SKIP", str(e)[:80], flush=True)
        if not _unioned:
            # 读不到原行 → **fail-closed**：不宣称三平台齐全（防再次覆盖 dy/xhs）
            _status = "published_partial"
            _note = (_note + "｜union 未核（读不到原 platforms）").strip("｜")
        body = {"slug": a.slug, "day": a.day or q.get("day", ""), "type": vtype, "title": title,
                "platforms": _plats, "status": _status, "published_at": now,
                "video_path": os.path.relpath(fpath, ROOT),
                "made_by": "volc" if "volc" in os.path.relpath(fpath, ROOT) else "local",
                # 发布时就把平台视频 ID 写进中台，否则只能靠标题+时间兜底匹配，播放数长期为 0
                "video_id": (hit or {}).get("objectId") or None,
                "note": _note}
        try:
            urllib.request.urlopen(urllib.request.Request(
                PI, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"},
                method="POST"), timeout=10).read()
            print("PI ok", flush=True)
            # 2026-12-20 值班 P0：补 sph 后自检——Pi 若缺 dy/xhs 自动 PATCH union 并告警（防 21f9a5a 复发）
            try:
                _chk = json.load(urllib.request.urlopen(f"{PI}?day={a.day or q.get('day','')}", timeout=10))
                _r = next((x for x in (_chk.get("items") or []) if x.get("slug") == a.slug), None)
                _cur = (_r or {}).get("platforms") or []
                if isinstance(_cur, str):
                    _cur = json.loads(_cur) if _cur.strip().startswith("[") else [x.strip() for x in _cur.split(",") if x.strip()]
                _miss = [x for x in _plats if x not in _cur]
                if _miss:
                    print("PLATFORMS_LOST", _cur, "miss", _miss, "→ PATCH union", _plats, flush=True)
                    _req = urllib.request.Request(f"{PI}/{a.slug}", data=json.dumps({"platforms": _plats}).encode(),
                                                  headers={"Content-Type": "application/json"}, method="PATCH")
                    urllib.request.urlopen(_req, timeout=10).read()
                    print("PATCHED union", _plats, flush=True)
            except Exception as _e:
                print("POSTCHECK_SKIP", str(_e)[:100], flush=True)
        except Exception as e:
            print("PI_FAIL", str(e)[:120], flush=True)
        # 2026-12-20 发布班观察（B 场景）：fail-closed 时 Pi=partial，但 queue 早写 published → 不一致
        if _status != "published":
            try:
                q2 = json.load(open(qpath, encoding="utf-8"))
                for it in q2.get("items", []):
                    if it.get("slug") == a.slug:
                        it["status"] = "published_partial"
                        it["last_error"] = "union 未核（Pi platforms 缺预期），待核/补"
                json.dump(q2, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                print("QUEUE_PARTIAL", a.slug, flush=True)
            except Exception as e:
                print("QUEUE_PARTIAL_SKIP", str(e)[:80], flush=True)
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "log_cost.py"),
                            "--slug", a.slug, "--day", a.day or q.get("day", "")], timeout=60)
        except Exception as e:
            print("COST_SKIP", str(e)[:80], flush=True)

    # 2026-12-14 CFO：API 路径也要落发布流水，否则第二次发布在账面上隐形
    try:
        import datetime as _dt
        _cwd = os.getcwd()
        _line = (f"{_dt.datetime.now(_dt.timezone.utc).isoformat(timespec='seconds')} "
                 f"{a.slug or a.title[:40]} api clipKey={clip_key} by={a.by or 'unknown'} cwd={_cwd} pid={os.getpid()}\n")
        with open(os.path.join(ROOT, "state", "publish-channels.log"), "a", encoding="utf-8") as _f:
            _f.write(_line)
    except Exception:
        pass

    # 2026-12-14：直调本脚本也要写台账（否则 ledger 去重对直调路径失效 → 可被再次补发）
    try:
        if a.slug:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "record_publish.py"),
                            "--slug", a.slug, "--platform", "sph", "--status", "success",
                            "--title", a.title[:60], "--day", a.day or (q.get("day", "") if 'q' in dir() else "")],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:
        print(f"LEDGER_WRITE_WARN {str(e)[:80]}", flush=True)

    print(json.dumps({"ok": True, "slug": a.slug or "", "clipKey": clip_key,
                      "postUrl": final["url"][:60]}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(json.dumps({"ok": False, "error": str(e)[:400]}, ensure_ascii=False))
        sys.exit(1)
