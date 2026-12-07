#!/usr/bin/env python3
"""抓取单条视频的留存曲线：打开详情 → 高视口截图 → 定位图表 → 像素还原。
用法：python3 scripts/collect_sph_retention.py --index 0 [--out state/retention/x.json]
"""
import argparse, json, os, subprocess, sys, time

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT=os.path.join(ROOT,"content","sph-retention-shot.png")

JS = r'''
const PROFILE_NAME = "视频翻拍公司";
const wanted = (await profiles()).find((x) => x.name === PROFILE_NAME);
const wantId = wanted ? wanted.id : "Profile 2";
const spaces = await listTaskSpaces();
const prefer = ["videostats-sph", "sph-stats-company", "sph-publish-Profile2"];
const pick = prefer.map((n) => spaces.find((s) => s.profileId === wantId && s.name === n)).find(Boolean)
  || spaces.find((s) => s.profileId === wantId && s.name);
const task = pick ? await taskSpace(pick.id) : await taskSpace("sph-stats-company", { profileId: wantId });
const p = (await task.pages())[0] ?? (await task.adopt((await task.tabs())[0].page));
await p.goto("https://channels.weixin.qq.com/platform/statistic/post").catch(()=>{});
await p.waitForTimeout(8000);
await p.evaluate(() => { const all=[]; const walk=(r)=>{r.querySelectorAll('*').forEach(n=>{all.push(n); if(n.shadowRoot) walk(n.shadowRoot);});}; walk(document);
  const el=all.find(n=>!n.children.length && (n.textContent||'').trim()==='单篇视频'); if(el) el.click(); });
await p.waitForTimeout(7000);
const idx = IDX;
const rowinfo = await p.evaluate((i) => {
  const all=[]; const walk=(r)=>{r.querySelectorAll('*').forEach(n=>{all.push(n); if(n.shadowRoot) walk(n.shadowRoot);});}; walk(document);
  const els=all.filter(n=>!n.children.length && (n.textContent||'').trim()==='查看');
  if(els.length<=i) return null;
  const row = els[i].closest('tr') || els[i].closest('[class*=row]') || els[i].parentElement?.parentElement;
  if(!row) return null;
  const txt = (row.innerText||'').replace(/\s+/g,' ').trim();
  const m = txt.match(/(\d{4}\/\d{2}\/\d{2})/);
  return { text: txt.slice(0,120), date: m?m[1]:null };
}, idx);
console.log("ROW:"+JSON.stringify(rowinfo));
const ok = await p.evaluate((i) => { const all=[]; const walk=(r)=>{r.querySelectorAll('*').forEach(n=>{all.push(n); if(n.shadowRoot) walk(n.shadowRoot);});}; walk(document);
  const els=all.filter(n=>!n.children.length && (n.textContent||'').trim()==='查看');
  if(els.length<=i) return false; els[i].click(); return true; }, idx);
if(!ok){ console.log("NO_ROW"); } else {
  await p.waitForTimeout(9000);
  try { await p.cdp("Emulation.setDeviceMetricsOverride", {width:1908, height:3000, deviceScaleFactor:1, mobile:false}); } catch(e){}
  await p.waitForTimeout(2500);
  const title = await p.evaluate(() => {
    const all=[]; const walk=(r)=>{r.querySelectorAll('*').forEach(n=>{all.push(n); if(n.shadowRoot) walk(n.shadowRoot);});}; walk(document);
    const el=all.find(n=>!n.children.length && /本视频由 AI 生成|本视频含AI生成内容|#/.test((n.textContent||'')) && (n.textContent||'').length>8 && (n.textContent||'').length<120);
    return el ? (el.textContent||'').trim() : null;
  });
  console.log("TITLE:"+JSON.stringify(title));
  const box = await p.evaluate(() => { const all=[]; const walk=(r)=>{r.querySelectorAll('*').forEach(n=>{all.push(n); if(n.shadowRoot) walk(n.shadowRoot);});}; walk(document);
    const el=all.find(n=>!n.children.length && (n.textContent||'').trim()==='观众留存趋势');
    if(!el) return null; const b=el.getBoundingClientRect();
    return {x:Math.round(b.x), y:Math.round(b.y)}; });
  console.log("LABEL:"+JSON.stringify(box));
  await p.screenshot({ path: SHOTPATH });
  console.log("SHOT");
}
'''

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--index",type=int,default=0); ap.add_argument("--out",default=None)
    a=ap.parse_args()
    js=JS.replace("IDX",str(a.index)).replace("SHOTPATH",json.dumps(SHOT))
    r=subprocess.run(["ego-browser","nodejs"],input=js,capture_output=True,text=True,timeout=300)
    out=(r.stdout or "")+(r.stderr or "")
    if "SHOT" not in out: print("FAIL", out[-300:]); sys.exit(2)
    label=None; title=None; rowinfo=None
    for line in out.splitlines():
        if line.startswith("ROW:"):
            try: rowinfo=json.loads(line[4:])
            except Exception: pass
        if line.startswith("TITLE:"):
            try: title=json.loads(line[6:])
            except Exception: pass
        if line.startswith("LABEL:"):
            try: label=json.loads(line[6:])
            except Exception: pass
    if not label: print("NO_LABEL"); sys.exit(2)
    # 图表区域：标签下方 40px 起，高 340px；x 从标签左侧 60 到右侧 +760
    cx0=max(0,label["x"]-10); cy0=label["y"]+40; cx1=cx0+780; cy1=cy0+340
    res=subprocess.run([sys.executable,os.path.join(ROOT,"scripts","retention_curve.py"),
                        "--img",SHOT,"--crop",f"{cx0},{cy0},{cx1},{cy1}"],capture_output=True,text=True,timeout=180)
    print(res.stdout.strip()[-600:])
    series=None
    for line in res.stdout.splitlines():
        if line.strip().startswith("["):
            try: series=json.loads(line)
            except Exception: pass
    if not series: print("NO_SERIES"); sys.exit(2)
    rec={"index":a.index,"title":title,"row":rowinfo,"captured_at":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"label_xy":[label["x"],label["y"]],"series":series}
    outp=a.out or os.path.join(ROOT,"state","retention",f"idx{a.index}.json")
    os.makedirs(os.path.dirname(outp),exist_ok=True)
    json.dump(rec,open(outp,"w"),ensure_ascii=False,indent=1)
    print("saved",outp)

if __name__=="__main__": main()
