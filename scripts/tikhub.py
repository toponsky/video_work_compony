#!/usr/bin/env python3
"""TikHub API 客户端（走 curl，绕开 Cloudflare 对 Python urllib 的 TLS 指纹拦截）。
用法：
  python3 scripts/tikhub.py check                 # 连通性（无需 token）
  python3 scripts/tikhub.py me                    # 账号信息/余额
  python3 scripts/tikhub.py call /api/v1/xxx?a=b  # 任意端点
Token 来源：--token / 环境变量 TIKHUB_TOKEN / ~/.dsh/.credentials.yaml 的 refs.TIKHUB_TOKEN
"""
import argparse, json, os, subprocess, sys

BASE="https://api.tikhub.io"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

def load_token(cli=None):
    if cli: return cli.strip()
    if os.environ.get("TIKHUB_TOKEN"): return os.environ["TIKHUB_TOKEN"].strip()
    p=os.path.expanduser("~/.dsh/.credentials.yaml")
    if os.path.exists(p):
        try:
            import yaml
            d=yaml.safe_load(open(p)) or {}
            v=(d.get("refs") or {}).get("TIKHUB_TOKEN")
            if isinstance(v,str) and v.strip(): return v.strip()
        except Exception: pass
    return None

def curl(url, token=None, timeout=45):
    cmd=["curl","-sS","-m",str(timeout),"-A",UA,"-H","Accept: application/json","-w","\n%{http_code}"]
    if token: cmd+=["-H",f"Authorization: Bearer {token}"]
    cmd.append(url)
    r=subprocess.run(cmd,capture_output=True,text=True)
    out=(r.stdout or "")
    body, _, code = out.rpartition("\n")
    return code.strip(), body

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("action",choices=["check","me","call"])
    ap.add_argument("path",nargs="?"); ap.add_argument("--token"); a=ap.parse_args()
    token=load_token(a.token)

    if a.action=="check":
        code,body=curl(BASE+"/api/v1/health/check"); print(code, body[:200]); return
    if not token:
        print("没有 token：用 --token 或设置 TIKHUB_TOKEN（或写进 ~/.dsh/.credentials.yaml 的 refs）"); sys.exit(1)
    if a.action=="me":
        code,body=curl(BASE+"/api/v1/tikhub/user/get_user_info",token)
    else:
        if not a.path: sys.exit("需要端点路径，例如 /api/v1/xiaohongshu/web_v3/fetch_note_detail?note_id=xxx")
        url=a.path if a.path.startswith("http") else BASE+a.path
        code,body=curl(url,token)
    print("HTTP",code)
    try:
        print(json.dumps(json.loads(body),ensure_ascii=False,indent=1)[:4000])
    except Exception:
        print(body[:800])

if __name__=="__main__": main()
