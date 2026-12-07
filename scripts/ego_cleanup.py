#!/usr/bin/env python3
"""关掉采集/发布时 ego lite 打开的空间（只关 agent 还握着控制权的，不碰用户的标签）。
用法：python3 scripts/ego_cleanup.py [--dry]

为什么要挑 ownership：ego 会因为浏览器权限弹窗把空间转成 agentDelegatedToUser，
那种空间 task.tabs() 会直接抛 "A browser permission prompt ... has appeared"，
只能等人点掉弹窗；用 closeTaskSpace 关 agent 空间则会把标签退回用户，空间留在列表里越堆越多。
正确姿势是 taskSpace(id).finish({keep: []})，空间直接消失。
"""
import argparse, json, subprocess

JS='''
const sp = await ego.listTaskSpaces();
console.log("SPACES:"+JSON.stringify(sp.taskSpaces.map(s=>({id:s.id,name:s.name,ownership:s.ownership,profileId:s.profileId}))));
'''
CLOSE='''
try {
  const t = await taskSpace(ID);
  await t.finish({ keep: [] });
  console.log("FINISHED:"+ID);
} catch (e) {
  console.log("FINISH_FAIL:"+ID+":"+String(e).slice(0,160));
}
'''

def run(js):
    r=subprocess.run(["ego-browser","nodejs"],input=js,capture_output=True,text=True,timeout=180)
    return (r.stdout or "")+(r.stderr or "")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--dry",action="store_true"); a=ap.parse_args()
    out=run(JS)
    spaces=[]
    for line in out.splitlines():
        if line.startswith("SPACES:"):
            spaces=json.loads(line[7:])
    mine=[s for s in spaces if s.get("profileId")=="Profile 2"]
    targets=[s for s in mine if s.get("ownership")=="agent"]
    stuck=[s for s in mine if s.get("ownership")=="agentDelegatedToUser"]
    if not targets:
        print("没有需要关闭的标签")
    for s in targets:
        if a.dry:
            print("将关闭:", s["id"], s["name"]); continue
        r=run(CLOSE.replace("ID",str(s["id"])))
        ok = ("FINISHED:"+str(s["id"])) in r
        print("关闭", s["id"], s["name"], "ok" if ok else r[-120:])
    for s in stuck:
        print(f"跳过 {s['id']} {s['name']}：控制权在用户手上（有权限弹窗待处理）")

if __name__=="__main__": main()
