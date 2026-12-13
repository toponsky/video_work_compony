#!/usr/bin/env python3
"""采集小红书 / 抖音创作者后台粉丝数（2026-12-13 CFO 要求）。

- 小红书：creator.rednote.com 首页「粉丝数」
- 抖音  ：creator.douyin.com 首页「粉丝指数」
- 落 state/platform-fans.json，并 POST 到中台 /api/platform-fans（/api/fans 会合并）
- 任一平台取不到 → alert.py urgent（不许静默），退出码 2

用法：python3 scripts/collect_platform_fans.py [--quiet]
"""
import argparse, datetime, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "state", "platform-fans.json")
PI = "http://192.168.178.132:8080"
LOG = os.path.join(ROOT, "state", "platform-fans.log")

XHS_JS = '''const task = await taskSpace("pf-xhs-" + Date.now().toString(36), { profileId: "Profile 2" });
const p = task.page("p1");
try { await p.goto("https://creator.rednote.com/", { waitUntil: "domcontentloaded", timeout: 45000 }); } catch(e) {}
await p.waitForTimeout(6000);
const r = await p.evaluate(() => {
  const txt = (document.body.innerText || "").replace(/\\s+/g, " ");
  const m = txt.match(/([\d,]+)\s*粉丝数/) || txt.match(/粉丝数[^\d]{0,8}([\d,]+)/);
  return { url: location.href, fans: m ? Number(m[1].replace(/,/g, "")) : null };
});
console.log("FANS:" + JSON.stringify(r));
try { await completeTaskSpace(task.id ?? task.taskId, { keep: false }); } catch (e) {}
'''

DY_JS = '''const task = await taskSpace("pf-dy-" + Date.now().toString(36), { profileId: "Profile 2" });
const p = task.page("p1");
try { await p.goto("https://creator.douyin.com/creator-micro/home", { waitUntil: "domcontentloaded", timeout: 45000 }); } catch(e) {}
await p.waitForTimeout(8000);
const r = await p.evaluate(() => {
  const txt = (document.body.innerText || "").replace(/\\s+/g, " ");
  const m = txt.match(/粉丝指数[^\\d]{0,6}([\\d,.]+万?)/) || txt.match(/粉丝[^\\d]{0,6}([\\d,.]+万?)/);
  if (!m) return { url: location.href, fans: null };
  let v = m[1].replace(/,/g, "");
  let fans = v.includes("万") ? Math.round(parseFloat(v) * 10000) : Number(parseFloat(v).toFixed(0));
  return { url: location.href, fans };
});
console.log("FANS:" + JSON.stringify(r));
try { await completeTaskSpace(task.id ?? task.taskId, { keep: false }); } catch (e) {}
'''


def run_js(js):
    try:
        r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=240)
    except Exception as e:
        return {"fans": None, "error": str(e)[:120]}
    out = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in out.splitlines() if l.startswith("FANS:")), None)
    if not line:
        return {"fans": None, "error": "no FANS line: " + out.strip().splitlines()[-1][:120] if out.strip() else "empty"}
    return json.loads(line[5:])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    xhs = run_js(XHS_JS)
    dy = run_js(DY_JS)
    data = {
        "xiaohongshu": {"followers": xhs.get("fans"), "captured_at": now, "source": "creator.rednote.com", "url": xhs.get("url")},
        "douyin": {"followers": dy.get("fans"), "captured_at": now, "source": "creator.douyin.com", "url": dy.get("url")},
    }
    json.dump(data, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 推中台
    push = "?"
    try:
        req = urllib.request.Request(f"{PI}/api/platform-fans", data=json.dumps(data, ensure_ascii=False).encode(),
                                     headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=15).read(); push = "ok"
    except Exception as e:
        push = "fail:" + str(e)[:80]
    line = f"{now} xhs={data['xiaohongshu']['followers']} douyin={data['douyin']['followers']} push={push}"
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    if not a.quiet:
        print(line)
    missing = [k for k, v in data.items() if v["followers"] is None]
    if missing:
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                            "--title", "平台粉丝采集失败：" + ",".join(missing),
                            "--body", json.dumps(data, ensure_ascii=False)[:400]], timeout=90)
        except Exception:
            pass
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    raise SystemExit(main())
