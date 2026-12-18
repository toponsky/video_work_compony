#!/usr/bin/env python3
"""发飞书（经 dsh-im 投递接口）。假期期间鸣总只看飞书不看邮件。

用法：
  python3 scripts/notify_im.py --subject "标题" --body "正文"
  python3 scripts/notify_im.py --subject "x" --body-file /tmp/a.md
配置来源（按顺序）：state/im-channel.json → xhs-flow/config.json 的 notify.dsh_im
"""
import argparse, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL = os.path.join(ROOT, "state", "im-channel.json")
XHS = os.path.expanduser("~/Documents/deepseek-harness/default-workspace/xhs-flow/config.json")

def load():
    for p in (LOCAL, XHS):
        if not os.path.exists(p): continue
        try: d = json.load(open(p, encoding="utf-8"))
        except Exception: continue
        im = (d.get("notify", {}) or {}).get("dsh_im", d) if p != LOCAL else d
        ep = (im.get("endpoint") or "").rstrip("/")
        ch = im.get("channels") or ([{"bot_id": im["bot_id"], "targets": im.get("targets", [])}] if im.get("bot_id") else [])
        pairs = [(c["bot_id"], t) for c in ch for t in (c.get("targets") or []) if c.get("bot_id") and t]
        if ep and pairs: return ep, pairs, p
    return None, [], None

def send(subject, body):
    ep, pairs, src = load()
    if not ep:
        print("NO_IM_CONFIG 找不到 dsh-im 配置"); return False
    text = f"**【{subject}】**\n\n{body}"
    ok = False
    for bot, t in pairs:
        payload = {"botId": bot, "targetId": t, "text": text, "format": "markdown"}
        try:
            req = urllib.request.Request(ep + "/api/dsh-im/delivery/messages",
                                         data=json.dumps(payload, ensure_ascii=False).encode(),
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=45) as r:
                j = json.loads(r.read().decode() or "{}")
            print(f"IM {t}: {json.dumps(j, ensure_ascii=False)[:160]}")
            ok = ok or j.get("sent") is True
        except Exception as e:
            print(f"IM {t} 失败: {str(e)[:140]}")
    return ok

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True)
    ap.add_argument("--body"); ap.add_argument("--body-file")
    a = ap.parse_args()
    body = a.body or (open(a.body_file, encoding="utf-8").read() if a.body_file else "")
    sys.exit(0 if send(a.subject, body) else 1)
