#!/usr/bin/env python3
"""生产取资产：只读中台「Asset 审查」里 Owner 的选择。
用法：
  python3 scripts/asset_pick.py --line popo --need characters/mother,scenes/living-room-v2
  → 全部已选：输出 JSON 映射，exit 0
  → 有缺失：POST 建 request + 发邮件（带选择页链接），exit 3（生产必须停）
"""
import argparse, json, os, subprocess, sys, urllib.request

API = "http://192.168.178.132:8080"
PAGE = f"{API}/assets"

def get(path):
    with urllib.request.urlopen(API + path, timeout=15) as r:
        return json.load(r)

def post(path, body):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)

def mail(subject, body):
    try:
        subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "scripts", "notify_email.py"), "--subject", "【视频翻拍公司】" + subject, "--body", body],
                       timeout=120)
    except Exception as e:
        print("邮件失败:", str(e)[:80], file=sys.stderr)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--line", required=True)
    ap.add_argument("--need", default="", help="逗号分隔的 category/slug")
    a = ap.parse_args()
    sel = get(f"/api/assets/selected/{a.line}")
    need = [s.strip() for s in a.need.split(",") if s.strip()]
    missing = [n for n in need if n not in sel]
    if missing:
        for n in missing:
            cat, slug = (n.split("/", 1) + [""])[:2]
            try: post("/api/assets/request", {"line": a.line, "category": cat, "slug": slug, "note": "生产需要，尚未选定"})
            except Exception as e: print("request 失败", str(e)[:60], file=sys.stderr)
        body = (f"故事线「{a.line}」缺 {len(missing)} 个资产，生产已停：\n\n" +
                "\n".join("  - " + m for m in missing) +
                f"\n\n去这里选：{PAGE}\n（选完直接重跑生产即可，选择立即生效）")
        mail("资产未选定，生产已停", body)
        print(json.dumps({"blocked": True, "line": a.line, "missing": missing, "page": PAGE}, ensure_ascii=False))
        sys.exit(3)
    print(json.dumps({"blocked": False, "line": a.line, "assets": sel}, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
