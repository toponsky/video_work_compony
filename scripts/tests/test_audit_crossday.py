#!/usr/bin/env python3
"""桩测：audit_backend_count 跨日补发识别（1a0b131）+ 后台<中台 NOTE（c864bbe）。

背景：12-22 四条补发 sph 的 create_time 落在 12-23 09:11–09:16（中台 day=12-22）→ 旧版按日比对报
「后台 7 vs 中台 3」urgent 误告警。修复：中台 day≠今日、但 published_at 落今日的行 + 后台 create_time
与其相差 ≤2h → CROSSDAY（不计 mismatch/不告警，标题被改也能按时间配）；后台<中台仍打印 NOTE 不判 OK。

桩法：临时 ROOT 拷真脚本（仅替换 PI 常量），桩掉 sph_stats_api.py（写假后台列表）与 alert.py（只记录），
mock Pi 提供 /api/company 与 /api/company?day=。用例：
  A. 跨日补发 4 条（标题被改/长标题）→ CROSSDAY×4、OK、无告警、rc=0
  B. 真 BACKEND_ONLY 1 条（无对应中台/跨日）→ 仍 urg 告警、rc=2
  C. 跨日但时间差 >2h（5h）→ 不算 CROSSDAY → 仍告警（2h 阈值）
  D. 后台 0 < 中台 4（按中台 day 无当日发布）→ NOTE 不判 OK、无告警、rc=0

用法：python3 scripts/tests/test_audit_crossday.py
"""
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DAY = "2026-12-23"
PREV = "2026-12-22"


def make_own(n=3):
    """当日 3 条已发（title/short 与中台对应；video_id 对齐）。"""
    out = []
    specs = [("ownA", "2026-12-23T10:00:00+00:00", "今日A", "ownA-vid"),
             ("ownB", "2026-12-23T12:30:00+00:00", "今日B", "ownB-vid"),
             ("ownC", "2026-12-23T18:00:00+00:00", "今日C", "ownC-vid")]
    for i, (slug, ts, title, vid) in enumerate(specs[:n]):
        out.append({"slug": slug, "day": DAY, "title": title, "platforms": ["sph", "douyin", "xhs"],
                    "status": "published", "published_at": ts, "video_id": vid})
    return out


def make_backend_own(n=3):
    out = []
    specs = [("ownA-vid", "2026-12-23T10:00:00+00:00", "今日A"),
             ("ownB-vid", "2026-12-23T12:30:00+00:00", "今日B"),
             ("ownC-vid", "2026-12-23T18:00:00+00:00", "今日C")]
    for i, (vid, ts, title) in enumerate(specs[:n]):
        out.append({"object_id": f"obj-{i}", "export_id": f"export/{vid}", "create_time": ts,
                    "short_title": title, "desc": title + " 描述", "duration": 15})
    return out


def crossday_set():
    """12-22 补发的 4 条：中台 day=12-22、published_at 落 12-23 09:11–09:16；后台短标题与中台长标题不同。"""
    back, central = [], []
    specs = [("20261222-comedy-voice", "我爸的 60 秒语音", "我爸的 60 秒语音（长标题·更完整）", "2026-12-23T09:11:59+00:00", "2026-12-23T09:11:45+00:00"),
             ("20261222-remake-01", "我妈送出去的碗", "我妈送出去的碗（翻拍长标题）", "2026-12-23T09:13:25+00:00", "2026-12-23T09:13:11+00:00"),
             ("20261222-insight-aging", "适老化别乱改", "适老化别乱改：五件便宜货二十块", "2026-12-23T09:14:39+00:00", "2026-12-23T09:14:25+00:00"),
             ("20261222-dance-rabbit-mei-v16", "我一蹦就够妖娆吧", "我一蹦就够妖娆吧（v16 长标题）", "2026-12-23T09:15:56+00:00", "2026-12-23T09:15:41+00:00")]
    for i, (slug, btitle, ctitle, pub, ctime) in enumerate(specs):
        back.append({"object_id": f"x-{i}", "export_id": f"export/cross-{i}", "create_time": ctime,
                     "short_title": btitle, "desc": btitle + " 描述", "duration": 15})
        central.append({"slug": slug, "day": PREV, "title": ctitle, "platforms": ["sph", "douyin", "xhs"],
                        "status": "published", "published_at": pub, "video_id": f"cross-{i}"})
    return back, central


class MockPi:
    def __init__(self, central):
        self.central = central

    def items(self, day):
        return [r for r in self.central if r.get("day") == day] if day else list(self.central)


def start_mock(central):
    pi = MockPi(central)

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            day = (q.get("day") or [""])[0]
            if u.path == "/api/company":
                data = json.dumps({"items": pi.items(day or None)}, ensure_ascii=False).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            else:
                self.send_response(404)
                self.end_headers()

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


STUB_SPH = r'''#!/usr/bin/env python3
import argparse, json, os
ap=argparse.ArgumentParser(); ap.add_argument("--days", default="2"); ap.add_argument("--out", required=True); ap.add_argument("--curves", action="store_true")
a=ap.parse_args()
cfg=os.environ["AUDIT_TEST_BACKEND"]
json.dump({"items": json.load(open(cfg, encoding="utf-8"))}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
'''

STUB_ALERT = r'''#!/usr/bin/env python3
import argparse, json, os
ap=argparse.ArgumentParser(); ap.add_argument("--level", default=""); ap.add_argument("--title", default=""); ap.add_argument("--subject", default=""); ap.add_argument("--body", default="")
a=ap.parse_args()
with open(os.environ["AUDIT_TEST_ALERTS"], "a", encoding="utf-8") as f:
    f.write(json.dumps({"level": a.level, "title": a.title or a.subject, "body": a.body}, ensure_ascii=False) + "\n")
'''


def run_case(name, day, backend, central):
    srv, port = start_mock(central)
    try:
        tmp = tempfile.mkdtemp(prefix="audstub-")
        os.makedirs(os.path.join(tmp, "scripts"))
        os.makedirs(os.path.join(tmp, "state", "audits"))
        src = open(os.path.join(ROOT, "scripts", "audit_backend_count.py"), encoding="utf-8").read()
        src2, n = re.subn(r'^PI = ".*"$', f'PI = "http://127.0.0.1:{port}"', src, count=1, flags=re.M)
        assert n == 1, "PI 常量未替换"
        open(os.path.join(tmp, "scripts", "audit_backend_count.py"), "w", encoding="utf-8").write(src2)
        open(os.path.join(tmp, "scripts", "sph_stats_api.py"), "w", encoding="utf-8").write(STUB_SPH)
        open(os.path.join(tmp, "scripts", "alert.py"), "w", encoding="utf-8").write(STUB_ALERT)
        bcfg = os.path.join(tmp, "backend.json")
        json.dump(backend, open(bcfg, "w", encoding="utf-8"), ensure_ascii=False)
        alerts = os.path.join(tmp, "alerts.jsonl")
        env = dict(os.environ, AUDIT_TEST_BACKEND=bcfg, AUDIT_TEST_ALERTS=alerts)
        r = subprocess.run([sys.executable, os.path.join(tmp, "scripts", "audit_backend_count.py"),
                            "--day", day], capture_output=True, text=True, env=env, timeout=180)
        out = (r.stdout or "") + (r.stderr or "")
        al = []
        if os.path.exists(alerts):
            al = [json.loads(l) for l in open(alerts, encoding="utf-8") if l.strip()]
        return {"rc": r.returncode, "out": out, "alerts": al}
    finally:
        srv.shutdown()


def main():
    results = []

    def check(name, cond, detail=""):
        results.append((name, bool(cond)))
        print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:240]) if detail and not cond else ""))

    # A. 跨日补发 4 条 → CROSSDAY×4、OK、无告警、rc=0
    xb, xc = crossday_set()
    a = run_case("A", DAY, make_backend_own(3) + xb, make_own(3) + xc)
    check("A1 rc=0", a["rc"] == 0, a["rc"])
    check("A2 CROSSDAY ×4", a["out"].count("CROSSDAY 后台") == 4, a["out"][-400:])
    check("A3 打印 OK", "OK 后台=中台 且无重复" in a["out"], a["out"][-200:])
    check("A4 无 BACKEND_ONLY / 无告警", "BACKEND_ONLY" not in a["out"] and not a["alerts"], a["alerts"])
    check("A5 跨日配对含中台 day=2026-12-22", "中台 day=2026-12-22" in a["out"], a["out"][-300:])

    # B. 真 BACKEND_ONLY 1 条 → 仍告警、rc=2
    extra = {"object_id": "obj-x", "export_id": "export/true-only", "create_time": "2026-12-23T11:00:00+00:00",
             "short_title": "真后台独有", "desc": "真后台独有 描述", "duration": 15}
    b = run_case("B", DAY, make_backend_own(3) + [extra], make_own(3))
    check("B1 rc=2（不一致）", b["rc"] == 2, b["rc"])
    check("B2 BACKEND_ONLY 1 条", b["out"].count("BACKEND_ONLY ") == 1, b["out"][-300:])
    check("B3 无 CROSSDAY", "CROSSDAY" not in b["out"], b["out"][-300:])
    check("B4 发 urg 告警（条数不一致）", len(b["alerts"]) == 1 and "条数不一致" in b["alerts"][0]["title"], b["alerts"])

    # C. 跨日但时间差 5h（>2h）→ 不算 CROSSDAY → 仍告警
    far = {"object_id": "obj-far", "export_id": "export/far-1", "create_time": "2026-12-23T14:00:00+00:00",
           "short_title": "时间差太远", "desc": "时间差太远 描述", "duration": 15}
    far_c = {"slug": "20261222-far", "day": PREV, "title": "时间差太远", "platforms": ["sph"], "status": "published",
             "published_at": "2026-12-23T09:00:00+00:00", "video_id": "far-1"}
    c = run_case("C", DAY, make_backend_own(3) + [far], make_own(3) + [far_c])
    check("C1 rc=2（超 2h 不算跨日）", c["rc"] == 2, c["rc"])
    check("C2 BACKEND_ONLY 1 条 / 无 CROSSDAY", c["out"].count("BACKEND_ONLY ") == 1 and "CROSSDAY" not in c["out"], c["out"][-300:])
    check("C3 发 urg 告警", len(c["alerts"]) == 1 and "条数不一致" in c["alerts"][0]["title"], c["alerts"])

    # D. 后台 0 < 中台 4 → NOTE 不判 OK、无告警、rc=0
    central_d = [{"slug": f"p-{i}", "day": PREV, "title": f"前日{i}", "platforms": ["sph", "douyin", "xhs"],
                  "status": "published", "published_at": "2026-12-22T08:30:00+00:00", "video_id": f"p-{i}"} for i in range(4)]
    d = run_case("D", PREV, [], central_d)
    check("D1 rc=0（NOTE 不算失败）", d["rc"] == 0, d["rc"])
    check("D2 NOTE 后台 0 < 中台 4", "NOTE 后台 0 < 中台 4" in d["out"], d["out"][-300:])
    check("D3 不打印 OK / 无告警", "OK 后台=中台" not in d["out"] and not d["alerts"], (d["out"][-200:], d["alerts"]))

    npass = sum(1 for _, ok in results if ok)
    print(f"\n=== {npass}/{len(results)} PASS ===")
    return 0 if npass == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
