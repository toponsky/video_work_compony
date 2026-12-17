#!/usr/bin/env python3
"""发布前自检：确认 Profile 2 的视频号登录态有效。退出码 0=OK, 2=需登录, 1=异常。

判定改成调 post_list 接口（页面里同源 fetch，自动带 cookie）：
之前读 body.innerText 会被 wujie 微前端/iframe 的空白页误判成未登录。
"""
import subprocess, sys, json, argparse

JS = '''const SPACE = "sph-check-" + Date.now();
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
    return { err: j.errCode, finder: finder, hasList: !!(j.data && j.data.list) };
  } catch (e) { return { err: -1, error: String(e).slice(0, 120) }; }
});
console.log("PREFLIGHT:" + JSON.stringify(r));
try { await completeTaskSpace(task.id ?? task.taskId ?? SPACE, { keep: false }); } catch (e) {}
'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="Profile 2")
    a = ap.parse_args()
    prof = a.profile
    script = JS.replace('"Profile 2"', json.dumps(prof))
    # 2026-12-17 18:08 CFO：**ego 瞬时失败（SESSION_FAIL）不能写成"登录失效"**
    # → 重试 2 次；仍拿不到判定 → `EGO_ERR`（exit 3），不写 300342、不叫扫码
    line, out = None, ""
    for _try in range(3):
        r = subprocess.run(["ego-browser", "nodejs"], input=script, capture_output=True, text=True, timeout=180)
        out = (r.stdout or "") + (r.stderr or "")
        line = next((l for l in out.splitlines() if l.startswith("PREFLIGHT:")), None)
        if line:
            break
        if _try < 2:
            print(f"EGO_RETRY {_try+1}/2 无法判断登录态（ego 未返回判定）", file=sys.stderr)
    if not line:
        print("EGO_ERR 无法判断登录态（ego 不可用/SESSION_FAIL；**不是登录失效**，不写登录失效码）")
        print(out[-300:]); sys.exit(3)
    d = json.loads(line[len("PREFLIGHT:"):])
    err = d.get("err")
    if err == 0 and d.get("finder"):
        print("OK 视频号已登录（明天无云）"); sys.exit(0)
    if err in (300333, 300334, 300342):   # 2026-12-17 CFO：**真 300342 = 登录失效 → exit 2 + 扫码文案**
        print("LOGIN_REQUIRED 视频号登录态失效，需要扫码"); sys.exit(2)
    print(f"ERROR 自检接口返回 {err} {str(d.get('error') or '')[:120]}"); sys.exit(1)

if __name__ == "__main__":
    main()
