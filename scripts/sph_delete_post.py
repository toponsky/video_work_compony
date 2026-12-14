#!/usr/bin/env python3
"""视频号删除单条作品（HTTP API，后台同款调用，不点界面）。

2026-12-14 用途：slot1 双发，删 08:52:07 那条重复（保留 08:49:20 canonical）。

接口来自后台前端 bundle（不发散猜测）：
    deletePost(e){ return this.post({url: this.getApiUrl("delete"),
                                    data: {objectId: e}}) }
    {"name":"delete","path":"/post/post_delete"}
即 POST /micro/content/cgi-bin/mmfinderassistant-bin/post/post_delete
body: {"objectId": "<post_list 里的 objectId>"}

护栏（防删错）：
  1. 必须给 --create-time（比 objectId 好核对：创建时间唯一且肉眼可校）
  2. --desc-prefix 必须命中目标描述前缀，否则拒绝
  3. 默认 --dry：只打印计划；加 --yes 才真删
  4. 删前删后各拉一次 post_list，打印条数/是否仍在，供审计留痕

用法：
  python3 scripts/sph_delete_post.py --create-time 1797238327 \
      --desc-prefix "爱尔兰政府" --dry
  python3 scripts/sph_delete_post.py --create-time 1797238327 \
      --desc-prefix "爱尔兰政府" --yes
"""
import argparse
import json
import subprocess
import sys

JS_TMPL = r'''
const SPACE = "sph-del-" + Date.now();
const task = await taskSpace(SPACE, { profileId: __PROFILE__ });
const p = task.page("p1");
await p.goto("https://channels.weixin.qq.com/platform/post/list", { waitUntil: "domcontentloaded", timeout: 60000 }).catch(()=>{});
await p.waitForTimeout(2500);
const r = await p.evaluate(async (cfg) => {
  const finder = localStorage.getItem("finder_username") || "";
  const api = (name) => "/micro/content/cgi-bin/mmfinderassistant-bin/post/" + name +
      "?_aid=" + crypto.randomUUID() + "&_rid=" + crypto.randomUUID() +
      "&_pageUrl=" + encodeURIComponent("https://channels.weixin.qq.com/platform/post/list");
  const common = { timestamp: String(Date.now()), _log_finder_uin: "", _log_finder_id: finder,
                   rawKeyBuff: "", pluginSessionId: null, scene: 7, reqScene: 7 };
  const call = async (name, body) => {
    const res = await fetch(api(name), { method: "POST",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    let j = null;
    try { j = await res.json(); } catch (e) {}
    return { http: res.status, errCode: j && j.errCode, errMsg: j && j.errMsg, body: j };
  };
  const list = async () => {
    const x = await call("post_list", { pageSize: 10, ...common });
    const items = (x.body && x.body.data && x.body.data.list) || [];
    return items.map(it => ({ objectId: it.objectId, createTime: it.createTime,
      short: it.desc && it.desc.shortTitle,
      desc: (it.desc && it.desc.description) || "" }));
  };

  const before = await list();
  const target = before.find(it => it.createTime === cfg.createTime) || null;
  const out = { finder, beforeCount: before.length,
    beforeTop: before.slice(0, 3).map(it => ({ ct: it.createTime, short: it.short })),
    target: target ? { objectId: target.objectId, createTime: target.createTime, short: target.short } : null };

  if (!target) return { ...out, aborted: "TARGET_CREATE_TIME_NOT_FOUND" };
  if (cfg.descPrefix && !(target.desc || "").startsWith(cfg.descPrefix))
    return { ...out, aborted: "DESC_PREFIX_MISMATCH" };
  if (cfg.dry) return { ...out, dry: true };

  out.delete = await call("post_delete", { objectId: target.objectId });
  await new Promise(r => setTimeout(r, 3000));
  const after = await list();
  out.afterCount = after.length;
  out.afterHasTarget = after.some(it => it.createTime === cfg.createTime);
  out.afterTop = after.slice(0, 3).map(it => ({ ct: it.createTime, short: it.short }));
  return out;
}, __CFG__);
console.log("DEL:" + JSON.stringify(r));
try { await completeTaskSpace(task.id ?? task.taskId ?? SPACE, { keep: false }); } catch (e) {}
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--create-time", type=int, required=True,
                    help="目标条目的 createTime（秒级时间戳，post_list 字段）")
    ap.add_argument("--desc-prefix", default="", help="目标描述必须以此开头（护栏）")
    ap.add_argument("--profile", default="Profile 2")
    ap.add_argument("--yes", action="store_true", help="真删；不给则 dry-run")
    ap.add_argument("--dry", action="store_true", help="显式 dry-run（与默认一致）")
    a = ap.parse_args()
    cfg = {"createTime": a.create_time, "descPrefix": a.desc_prefix, "dry": not a.yes}
    js = (JS_TMPL.replace("__PROFILE__", json.dumps(a.profile))
                 .replace("__CFG__", json.dumps(cfg)))
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=300)
    out = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in out.splitlines() if l.startswith("DEL:")), None)
    if not line:
        print("NO_RESULT"); print(out[-600:]); return 1
    d = json.loads(line[4:])
    print(json.dumps(d, ensure_ascii=False, indent=1))
    if d.get("aborted") or (not d.get("dry") and d.get("afterHasTarget") is not False):
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
