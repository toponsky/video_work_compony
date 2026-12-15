#!/usr/bin/env python3
"""LinSeek 站外 GPT Image 出图（公司所有图片的唯一入口）。

用法：
  python3 scripts/linseek_image.py --prompt-file p.txt --out out.png
  python3 scripts/linseek_image.py --prompt "..." --out out.png --size 1024x1536 --n 2
  python3 scripts/linseek_image.py --prompt "..." --out out.png --model gpt-image-2.6-sunburst
  python3 scripts/linseek_image.py --prompt "..." --out out.png --ref ref.png   # 图生图/编辑

规格：
  base  https://linseekai.com/external/openai/v1
  key   钥匙串 linseek-ext-key（站外，只出图；站内 key 只走 H3 视频）
  模型  gpt-image-2.6-sunburst（默认）；可选 gpt-image-2 / 2.5-flare / 2.5-sunburst / 2.6-flare
  成本  ≈ $0.044/张（1024×1536 实测余额差），脚本会记 state/linseek-cost.json
"""
import argparse, base64, json, os, ssl, subprocess, sys, time, urllib.request, datetime

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE   # 该站证书链不全，与 curl -k 等价

BASE = "https://linseekai.com/external/openai/v1"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COST = os.path.join(ROOT, "state", "linseek-cost.json")
DEFAULT_MODEL = "gpt-image-2.6-sunburst"

def get_key():
    k = os.environ.get("LINSEEK_EXT_KEY", "").strip()
    if k: return k
    try:
        return subprocess.check_output(["security", "find-generic-password", "-s", "linseek-ext-key", "-w"],
                                       text=True).strip()
    except Exception:
        sys.exit("找不到站外 key：设 LINSEEK_EXT_KEY 或写进钥匙串 linseek-ext-key")

def wallet_usd(key):
    try:
        req = urllib.request.Request("https://www.linseekai.com/v1/billing", headers={"Authorization": f"Bearer {key}"})
        d = json.load(urllib.request.urlopen(req, timeout=20, context=CTX))
        return float(d.get("wallet", {}).get("available_usd") or 0)
    except Exception:
        return None

UNIT_USD = 0.0444   # 1024×1536 实测单价（2026-12-09）；并发时钱包差会被别的调用干扰，按张数折算更稳

def log_cost(n, before, after, status="success", error="", model="", prompt_hash=""):
    """记一笔出图成本。**失败/重试也记（images=0）**——2026-12-15 CFO：请求被扣费但返回错误时，账不能没有。

    口径不变：**钱包差为准**（spent_usd 来自钱包 before-after）；逐笔只是明细。
    """
    import fcntl
    rec = {"at": datetime.datetime.now().isoformat(timespec="seconds"), "images": n,
           "status": status, "error": (error or "")[:160], "model": model, "prompt_hash": prompt_hash,
           "wallet_before": before, "wallet_after": after,
           "unit_usd": UNIT_USD, "spent_fixed_usd": round(UNIT_USD * int(n or 1), 6)}
    if before is not None and after is not None:
        rec["spent_usd"] = round(before - after, 6)
    # 并发写保护（2026-12-13 财务要求）：读-改-写全程持文件锁，避免多进程丢记录
    os.makedirs(os.path.dirname(COST), exist_ok=True)
    lock_path = COST + ".lock"
    with open(lock_path, "w") as lockf:
        try: fcntl.flock(lockf, fcntl.LOCK_EX)
        except Exception: pass
        hist = []
        if os.path.exists(COST):
            try: hist = json.load(open(COST, encoding="utf-8"))
            except Exception: hist = []
        hist.append(rec)
        tmp = COST + ".tmp"
        json.dump(hist[-500:], open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, COST)
        try: fcntl.flock(lockf, fcntl.LOCK_UN)
        except Exception: pass
    if rec.get("spent_usd") is not None:
        print(f"成本：{n} 张 ${rec['spent_usd']:.4f}（余额 {before:.4f} → {after:.4f}）")

def gen(prompt, out, size="1024x1536", n=1, model=DEFAULT_MODEL, ref=None, timeout=300):
    key = get_key()
    w0 = wallet_usd(key)
    if ref:
        # 图生图/编辑：OpenAI 兼容 /images/edits（multipart）
        b = "----dsh" + str(int(time.time()))
        fields = {"model": model, "prompt": prompt, "size": size, "n": str(n)}
        body = b""
        for k, v in fields.items():
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        body += (f'--{b}\r\nContent-Disposition: form-data; name="image"; filename="{os.path.basename(ref)}"\r\n'
                 f'Content-Type: image/png\r\n\r\n').encode() + open(ref, "rb").read() + b"\r\n"
        body += f"--{b}--\r\n".encode()
        url = BASE + "/images/edits"
        req = urllib.request.Request(url, data=body, headers={
            "Authorization": f"Bearer {key}", "Content-Type": f"multipart/form-data; boundary={b}"})
    else:
        payload = json.dumps({"model": model, "prompt": prompt, "n": n, "size": size}).encode()
        req = urllib.request.Request(BASE + "/images/generations", data=payload, headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    t0 = time.time()
    import hashlib as _hl
    _ph = _hl.sha256((prompt or "").encode("utf-8", errors="ignore")).hexdigest()[:16]
    # 请求前先落一笔 attempt（2026-12-15 CFO：扣费但返回错误 → 账不能没有）
    log_cost(0, w0, None, status="attempt", model=model, prompt_hash=_ph)
    try:
        res = json.load(urllib.request.urlopen(req, timeout=timeout, context=CTX))
    except urllib.error.HTTPError as e:
        _w1 = wallet_usd(get_key())
        log_cost(0, w0, _w1, status="error", error=f"HTTP {e.code}", model=model, prompt_hash=_ph)
        sys.exit(f"HTTP {e.code}: {e.read()[:300].decode(errors='ignore')}")
    except Exception as e:
        _w1 = wallet_usd(get_key())
        log_cost(0, w0, _w1, status="error", error=str(e)[:140], model=model, prompt_hash=_ph)
        raise
    imgs = res.get("data") or []
    if not imgs:
        _w1 = wallet_usd(get_key())
        log_cost(0, w0, _w1, status="error", error=f"NO_IMAGE {str(res)[:80]}", model=model, prompt_hash=_ph)
        sys.exit(f"无图返回：{str(res)[:300]}")
    outs = []
    for i, item in enumerate(imgs):
        p = out if len(imgs) == 1 else out.replace(".png", f"-{i+1}.png").replace(".jpg", f"-{i+1}.jpg")
        if item.get("b64_json"):
            open(p, "wb").write(base64.b64decode(item["b64_json"]))
        elif item.get("url"):
            open(p, "wb").write(urllib.request.urlopen(item["url"], timeout=120, context=CTX).read())
        else:
            sys.exit(f"未知返回结构：{list(item)}")
        outs.append(p)
    w1 = wallet_usd(get_key())
    log_cost(len(imgs), w0, w1, status="success", model=model, prompt_hash=_ph)
    print(f"完成 {len(outs)} 张 / {time.time()-t0:.1f}s / 模型 {model}")
    for p in outs: print(" →", p)
    return outs

def main():
    # 硬闸（Owner D-20261210-03）：充值到账前冻结新出图，只用已有静帧
    flag = os.path.join(ROOT, "state", "linseek-stop.flag")
    if os.path.exists(flag) and os.environ.get("LINSEEK_FORCE", "0") != "1":
        sys.exit("LINSEEK_FROZEN：state/linseek-stop.flag 存在，出图已冻结（Owner D-20261210-03）。"
                 "到账后由 IT 删 flag；仅调试可用 LINSEEK_FORCE=1 绕过")
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt"); ap.add_argument("--prompt-file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default="1024x1536")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--ref", help="参考图（走 /images/edits）")
    ap.add_argument("--crop", help="出图后等比放大再 center-crop 到 WxH，如 864x1536（LinSeek 无 9:16）")
    a = ap.parse_args()
    prompt = a.prompt or (open(a.prompt_file, encoding="utf-8").read().strip() if a.prompt_file else None)
    if not prompt: sys.exit("缺 --prompt 或 --prompt-file")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    gen(prompt, a.out, a.size, a.n, a.model, a.ref)
    if a.crop:
        w, h = a.crop.lower().split("x")
        raw = a.out + ".raw.png"
        os.replace(a.out, raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-vf",
                        f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}", a.out], check=True)
        os.remove(raw)
        print(f"crop → {a.crop}")

if __name__ == "__main__":
    main()
