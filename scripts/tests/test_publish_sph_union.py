#!/usr/bin/env python3
"""桩测：publish_sph_api 补 sph 的 Pi union / fail-closed / POST 后自检（e36b976 + b7b2db2，2026-12-20 回归修复）。

背景：`PI = ".../api/company"` 已含路径；旧代码 union 查询写成 `f"{PI}/api/company?day="` → 404 被
`ROW_LOOKUP_SKIP` 吞 → `_plats=['sph']` → POST 覆盖掉已有 dy/xhs（12-20 lf04 实发事故）。
本测试用本地 mock Pi + 桩掉真视频号 HTTP/ego/ffmpeg，跑**真脚本**（临时副本，仅替换 PI 常量）：

  A. GET ?day= 返回已有 [douyin,xhs] → POST body platforms = 3 个、status=published；无 PLATFORMS_LOST/PATCH
  B. GET 失败（500）→ 读不到原行 → fail-closed：POST body status=published_partial、note 含「union 未核」；queue 同步 published_partial+last_error（c7076da）；不覆盖
  C. POST 后 Pi 被写成 ['sph']（模拟旧覆盖）→ 自检打印 PLATFORMS_LOST 并自动 PATCH union 回 3 平台
  D. GET ?day= 未命中 → 全量 GET /api/company 兜底命中 → POST body platforms = 3 个、status=published
  E. 新 slug（GET 200 但无原行）→ 新发布：POST status=published、platforms=['sph']；queue=published、
     无 QUEUE_PARTIAL / 无 PLATFORMS_LOST / 无 PATCH（425e8b0：fail-closed 只留给 GET 失败）

用法：python3 scripts/tests/test_publish_sph_union.py
"""
import http.server
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "scripts", "publish_sph_api.py")
SLUG = "20261220-insight-blanket"  # 任意 slug；slug 第二段决定 type（insight）
DAY = "2026-12-20"
TITLE = "桩测标题"
DESC = "桩测描述用于 post_list 匹配"


class MockPi:
    """极简 Pi：GET/POST/PATCH /api/company。"""

    def __init__(self, scenario):
        self.scenario = scenario
        self.posts = []
        self.patches = []
        self.row = {"slug": SLUG, "day": DAY, "title": TITLE,
                    "platforms": ["douyin", "xhs"], "status": "published_partial", "note": ""}
        self.lock = threading.Lock()

    def get_items(self):
        if self.scenario == "B":
            return None  # 500
        if self.scenario == "D":
            # 带 day 的查询不命中，全量才命中
            return "fallback"
        return [dict(self.row)]

    def handle(self, method, path, query, body):
        with self.lock:
            if method == "GET" and path == "/api/company":
                if self.scenario == "B":
                    return 500, {"error": "mock 500"}
                if self.scenario == "E" and not self.posts:
                    return 200, {"items": []}   # 新 slug：GET 200 但无原行
                if self.scenario == "D" and "day" in query:
                    return 200, {"items": []}
                return 200, {"items": [dict(self.row)]}
            if method == "POST" and path == "/api/company":
                self.posts.append(body)
                # 真实 Pi 的 POST 语义：按 (slug, day) upsert，platforms 用 body 的
                self.row = {"slug": body.get("slug"), "day": body.get("day"), "title": body.get("title"),
                            "platforms": list(body.get("platforms") or []),
                            "status": body.get("status"), "note": body.get("note", "")}
                if self.scenario == "C":
                    # 模拟「旧覆盖 bug」：POST 把 platforms 写成 ['sph']（自检必须发现并 PATCH 回来）
                    self.row["platforms"] = ["sph"]
                return 200, {"ok": True, "id": 999}
            if method == "PATCH" and path.startswith("/api/company/"):
                self.patches.append({"path": path, "body": body})
                if isinstance(body.get("platforms"), list):
                    self.row["platforms"] = list(body["platforms"])
                return 200, {"ok": True}
            return 404, {"error": "not found"}


def start_mock(scenario):
    pi = MockPi(scenario)

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _do(self, method):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                body = {}
            code, resp = pi.handle(method, u.path, q, body)
            data = json.dumps(resp, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._do("GET")

        def do_POST(self):
            self._do("POST")

        def do_PATCH(self):
            self._do("PATCH")

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, pi, srv.server_address[1]


RUNNER = r'''
import importlib.util, json, os, sys
mod_path, mp4, queue_path, slug, title, desc = sys.argv[1:7]
spec = importlib.util.spec_from_file_location("publish_sph_api_stub", mod_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

# 桩掉真实外部依赖（ego / 视频号 HTTP / ffmpeg / 台账子进程），只保留回写队列+中台逻辑
mod.probe = lambda p: (720, 1280, 15.0, 1000000)
mod.get_session = lambda space, profile=None: ("Cookie: fake=1", "finder_stub")
mod.get_upload_auth = lambda cookies, finder: ("authkey_stub", "1420403308", 20302, 20304)
mod.upload = lambda *a, **k: ("https://finder.video.qq.com/stub.mp4", "md5stub", 1)
mod.time.sleep = lambda *a, **k: None

def fake_run(cmd, **kw):
    try:
        if isinstance(cmd, (list, tuple)) and cmd and str(cmd[0]).endswith("ffmpeg"):
            open(cmd[-1], "wb").close()   # 生成 cover 占位（脚本随后 os.remove）
    except Exception:
        pass
    class R: returncode = 0; stdout = ""; stderr = ""
    return R()
mod.subprocess.run = fake_run

def fake_http(method, url, data=None, headers=None, timeout=180):
    if "post_clip_video_result" in url:
        j = {"errCode": 0, "data": {"url": "https://finder.video.qq.com/stub.mp4", "md5": "m",
                                    "width": 720, "height": 1280, "duration": 15.0, "fileSize": 1000}}
    elif "post_clip_video" in url:
        j = {"errCode": 0, "data": {"clipKey": "CLIP_STUB", "draftId": "D_STUB"}}
    elif "post_create" in url:
        j = {"errCode": 0, "data": {}}
    elif "post_list" in url:
        j = {"errCode": 0, "data": {"list": [{"objectId": "OBJ_STUB", "createTime": 1,
                                               "desc": {"description": title + " " + desc}}]}}
    else:
        j = {"errCode": 0, "data": {}}
    return 200, {}, json.dumps(j, ensure_ascii=False).encode("utf-8")
mod.http = fake_http

sys.argv = ["publish_sph_api.py", "--file", mp4, "--title", title, "--desc", desc,
            "--slug", slug, "--day", DAY, "--queue", queue_path, "--space", "sph-stub"]
try:
    mod.main()
except SystemExit as e:
    print("RUNNER_EXIT", e.code)
'''
RUNNER = RUNNER.replace("DAY", repr(DAY))


def run_case(scenario):
    srv, pi, port = start_mock(scenario)
    try:
        tmp = tempfile.mkdtemp(prefix="sphstub-")
        os.makedirs(os.path.join(tmp, "scripts"))
        os.makedirs(os.path.join(tmp, "content", "queue"))
        os.makedirs(os.path.join(tmp, "state"))
        src = open(SRC, encoding="utf-8").read()
        new_pi = f'PI = "http://127.0.0.1:{port}/api/company"'
        src2, n = re.subn(r'^PI = ".*"$', new_pi, src, count=1, flags=re.M)
        assert n == 1, "PI 常量未替换"
        modp = os.path.join(tmp, "scripts", "publish_sph_api.py")
        open(modp, "w", encoding="utf-8").write(src2)
        queue = {"day": DAY, "profile": "Profile 2", "short": "桩测短标题", "items": [
            {"slot": 5, "slug": SLUG, "status": "published_partial", "published_at": "2026-12-20T18:00:00+00:00",
             "title": TITLE, "desc": DESC, "file": "x.mp4", "short": "桩测短标题"}]}
        qp = os.path.join(tmp, "content", "queue", f"{DAY}.json")
        json.dump(queue, open(qp, "w", encoding="utf-8"), ensure_ascii=False)
        # 任意小文件当 mp4（probe/upload 已桩掉，只需存在）
        mp4 = os.path.join(tmp, "stub.mp4")
        open(mp4, "wb").write(b"stub")
        runner = os.path.join(tmp, "runner.py")
        open(runner, "w", encoding="utf-8").write(RUNNER)
        r = subprocess.run([sys.executable, runner, modp, mp4, qp, SLUG, TITLE, DESC],
                           capture_output=True, text=True, timeout=120)
        out = (r.stdout or "") + (r.stderr or "")
        q_after = json.load(open(qp, encoding="utf-8"))
        return {"out": out, "rc": r.returncode, "pi": pi, "queue": q_after, "tmp": tmp}
    finally:
        srv.shutdown()


def main():
    results = []

    def check(name, cond, detail=""):
        results.append((name, bool(cond), detail))
        print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:200]) if detail and not cond else ""))

    # A：union 正常 → POST 3 平台、status=published
    a = run_case("A")
    posts = a["pi"].posts
    check("A1 POST 一次", len(posts) == 1, posts)
    if posts:
        p = posts[0]
        check("A2 POST platforms=[sph,douyin,xhs]（union）",
              sorted(p.get("platforms") or []) == ["douyin", "sph", "xhs"], p.get("platforms"))
        check("A3 POST status=published（读得到原行）", p.get("status") == "published", p.get("status"))
        check("A4 无 PLATFORMS_LOST/无 PATCH", "PLATFORMS_LOST" not in a["out"] and not a["pi"].patches,
              (a["out"][-200:], a["pi"].patches))
    check("A5 queue 回写 published", (a["queue"]["items"][0].get("status") == "published"), a["queue"]["items"][0].get("status"))

    # B：GET 失败 → fail-closed published_partial（不宣称齐）
    b = run_case("B")
    pb = b["pi"].posts
    check("B1 POST 一次", len(pb) == 1, pb)
    if pb:
        p = pb[0]
        check("B2 读不到原行 → status=published_partial", p.get("status") == "published_partial", p.get("status"))
        check("B3 note 含『union 未核』", "union 未核" in (p.get("note") or ""), p.get("note"))
        check("B4 未宣称三平台（platforms 仅 ['sph']）", p.get("platforms") == ["sph"], p.get("platforms"))
    # c7076da：fail-closed 时 queue 同步写 published_partial + last_error（不再无条件 published）
    bq = b["queue"]["items"][0]
    check("B5 queue 同步 published_partial", bq.get("status") == "published_partial", bq.get("status"))
    check("B6 queue last_error 含『union 未核』", "union 未核" in (bq.get("last_error") or ""), bq.get("last_error"))
    check("B7 输出 QUEUE_PARTIAL", "QUEUE_PARTIAL" in b["out"], b["out"][-200:])

    # C：POST 后 Pi 缺平台 → 自检 PLATFORMS_LOST + PATCH union
    c = run_case("C")
    check("C1 输出 PLATFORMS_LOST", "PLATFORMS_LOST" in c["out"], c["out"][-300:])
    check("C2 自动 PATCH union", any(sorted((pt.get("body") or {}).get("platforms") or []) == ["douyin", "sph", "xhs"]
                                   for pt in c["pi"].patches), c["pi"].patches)
    check("C3 PATCH 后 Pi 回 3 平台", sorted(c["pi"].row.get("platforms") or []) == ["douyin", "sph", "xhs"],
          c["pi"].row.get("platforms"))

    # D：day 查询未命中 → 全量兜底命中 → union 生效
    d = run_case("D")
    pd = d["pi"].posts
    check("D1 POST 一次", len(pd) == 1, pd)
    if pd:
        p = pd[0]
        check("D2 全量兜底 union → 3 平台", sorted(p.get("platforms") or []) == ["douyin", "sph", "xhs"], p.get("platforms"))
        check("D3 status=published", p.get("status") == "published", p.get("status"))

    # E：新 slug（GET 200 无原行）→ 新发布 published；无 QUEUE_PARTIAL/无 PATCH（425e8b0）
    e = run_case("E")
    pe = e["pi"].posts
    check("E1 POST 一次", len(pe) == 1, pe)
    if pe:
        p = pe[0]
        check("E2 新发布 platforms=['sph']", p.get("platforms") == ["sph"], p.get("platforms"))
        check("E3 新发布 status=published（不误判 partial）", p.get("status") == "published", p.get("status"))
    eq = e["queue"]["items"][0]
    check("E4 queue=published 无 last_error", eq.get("status") == "published" and not eq.get("last_error"),
          (eq.get("status"), eq.get("last_error")))
    check("E5 无 QUEUE_PARTIAL/PLATFORMS_LOST/无 PATCH",
          "QUEUE_PARTIAL" not in e["out"] and "PLATFORMS_LOST" not in e["out"] and not e["pi"].patches,
          (e["out"][-200:], e["pi"].patches))

    npass = sum(1 for _, ok, _ in results if ok)
    print(f"\n=== {npass}/{len(results)} PASS ===")
    return 0 if npass == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
