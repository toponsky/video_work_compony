#!/usr/bin/env python3
"""视频号登录态保活心跳（方案 A，2026-12-10 CFO 批准试跑）。

每小时代开一次 platform 页面 + 调一次 post_list（pageSize=1），确认会话仍有效，
把结果追加到 state/sph-keepalive.log。**只读**：不改登录态、不模拟扫码、不发内容。

用法：
  python3 scripts/sph_keepalive.py            # 跑一次，写日志
  python3 scripts/sph_keepalive.py --quiet    # 只在异常时输出

退出码：0 = OK；2 = AUTH_FAIL（300342，需人工扫码）；3 = ego 异常（不是登录问题）
"""
import argparse, datetime, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "sph-keepalive.log")

JS = '''const SPACE = "sph-keepalive-" + Date.now();
const task = await taskSpace(SPACE, { profileId: "Profile 2" });
const p = task.page("p1");
await p.goto("https://channels.weixin.qq.com/platform", { waitUntil: "domcontentloaded", timeout: 60000 }).catch(()=>{});
await p.waitForTimeout(2500);
const r = await p.evaluate(async () => {
  const finder = localStorage.getItem("finder_username") || "";
  const pageUrl = encodeURIComponent("https://channels.weixin.qq.com/platform/post/list");
  const url = "/micro/content/cgi-bin/mmfinderassistant-bin/post/post_list?_aid=" + crypto.randomUUID() +
              "&_rid=" + crypto.randomUUID() + "&_pageUrl=" + pageUrl;
  try {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pageSize: 1, timestamp: String(Date.now()), _log_finder_uin: "",
        _log_finder_id: finder, rawKeyBuff: "", pluginSessionId: null, scene: 7, reqScene: 7 })
    });
    const j = await res.json();
    return { err: j.errCode, finder: finder, hasList: !!(j.data && j.data.list), page: location.href };
  } catch (e) { return { err: -1, error: String(e).slice(0, 120) }; }
});
console.log("KEEPALIVE:" + JSON.stringify(r));
'''


def log(line):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    try:
        r = subprocess.run(["ego-browser", "nodejs"], input=JS, capture_output=True, text=True, timeout=180)
    except Exception as e:
        print(f"EGO_ERR {e}"); log(f"{now} EGO_ERR {e}"); sys.exit(3)
    out = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in out.splitlines() if l.startswith("KEEPALIVE:")), None)
    if not line:
        tail = out.strip().splitlines()[-3:]
        msg = f"EGO_ERR 无 KEEPALIVE 输出：{' | '.join(tail)[:200]}"
        print(msg); log(f"{now} EGO_ERR {msg}"); sys.exit(3)
    d = json.loads(line[len("KEEPALIVE:"):])
    err = d.get("err")
    if err == 0:
        print(f"OK {now} finder={bool(d.get('finder'))} hasList={d.get('hasList')}")
        log(f"{now} OK hasList={d.get('hasList')}")
        sys.exit(0)
    if err == 300342:
        msg = "AUTH_FAIL 300342 登录态失效，需要人工扫码（python3 scripts/relogin_sph.py --fresh）"
        print(f"ALERT {now} {msg}")
        log(f"{now} AUTH_FAIL 300342")
        sys.exit(2)
    msg = f"UNEXPECTED err={err} {json.dumps(d, ensure_ascii=False)[:160]}"
    print(msg); log(f"{now} {msg}"); sys.exit(3)


if __name__ == "__main__":
    main()
