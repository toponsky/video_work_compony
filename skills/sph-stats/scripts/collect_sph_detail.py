#!/usr/bin/env python3
"""自动导出视频号「单篇视频」明细并入库。
步骤：打开统计页 → 点「单篇视频」→ 点「下载表格」→ 等新文件 → 导入 Pi。
用法：python3 scripts/collect_sph_detail.py
"""
import os, subprocess, sys, time, glob

DL=os.path.expanduser("~/Downloads")
PATTERN=os.path.join(DL,"视频号动态数据明细*.csv")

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
await p.waitForTimeout(9000);
const findText = (txt) => p.evaluate((t) => {
  const all=[]; const walk=(r)=>{r.querySelectorAll('*').forEach(n=>{all.push(n); if(n.shadowRoot) walk(n.shadowRoot);});}; walk(document);
  const el = all.find(n=>!n.children.length && (n.textContent||'').trim()===t);
  if(!el) return null; const b=el.getBoundingClientRect();
  return {x:Math.round(b.x+b.width/2), y:Math.round(b.y+b.height/2)};
}, txt);
const tab = await findText("单篇视频");
if (tab) { await p.mouse.click(tab.x, tab.y); await p.waitForTimeout(7000); }
const btn = await findText("下载表格");
if (!btn) { console.log("NO_BUTTON"); }
else { await p.mouse.click(btn.x, btn.y); console.log("CLICKED"); }
'''

def latest_mtime():
    files=glob.glob(PATTERN)
    return max((os.path.getmtime(f) for f in files), default=0), (files[0] if files else None)

def main():
    before,_=latest_mtime()
    r=subprocess.run(["ego-browser","nodejs"],input=JS,capture_output=True,text=True,timeout=240)
    out=(r.stdout or "")+(r.stderr or "")
    if "CLICKED" not in out:
        print("DOWNLOAD_BUTTON_NOT_FOUND"); print(out[-300:]); sys.exit(2)
    # 等新文件
    for _ in range(30):
        time.sleep(3)
        m,_=latest_mtime()
        if m > before + 1: break
    files=sorted(glob.glob(PATTERN), key=os.path.getmtime, reverse=True)
    if not files: print("NO_CSV"); sys.exit(2)
    newest=files[0]
    print("csv:", newest, os.path.getsize(newest), "bytes")
    r=subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)),"import_sph_csv.py"),
                      "--csv", newest], capture_output=True, text=True, timeout=300)
    print(r.stdout.strip() or r.stderr[-300:])

if __name__=="__main__": main()
