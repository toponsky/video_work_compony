#!/usr/bin/env python3
"""用 ego-browser 发布视频到抖音（已登录的 Yiming profile）。"""
import json, subprocess, sys, os, time

JS = '''const task = await taskSpace("dy {slug}", {{ profileId: "Profile 2" }});
const p = task.page("p1");
await p.cdp("Browser.grantPermissions", {{ permissions: ["geolocation"], origin: "https://creator.douyin.com" }}).catch(()=>{{}});
try {{ await p.goto("https://creator.douyin.com/creator-micro/content/upload"); }} catch(e) {{ console.log("goto warn"); }}
await p.waitForTimeout(6000);
await p.setInputFiles('input[type=file]', {video});
await p.waitForTimeout({wait});
const url1 = await p.url();
if (!url1.includes("/post/")) {{ console.log("UPLOAD_FAIL", url1); }}
await p.fill('input[placeholder="填写作品标题，为作品获得更多流量"]', {title});
await p.evaluate((desc) => {{ const el=document.querySelector('[contenteditable="true"]'); if(!el) return; el.focus(); el.innerHTML='<p>'+desc+'</p>'; el.dispatchEvent(new Event('input',{{bubbles:true}})); }}, {desc});
await p.waitForTimeout(1200);
await p.evaluate(() => {{ const b=Array.from(document.querySelectorAll('button')).find(x=>x.innerText.trim()==='发布' && (x.offsetWidth||x.offsetHeight)); if(b) b.click(); }});
await p.waitForTimeout(10000);
console.log("DONE", await p.url());
'''

def main():
    video, title, desc, slug = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
    wait = sys.argv[5] if len(sys.argv) > 5 else "30000"
    js = JS.format(slug=slug, video=json.dumps(video), title=json.dumps(title),
                   desc=json.dumps(desc), wait=wait)
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=300)
    print(r.stdout[-600:], r.stderr[-400:])

if __name__ == "__main__":
    main()
