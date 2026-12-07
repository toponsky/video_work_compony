#!/usr/bin/env python3
"""打开视频号登录页并截图二维码，供人工扫码。"""
import subprocess, datetime, os

JS = '''let task;
try { task = await taskSpace("sph-publish-Profile2"); }
catch (e) { task = await taskSpace("sph-publish-Profile2", { profileId: "Profile 2" }); }
const p = task.page("p1");
await p.goto("https://channels.weixin.qq.com/platform").catch(()=>{});
await p.waitForTimeout(7000);
await p.screenshot({ path: "/Users/yimingliu/视频翻拍公司/content/sph-qr.png" });
console.log("QR_SHOT");
'''
r = subprocess.run(["ego-browser","nodejs"], input=JS, capture_output=True, text=True, timeout=180)
print(("QR_SHOT" in (r.stdout or "")) and "二维码已截图：content/sph-qr.png" or "失败")
