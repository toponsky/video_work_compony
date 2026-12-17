#!/usr/bin/env python3
"""从已打开的 sph-login-qr 空间（Profile 2）提取登录二维码图片（不依赖截图）。

背景（2026-12-17 06:xx）：视频号登录页的 Page.captureScreenshot 报 PageUnresponsiveError
（登录页不渲染帧），但 iframe 内的 QR <img> 正常存在（js_qrcode_img）。
本脚本：重载 login 页 → 轮询 iframe img.src（https://open.weixin.qq.com/connect/qrcode/<uuid>，
通常 1–2 分钟出现）→ 直接 HTTP 下载 → 裁成 567×567 白底 → 写 content/sph-qr.png。
用法：python3 scripts/sph_qr_extract.py [--no-reload] [--out PATH]
"""
import argparse, hashlib, os, re, ssl, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "content", "sph-qr.png")
SPACE = "sph-login-qr"

JS = r'''
(async()=>{
  const t = await useTaskSpace("%(space)s");
  const p = (await t.pages())[0];
  %(reload)s
  let found = "";
  for (let i=0; i<22; i++) {
    await p.waitForTimeout(5000);
    try {
      const ft = await p.cdp("Page.getFrameTree", {});
      for (const c of (ft.frameTree.childFrames||[])) {
        try {
          const w = await p.cdp("Page.createIsolatedWorld", {frameId:c.frame.id, worldName:"qrx"+i, grantUniveralAccess:true});
          const r = await p.cdp("Runtime.evaluate", {contextId:w.executionContextId, returnByValue:true, expression:"(()=>{const im=[...document.querySelectorAll('img')].map(i=>i.src||'').find(s=>s.includes('/connect/qrcode/')); return im||'';})()"});
          if (r.result && r.result.value) { found = r.result.value; break; }
        } catch(e) {}
      }
    } catch(e) {}
    if (found) break;
  }
  console.log("QR_SRC:"+found);
  console.log("URL:"+await p.url());
})().catch(e=>console.log("ERR:"+String(e)));
'''

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-reload", action="store_true")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    reload_js = "" if a.no_reload else 'await p.goto("https://channels.weixin.qq.com/login.html?t="+Date.now(),{waitUntil:"load",timeout:60000}).catch(e=>{});'
    js = JS % {"space": SPACE, "reload": reload_js}
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    m = re.search(r"QR_SRC:(https://open\.weixin\.qq\.com/connect/qrcode/[^\s]+)", out)
    if not m:
        print("EXTRACT_FAIL", out[-400:])
        return 1
    src = m.group(1)
    print("QR_SRC", src)
    ctx = ssl._create_unverified_context()
    req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
    data = urllib.request.urlopen(req, timeout=20, context=ctx).read()
    open("/tmp/qr_direct.png", "wb").write(data)
    from PIL import Image
    import numpy as np
    im = Image.open("/tmp/qr_direct.png").convert("L")
    arr = np.array(im)
    ys, xs = np.where(arr < 100)
    if len(xs) == 0:
        print("EXTRACT_FAIL no dark pixels"); return 1
    crop = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    side = max(crop.size); target = 470; sc = target / side
    crop = crop.resize((max(1, int(crop.size[0] * sc)), max(1, int(crop.size[1] * sc))), Image.LANCZOS)
    canvas = Image.new("L", (567, 567), 255)
    canvas.paste(crop, ((567 - crop.size[0]) // 2, (567 - crop.size[1]) // 2))
    canvas.convert("RGB").save(a.out, "PNG")
    sha = hashlib.sha256(open(a.out, "rb").read()).hexdigest()
    print("SAVED", a.out, os.path.getsize(a.out), "sha", sha[:24])
    return 0

if __name__ == "__main__":
    sys.exit(main())
