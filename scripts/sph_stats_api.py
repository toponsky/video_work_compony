#!/usr/bin/env python3
"""视频号统计 API 采集：post_list（逐条指标）+ get_feed_lost_rate（留存曲线）。
Cookie 从 ego 现取，不落盘。用法：python3 scripts/sph_stats_api.py [--days 30] [--curves]
"""
import argparse, json, ssl, subprocess, sys, time, urllib.request, uuid

HOST="https://channels.weixin.qq.com"
BASE=HOST+"/micro/statistic/cgi-bin/mmfinderassistant-bin/statistic"
# 注意：「sph-publish-Profile2」这个空间现在绑在 Default（亲子视频）profile 上，
# 那边没有视频号会话，会直接落到登录页 → post_list 返回 300333。
# 所以按 profile 名字解析，挑一个真正属于「视频翻拍公司」（Profile 2）的空间。
SESSION_JS='''
const PROFILE_NAME = "视频翻拍公司";
const wanted = (await profiles()).find((x) => x.name === PROFILE_NAME);
const wantId = wanted ? wanted.id : "Profile 2";
const spaces = await listTaskSpaces();
// 只复用 ownership=="agent" 的空间（agent 还握着控制权）。
// "agentDelegatedToUser" 上可能挂着本地网络访问权限弹窗，task.tabs() 会直接抛
// "A browser permission prompt ... has appeared"，之前这里兜底挑到这种空间，
// 采集整轮失败还被误报成「视频号登录失效」。"user" 是用户自己的标签，也不碰。
const usable = spaces.filter((s) => s.profileId === wantId && s.ownership === "agent");
const prefer = ["videostats-sph", "sph-stats-company", "sph-publish-Profile2"];
const pick = prefer.map((n) => usable.find((s) => s.name === n)).find(Boolean)
  || usable.find((s) => s.name);
const created = !pick;   // 2026-12-19：本轮新建的 space 用完即关（历史泄漏 187 个 sph-stats-company）
const task = pick ? await taskSpace(pick.id)
                  : await taskSpace("sph-stats-company", { profileId: wantId });
const p = (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));
await p.goto("https://channels.weixin.qq.com/platform/statistic/post").catch(()=>{});
await p.waitForTimeout(6000);
const d = await p.evaluate(() => ({ url: location.href, cookies: document.cookie,
  finderId: localStorage.getItem("finder_username") || "" }));
console.log("SESSION:"+JSON.stringify(d));
try { if (created) await completeTaskSpace(task.id ?? task.taskId ?? "sph-stats-company", { keep: false }); } catch (e) {}
'''

def session():
    r=subprocess.run(["ego-browser","nodejs"],input=SESSION_JS,capture_output=True,text=True,timeout=240)
    out=(r.stdout or "")+(r.stderr or "")
    for line in out.splitlines():
        if line.startswith("SESSION:"):
            d=json.loads(line[8:])
            if "login" in d.get("url",""):
                raise SystemExit("NO_SESSION: 落在登录页，需要扫码重新登录 "+d.get("url",""))
            if "sessionid" in d.get("cookies",""): return d["cookies"], d["finderId"]
    # 没拿到 SESSION 时按真实原因分流：只有确实落在登录页才算登录失效，
    # 权限弹窗/ego 崩溃属于环境问题，别让告警把人和值班脚本带偏去扫码。
    if "permission prompt" in out or "agentDelegatedToUser" in out:
        raise SystemExit("EGO_PROMPT: ego 里有权限弹窗接管了任务空间，需要人在 ego lite 窗口点掉："+out[-300:])
    if "login" in out or "ScanQRCode" in out or "loginPage" in out:
        raise SystemExit("NO_SESSION: 需要扫码重新登录 "+out[-300:])
    raise SystemExit("EGO_ERROR: ego 采集脚本异常（非登录问题）"+out[-300:])

def post(path, body, cookies, referer):
    common={"_aid":str(uuid.uuid4()),"_rid":str(uuid.uuid4()),
            "_pageUrl":"https://channels.weixin.qq.com"+referer}
    url=f"{BASE}/{path}?"
    url+="&".join(f"{k}={urllib.parse.quote(v)}" for k,v in common.items())
    data=json.dumps(body).encode()
    req=urllib.request.Request(url,data=data,method="POST",headers={
        "Content-Type":"application/json","Cookie":cookies,
        "Origin":HOST,"Referer":HOST+referer,"User-Agent":"Mozilla/5.0"})
    ctx=ssl._create_unverified_context()
    with urllib.request.urlopen(req,timeout=60,context=ctx) as r:
        raw=r.read().decode("utf-8","ignore")
    try: return json.loads(raw)
    except Exception: raise SystemExit("BAD_JSON "+raw[:200])

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--days",type=int,default=30)
    ap.add_argument("--curves",action="store_true"); ap.add_argument("--out",default="/tmp/sph_stats.json")
    a=ap.parse_args()
    import urllib.parse
    cookies, finder = session()
    end=int(time.time()); start=end-a.days*86400
    body={"pageSize":50,"currentPage":1,"sort":0,"order":0,"startTime":start,"endTime":end,
          "timestamp":str(int(time.time()*1000)),"_log_finder_uin":"","_log_finder_id":finder,
          "rawKeyBuff":"","pluginSessionId":None,"scene":7,"reqScene":7}
    # 粉丝趋势（含来源分布）
    fans=None
    try:
        fb={"startTs":str(end-7*86400),"endTs":str(end),"interval":3,
            "timestamp":str(int(time.time()*1000)),"_log_finder_uin":"","_log_finder_id":finder,
            "rawKeyBuff":"","pluginSessionId":None,"scene":7,"reqScene":7}
        fr=post("fans_trend", fb, cookies, "/micro/statistic/fans")
        if fr.get("errCode")==0:
            fd=fr.get("data") or {}
            total=fd.get("total") or []
            fans={"total":total[-1] if total else None,
                  "add":(fd.get("add") or [0])[-1],"reduce":(fd.get("reduce") or [0])[-1],
                  "sources":[{"name":x.get("tabTypeName"),"total":(x.get("total") or [0])[-1]}
                             for x in (fd.get("fansDataByTabtype") or [])]}
            print("粉丝:", fans["total"], "来源:", fans["sources"], flush=True)
    except Exception as e:
        print("fans_trend 失败:", str(e)[:120], flush=True)
    res=post("post_list", body, cookies, "/micro/statistic/post")
    if res.get("errCode")!=0: raise SystemExit("ERR "+json.dumps(res)[:300])
    items=res["data"]["list"]
    print("videos", len(items))
    out=[]
    for it in items:
        d=it.get("desc") or {}
        media=(d.get("media") or [{}])[0]
        rec={"object_id":it["objectId"],"export_id":it.get("exportId"),
             "create_time":it.get("createTime"),"desc":(d.get("description") or "").strip(),
             "short_title":((d.get("shortTitle") or [{}])[0].get("shortTitle") or ""),
             "read":it.get("readCount"),"like":it.get("likeCount"),"comment":it.get("commentCount"),
             "forward":it.get("forwardCount"),"fav":it.get("favCount"),"follow":it.get("followCount"),
             "full_play_rate":it.get("fullPlayRate"),"avg_play_sec":it.get("avgPlayTimeSec"),
             "fast_flip_rate":it.get("fastFlipRate"),"yesterday_read":it.get("yesterdayReadCount"),
             "duration":media.get("videoPlayLen"),"cover":media.get("thumbUrl") or media.get("coverUrl")}
        if a.curves:
            r=post("get_feed_lost_rate",{"feedId":it["objectId"],"timestamp":str(int(time.time()*1000)),
                "_log_finder_uin":"","_log_finder_id":finder,"rawKeyBuff":"","pluginSessionId":None,
                "scene":7,"reqScene":7}, cookies, "/micro/statistic/postDetail")
            if r.get("errCode")==0:
                dd=r["data"]
                rec["video_len"]=dd.get("videoLen")
                rec["lost"]=dd.get("items")
        out.append(rec)
        print(f'  {rec["read"]:>5} {rec["full_play_rate"]} {rec["avg_play_sec"]}s {rec["short_title"][:16]}')
    json.dump({"start":start,"end":end,"fans":fans,"items":out}, open(a.out,"w"), ensure_ascii=False, indent=1)
    print("saved", a.out)

if __name__=="__main__": main()
