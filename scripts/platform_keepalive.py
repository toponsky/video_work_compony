#!/usr/bin/env python3
"""三平台登录态保活心跳（视频号 / 抖音 / 小红书），2026-12-10 鸣总批准，先试跑。

做法（只读，绝不改登录态、不模拟扫码、不发内容）：
  视频号：沿用 sph_keepalive 的 post_list 探针（errCode 0 = OK，300342 = 失效）
  抖音  ：打开 creator.douyin.com，看是否落到登录页 / 是否出现"扫码登录"
  小红书：打开 creator.rednote.com，同上
每平台结果追加 state/platform-keepalive.log，并按需发邮件。

用法：
  python3 scripts/platform_keepalive.py            # 三个平台都跑
  python3 scripts/platform_keepalive.py --only sph,douyin
  python3 scripts/platform_keepalive.py --quiet
退出码：0 全部 OK；2 有平台需扫码；3 探测异常（不是登录问题）
"""
import argparse, urllib.request, datetime, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "platform-keepalive.log")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from login_expected import split_bad as _split_login_expected  # D-20261214-43 计划内登录失效窗口
PROFILE = "Profile 2"

PLATFORMS = {
    "sph": {"name": "视频号", "url": "https://channels.weixin.qq.com/platform"},
    "douyin": {"name": "抖音", "url": "https://creator.douyin.com/creator-micro/home"},
    "xhs": {"name": "小红书", "url": "https://creator.rednote.com/new/note-manager"},
}

DOM_JS = '''const SPACE = "ka-" + Date.now();
const task = await taskSpace(SPACE, { profileId: "%(profile)s" });
const p = task.page("p1");
await p.goto("%(url)s", { waitUntil: "domcontentloaded", timeout: 60000 }).catch(()=>{});
await p.waitForTimeout(3500);
const r = await p.evaluate(() => {
  const t = (document.title || "").slice(0, 80);
  const body = (document.body ? document.body.innerText : "").slice(0, 4000);
  const loginWords = ["扫码登录", "登录后", "请登录", "手机号登录", "验证码登录"];
  const hit = loginWords.filter(w => body.includes(w));
  return { title: t, url: location.href, loginHits: hit, bodyLen: body.length };
});
console.log("KA:" + JSON.stringify(r));
try { await task.finish({ keep: false }); } catch (e) {}
'''

SPH_JS = '''const SPACE = "ka-sph-" + Date.now();
const task = await taskSpace(SPACE, { profileId: "%(profile)s" });
const p = task.page("p1");
await p.goto("%(url)s", { waitUntil: "domcontentloaded", timeout: 60000 }).catch(()=>{});
await p.waitForTimeout(2500);
const r = await p.evaluate(async () => {
  const finder = localStorage.getItem("finder_username") || "";
  const pageUrl = encodeURIComponent("https://channels.weixin.qq.com/platform/post/list");
  const url = "/micro/content/cgi-bin/mmfinderassistant-bin/post/post_list?_aid=" + crypto.randomUUID() +
              "&_rid=" + crypto.randomUUID() + "&_pageUrl=" + pageUrl;
  try {
    const res = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pageSize: 1, timestamp: String(Date.now()), _log_finder_uin: "",
        _log_finder_id: finder, rawKeyBuff: "", pluginSessionId: null, scene: 7, reqScene: 7 }) });
    const j = await res.json();
    return { err: j.errCode, finder: !!finder };
  } catch (e) { return { err: -1, error: String(e).slice(0, 120) }; }
});
console.log("KA:" + JSON.stringify(r));
try { await task.finish({ keep: false }); } catch (e) {}
'''

def log(line):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(LOG, "a", encoding="utf-8").write(line + "\n")

def run_ego(js, timeout=200):
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in out.splitlines() if l.startswith("KA:")), None)
    if not line:
        return None, out.strip().splitlines()[-3:]
    return json.loads(line[3:]), []

def check(key):
    cfg = PLATFORMS[key]
    js = (SPH_JS if key == "sph" else DOM_JS) % {"profile": PROFILE, "url": cfg["url"]}
    d, tail = run_ego(js)
    if d is None:
        return {"platform": key, "status": "EGO_ERR", "detail": " | ".join(tail)[:200]}
    if key == "sph":
        err = d.get("err")
        if err == 0: return {"platform": key, "status": "OK", "detail": f"finder={d.get('finder')}"}
        if err == 300342: return {"platform": key, "status": "AUTH_FAIL", "detail": "300342 需扫码"}
        return {"platform": key, "status": "UNEXPECTED", "detail": json.dumps(d, ensure_ascii=False)[:160]}
    hits = d.get("loginHits") or []
    if hits:
        return {"platform": key, "status": "AUTH_FAIL", "detail": "页面出现登录词: " + ",".join(hits) + " | url=" + str(d.get("url"))[:80]}
    return {"platform": key, "status": "OK", "detail": f"title={d.get('title')} bodyLen={d.get('bodyLen')}"}

def in_publish_window(now=None):
    """发布窗口内让路：08:25-08:45 / 12:25-12:45 / 17:55-18:20
    理由（2026-12-13）：心跳与发布同窗口抢 ego space → `page label not found`。
    心跳是可延后的，发布不是。"""
    n = now or datetime.datetime.now()
    h, m = n.hour, n.minute
    windows = [(8, 25, 45), (12, 25, 45), (17, 55, 60), (18, 0, 20)]
    for wh, m0, m1 in windows:
        if h == wh and m0 <= m < m1:
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="sph,douyin,xhs")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--force", action="store_true", help="发布窗口内也强制跑（默认让路）")
    a = ap.parse_args()
    if in_publish_window() and not getattr(a, "force", False):
        msg = f"{datetime.datetime.now().strftime('%H:%M')} PUBLISH_WINDOW_SKIP 发布窗口内让路（避免抢 ego space）"
        print(msg)
        log(f"{datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')} SKIP publish-window")
        return 0
    keys = [k.strip() for k in a.only.split(",") if k.strip() in PLATFORMS]
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    results, need_scan, err = [], [], False
    for k in keys:
        try:
            r = check(k)
        except Exception as e:
            r = {"platform": k, "status": "EGO_ERR", "detail": str(e)[:160]}
        results.append(r)
        log(f"{now} {k} {r['status']} {r['detail']}")
        if r["status"] == "AUTH_FAIL":
            need_scan.append(PLATFORMS[k]["name"])
        elif r["status"] in ("EGO_ERR", "UNEXPECTED"):
            err = True
        if not a.quiet:
            print(f"[{PLATFORMS[k]['name']}] {r['status']} — {r['detail']}")
    # 把本轮结果推给中台 /publish 页（best-effort，失败不影响退出码）
    try:
        # 先把自己这轮开的 space 关掉（CFO 2026-12-10：心跳不留 tab），再数残留
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "ego_spaces.py"),
                            "--close", "--prefix", "ka-"], capture_output=True, text=True, timeout=180)
        except Exception:
            pass
        # 残留 space 数（CFO 2026-12-10：>0 要能在 /publish 一眼看到）
        try:
            sc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "ego_spaces.py"), "--count"],
                                capture_output=True, text=True, timeout=120)
            spaces = int((sc.stdout or "0").strip().splitlines()[-1] or 0)
        except Exception:
            spaces = None
        payload = {"checked_at": now, "spaces": spaces,
                   # 页面上的平台 id：视频号在 publish_events 里叫 channels，不是 sph
                   "items": {("channels" if r["platform"] == "sph" else r["platform"]):
                             {"state": "ok" if r["status"] == "OK" else r["status"].lower(), "at": now} for r in results}}
        if spaces:
            log(f"{now} SPACES_LEAK {spaces}")
        req = urllib.request.Request("http://192.168.178.132:8080/api/keepalive",
                                     data=json.dumps(payload, ensure_ascii=False).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:
        log(f"{now} KEEPALIVE_PUSH_FAIL {str(e)[:80]}")

    if need_scan:
        # D-20261214-43：计划内登录失效窗口（state/login-expected-down.yaml，到 until 自动失效）内只记日志、
        # 发飞书；窗口内登录页已关/无码可扫，重复告警无意义。窗口外/缺字段/过期照旧告警。退出码仍为 2。
        bad_keys = [r["platform"] for r in results if r["status"] == "AUTH_FAIL"]
        quiet_keys, real_keys, notes = _split_login_expected(bad_keys)
        for k in quiet_keys:
            msg = f"QUIET_WINDOW 计划内登录失效窗口（{notes.get(k, '')}）→ 不告警：{PLATFORMS[k]['name']}"
            log(f"{now} QUIET_WINDOW {k} {notes.get(k, '')}")
            if not a.quiet:
                print(msg)
        if real_keys:
            real_results = [r for r in results if r["platform"] in real_keys]
            real_names = [PLATFORMS[k]["name"] for k in real_keys]
            body = "以下平台登录失效，需要扫码：" + "、".join(real_names) + "\n" + json.dumps(real_results, ensure_ascii=False, indent=1)
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                            "--subject", "【视频翻拍公司】平台登录失效：" + "、".join(real_names),
                            "--body", body], timeout=120)
        sys.exit(2)
    sys.exit(3 if err else 0)

if __name__ == "__main__":
    main()
