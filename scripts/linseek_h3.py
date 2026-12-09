#!/usr/bin/env python3
"""LinSeek AI · MiniMax H3 REST 客户端（2026-12-09）。

只用标准库（urllib）+ 系统 curl 上传 multipart，不装依赖。

密钥来源（按优先级）：
  1. 环境变量 LINSEEK_API_KEY
  2. macOS 钥匙串：security find-generic-password -a linseek -s linseek-api-key -w
密钥不落盘、不进 git。

用法：
  python3 scripts/linseek_h3.py whoami
  python3 scripts/linseek_h3.py billing
  python3 scripts/linseek_h3.py upload --file a.png [--kind image] [--profile h3]
  python3 scripts/linseek_h3.py quote  --payload p.json
  python3 scripts/linseek_h3.py submit --payload p.json            # 按量：先 quote 再带 max_cost_mu
  python3 scripts/linseek_h3.py submit --payload p.json --monthly entry|main|bulk
  python3 scripts/linseek_h3.py poll   --id req_xxx --out out.mp4 [--timeout 1800]
  python3 scripts/linseek_h3.py run    --payload p.json --out out.mp4 [--monthly entry]

payload.json 形如：{"input": {...}} 或直接 {...input 字段...}
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE = "https://www.linseekai.com/v1"

# macOS 上 python.org 版 Python 没有证书链，指向系统证书库（否则 SSLCertVerificationError）
if not os.environ.get("SSL_CERT_FILE") and os.path.exists("/etc/ssl/cert.pem"):
    os.environ["SSL_CERT_FILE"] = "/etc/ssl/cert.pem"
KEYCHAIN = ["security", "find-generic-password", "-a", "linseek", "-s", "linseek-api-key", "-w"]


def get_key():
    key = os.environ.get("LINSEEK_API_KEY", "").strip()
    if key:
        return key
    try:
        out = subprocess.run(KEYCHAIN, capture_output=True, text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.strip()
    except Exception:
        pass
    sys.exit("找不到密钥：设 LINSEEK_API_KEY，或写进钥匙串 "
             "security add-generic-password -a linseek -s linseek-api-key -w '<key>'")


def api(method, path, key, body=None, headers=None, raw=False):
    url = BASE + path if path.startswith("/") else path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + key)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            payload = r.read()
            return r.status, (payload if raw else json.loads(payload or b"{}"))
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")
        try:
            detail = json.loads(txt)
        except Exception:
            detail = txt
        return e.code, detail


def must(ok, what, res):
    status, data = res
    if status not in ok:
        sys.exit("%s 失败 HTTP %s: %s" % (what, status, json.dumps(data, ensure_ascii=False)[:800]))
    return data


def load_payload(path):
    d = json.load(open(path, encoding="utf-8"))
    return d["input"] if "input" in d else d


def cmd_upload(a, key):
    profile = a.profile
    url = "%s/assets?kind=%s&profile=%s" % (BASE, a.kind, profile)
    out = subprocess.run(
        ["curl", "-sS", "--fail-with-body", "-X", "POST", url,
         "-H", "Authorization: Bearer " + key,
         "-F", "file=@" + a.file],
        capture_output=True, text=True, timeout=300)
    if out.returncode != 0:
        sys.exit("上传失败: %s %s" % (out.stderr[:500], out.stdout[:500]))
    d = json.loads(out.stdout)
    asset = d.get("asset", d)
    print(json.dumps({"ok": True, "id": asset.get("id"), "kind": asset.get("kind"),
                      "status": asset.get("status"), "file_url": asset.get("file_url")},
                     ensure_ascii=False))
    return asset.get("id")


def quote(key, payload):
    return must((200,), "quote", api("POST", "/billing/quote", key,
                                     {"model_id": "minimax-h3", "input": payload}))


def cmd_quote(a, key):
    print(json.dumps(quote(key, load_payload(a.payload)), ensure_ascii=False, indent=1))


def submit(key, payload, monthly=None, idem=None):
    headers = {"Idempotency-Key": idem or ("dsh-linseek-" + str(int(time.time() * 1000)))}
    body = {"input": payload}
    if monthly:
        body["billing_mode"] = "monthly"
        body["monthly_plan_id"] = monthly
    else:
        q = quote(key, payload)
        qd = q.get("quote", q)
        mu = qd.get("upper_bound_mu")
        if mu is None:
            sys.exit("报价里没有 upper_bound_mu: %s" % json.dumps(q, ensure_ascii=False)[:500])
        body["max_cost_mu"] = mu
        body["cost_currency"] = qd.get("currency") or "USD"
        sys.stderr.write("quote: %s %s\n" % (mu, body["cost_currency"]))
    return must((200, 201, 202), "submit", api("POST", "/queue/minimax-h3", key, body, headers))


def cmd_submit(a, key):
    d = submit(key, load_payload(a.payload), a.monthly)
    print(json.dumps(d, ensure_ascii=False, indent=1))


def request_status(key, rid):
    """GET /v1/requests/{id} 返回 {"request": {...}}，统一摊平成 request 本体。"""
    data = must((200,), "poll", api("GET", "/requests/" + rid, key))
    return data.get("request", data)


def download(key, rel_url, out):
    url = rel_url if rel_url.startswith("http") else "https://www.linseekai.com" + rel_url
    req = urllib.request.Request(url)
    req.add_header("Authorization", "Bearer " + key)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tmp = out + ".part"
    with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    os.replace(tmp, out)
    return out


def wait(key, rid, out=None, timeout=2400, interval=5):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        d = request_status(key, rid)
        st = d.get("status")
        if st != last:
            sys.stderr.write("[%.0fs] %s\n" % (time.time() - t0, st))
            last = st
        if st == "SUCCEEDED":
            el = time.time() - t0
            outdoc = d.get("output") or {}
            url = outdoc.get("video_url") or (outdoc.get("files") or [{}])[0].get("url")
            res = {"ok": True, "request_id": rid, "elapsed_s": round(el, 1), "video_url": url,
                   "output": outdoc, "request": d}
            if out and url:
                download(key, url, out)
                res["saved"] = out
            return res
        if st in ("FAILED", "REJECTED", "CANCELLED"):
            return {"ok": False, "request_id": rid, "elapsed_s": round(time.time() - t0, 1),
                    "status": st, "error": d.get("error") or d.get("error_code"),
                    "request": d}
        time.sleep(interval)
    return {"ok": False, "request_id": rid, "status": "TIMEOUT", "elapsed_s": round(time.time() - t0, 1)}


def cmd_poll(a, key):
    print(json.dumps(wait(key, a.id, a.out, a.timeout), ensure_ascii=False, indent=1))


def cmd_run(a, key):
    payload = load_payload(a.payload)
    d = submit(key, payload, a.monthly)
    rid = d.get("request_id") or d.get("request", {}).get("id")
    if not rid:
        sys.exit("提交没拿到 request_id: %s" % json.dumps(d, ensure_ascii=False)[:500])
    sys.stderr.write("submitted %s status=%s\n" % (rid, d.get("status")))
    print(json.dumps(wait(key, rid, a.out, a.timeout), ensure_ascii=False, indent=1))


def cmd_batch(a, key):
    """并发提交多个 payload（按量最多 8 个在途），各自轮询下载，最后写 report.json。"""
    from concurrent.futures import ThreadPoolExecutor, as_completed

    files = [f.strip() for f in a.payloads.split(",") if f.strip()]
    outdir = a.outdir
    os.makedirs(outdir, exist_ok=True)

    def work(path):
        name = os.path.splitext(os.path.basename(path))[0]
        t0 = time.time()
        try:
            payload = load_payload(path)
            d = submit(key, payload, a.monthly, idem="dsh-%s-%d" % (name, t0))
            rid = d.get("request_id") or (d.get("request") or {}).get("id")
            if not rid:
                return {"ok": False, "name": name, "error": "no request_id: " + json.dumps(d, ensure_ascii=False)[:300]}
            sub_s = round(time.time() - t0, 1)
            res = wait(key, rid, os.path.join(outdir, name + ".mp4"), a.timeout)
            res.update({"name": name, "request_id": rid, "submit_s": sub_s,
                        "resolution": payload.get("resolution"), "duration": payload.get("duration"),
                        "mode": payload.get("mode")})
            return res
        except SystemExit as e:
            return {"ok": False, "name": name, "error": str(e)}

    results = []
    with ThreadPoolExecutor(max_workers=max(1, min(a.concurrency, len(files) or 1))) as ex:
        futs = [ex.submit(work, f) for f in files]
        for fut in as_completed(futs):
            r = fut.result()
            results.append(r)
            sys.stderr.write("[done] %s ok=%s %ss\n" % (r.get("name"), r.get("ok"), r.get("elapsed_s")))

    report = {"generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "monthly": a.monthly,
              "outdir": outdir, "results": results}
    rp = os.path.join(outdir, "report.json")
    json.dump(report, open(rp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(report, ensure_ascii=False, indent=1))



def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("whoami"); s.set_defaults(fn=lambda a, k: print(
        json.dumps(must((200,), "whoami", api("GET", "/whoami", k)), ensure_ascii=False, indent=1)))
    s = sub.add_parser("billing"); s.set_defaults(fn=lambda a, k: print(
        json.dumps(must((200,), "billing", api("GET", "/billing", k)), ensure_ascii=False, indent=1)))

    s = sub.add_parser("upload"); s.add_argument("--file", required=True)
    s.add_argument("--kind", default="image", choices=["image", "video", "audio"])
    s.add_argument("--profile", default="h3", choices=["h3", "general"])
    s.set_defaults(fn=cmd_upload)

    s = sub.add_parser("quote"); s.add_argument("--payload", required=True); s.set_defaults(fn=cmd_quote)
    s = sub.add_parser("submit"); s.add_argument("--payload", required=True)
    s.add_argument("--monthly", default=None, choices=[None, "entry", "main", "bulk"]); s.set_defaults(fn=cmd_submit)
    s = sub.add_parser("poll"); s.add_argument("--id", required=True); s.add_argument("--out", default=None)
    s.add_argument("--timeout", type=int, default=2400); s.set_defaults(fn=cmd_poll)
    s = sub.add_parser("run"); s.add_argument("--payload", required=True); s.add_argument("--out", default=None)
    s.add_argument("--monthly", default=None, choices=[None, "entry", "main", "bulk"])
    s.add_argument("--timeout", type=int, default=2400); s.set_defaults(fn=cmd_run)

    s = sub.add_parser("batch"); s.add_argument("--payloads", required=True, help="逗号分隔的 payload 文件")
    s.add_argument("--outdir", required=True)
    s.add_argument("--monthly", default=None, choices=[None, "entry", "main", "bulk"])
    s.add_argument("--concurrency", type=int, default=3)
    s.add_argument("--timeout", type=int, default=2400); s.set_defaults(fn=cmd_batch)

    a = p.parse_args()
    a.fn(a, get_key())


if __name__ == "__main__":
    main()
