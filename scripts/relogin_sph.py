#!/usr/bin/env python3
"""打开视频号登录页 → 截二维码 → 裁成可直接扫码的正方形图（供人工扫码）。

背景（2026-12-09 更新）：
- 「sph-publish-Profile2」空间现在绑在 Default（亲子视频）profile 上，那边没有视频号会话，
  必须按 profile 名字解析到 Profile 2「视频翻拍公司」再开空间，否则永远落在登录页。
- 登录页的二维码在 open.weixin.qq.com 的 iframe 里，首次加载经常显示「加载失败，点击重试」，
  需要点一次重试并等 8s 左右才会出码，所以脚本里带重试逻辑。
- 直接截全页给模型看太浪费，这里按像素亮块定位二维码并裁成正方形，边长放大 3 倍。

用法：
    python3 scripts/relogin_sph.py            # 截二维码到 content/sph-qr.png
    python3 scripts/relogin_sph.py --fresh    # 重新加载登录页（二维码已过期时用）

输出：content/sph-qr.png（正方向、带白边、可直接扫），最后一行打印路径。
注意：脚本会把二维码留在 ego lite 窗口里，不要在用户扫码前关掉这个页面。
"""
import argparse, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PNG = os.path.join(ROOT, "content", "sph-qr.png")
RAW_PNG = "/tmp/sph-login-raw.png"
SPACE = "sph-login-qr"

JS_TMPL = '''const SPACE = %(space)s;
let task = null;
try {
  const spaces = await listTaskSpaces();
  const found = spaces.find((s) => s.name === SPACE);
  if (found) task = await taskSpace(found.id);
} catch (e) {}
if (!task) task = await taskSpace(SPACE, { profileId: "Profile 2" });
const p = (await task.pages())[0] ?? (await task.newPage());
await p.goto("https://channels.weixin.qq.com/login.html?t=" + Date.now(),
             { waitUntil: "load", timeout: 60000 }).catch(() => {});
await p.waitForTimeout(4000);
let clicked = false;
try {
  clicked = await p.evaluate(() => {
    const el = document.querySelector("p.refresh-tip, .refresh-tip");
    if (el) { el.click(); return true; }
    return false;
  });
} catch (e) {}
if (clicked) await p.waitForTimeout(8000);
await p.waitForTimeout(1500);
console.log("URL:" + (await p.url()));
await p.screenshot({ path: %(raw)s });
console.log("SHOT_OK");
'''


def shot(fresh):
    js = JS_TMPL % {"space": '"%s"' % SPACE, "raw": '"%s"' % RAW_PNG}
    if os.path.exists(RAW_PNG) and not fresh:
        pass  # 仍然重拍：二维码会过期，默认每次都重新加载
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=240)
    out = (r.stdout or "") + (r.stderr or "")
    url = next((l[4:] for l in out.splitlines() if l.startswith("URL:")), "")
    if "SHOT_OK" not in out:
        print("ERROR ego 截图失败：", out[-300:])
        sys.exit(1)
    if "login" not in url:
        print("NOTE 当前不在登录页（可能已登录）：", url)
    return url


def _clusters(idx):
    """把连续的下标切成若干簇，返回 (start, end, 长度)。"""
    out, start, prev = [], None, None
    for i in idx:
        if start is None:
            start = prev = i
        elif i - prev <= 3:
            prev = i
        else:
            out.append((start, prev))
            start = prev = i
    if start is not None:
        out.append((start, prev))
    return [(s, e, e - s + 1) for s, e in out]


def crop_qr():
    from PIL import Image
    im = Image.open(RAW_PNG).convert("RGB")
    W, H = im.size
    px = im.load()
    # 二维码在右侧登录卡片里：只扫右半屏、中部纵向，避免页面底部白色区块干扰。
    # 亮块用行/列投影找，再按「连续簇」取最大的一块——页面右边缘、登录卡片边上的
    # 零散亮像素会污染整幅图的 bbox，之前因此把整屏下半截当成二维码裁出来。
    x0, y0, x1, y1 = int(W * 0.55), int(H * 0.2), int(W * 0.97), int(H * 0.8)
    sx, sy = max(1, (x1 - x0) // 400), max(1, (y1 - y0) // 400)
    row_hits, col_hits = [], []
    for y in range(y0, y1):
        c = sum(1 for x in range(x0, x1, sx) if min(px[x, y]) > 190)
        if c > 15:
            row_hits.append(y)
    for x in range(x0, x1):
        c = sum(1 for y in range(y0, y1, sy) if min(px[x, y]) > 190)
        if c > 15 and c < 0.6 * ((y1 - y0) // sy):  # 排除整列全亮的页面边缘
            col_hits.append(x)
    yr = max(_clusters(row_hits), key=lambda t: t[2], default=None)
    xr = max(_clusters(col_hits), key=lambda t: t[2], default=None)
    if not yr or not xr or yr[2] < 60 or xr[2] < 60:
        print("ERROR 没找到二维码白块（可能还在「加载失败」，或已登录）")
        sys.exit(2)
    y_lo, y_hi = yr[0], yr[1]
    x_lo, x_hi = xr[0], xr[1]
    pad = max(12, (x_hi - x_lo) // 10)
    box = (max(0, x_lo - pad), max(0, y_lo - pad),
           min(W, x_hi + pad), min(H, y_hi + pad))
    qr = im.crop(box)
    qr = qr.resize((qr.width * 3, qr.height * 3), Image.NEAREST)
    os.makedirs(os.path.dirname(OUT_PNG), exist_ok=True)
    qr.save(OUT_PNG)
    print("二维码已截图并裁剪：%s (%dx%d)" % (OUT_PNG, qr.width, qr.height))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", action="store_true", help="强制重新加载登录页（二维码过期时用）")
    a = ap.parse_args()
    url = shot(a.fresh)
    if "login" not in url:
        print("已登录，不需要扫码：", url)
        return 0
    crop_qr()
    # 二维码已落盘成 PNG，ego 窗口不需要留（2026-12-12 CFO：不留 tab）
    try:
        close_js = 'await completeTaskSpace("%s", { keep: false }).catch(()=>{})' % SPACE
        subprocess.run(["ego-browser", "nodejs"], input=close_js, capture_output=True, text=True, timeout=60)
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
