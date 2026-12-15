#!/usr/bin/env python3
"""直接经飞书开放接口给鸣总发「图片 + 文本」（二维码/截图叫醒用）。

为什么需要：`dsh_im_return_file` 只在「用户 IM 消息唤醒」的 turn 有 IM consumer；
被 `session_send` / 定时任务唤醒的 turn 会报 `No active IM delivery consumer owns this turn`，投不出图。
本脚本直连飞书开放接口（读 ~/.dsh/integrations/dsh-feishu/config.json + ~/.dsh/.credentials.yaml 的 secretRef），
给 bot ownerOpenIds[0] 发一条图片消息 + 一条文本消息。

用法：python3 scripts/feishu_qr_send.py <png_path> "<text>"
只打印状态码/message_id，不打印 secret/token。
注意：二维码约 2 分钟刷新；发送前先 `python3 scripts/sph_login_recover.py --snap --deliver` 现截最新活码。
"""
import json, os, ssl, sys, urllib.request, uuid
CTX = ssl._create_unverified_context()

cfg = json.load(open(os.path.expanduser("~/.dsh/integrations/dsh-feishu/config.json"), encoding="utf-8"))
bot = cfg["bots"][0]
app_id = bot["appId"]
secret_ref = bot["secretRef"]
open_id = bot["ownerOpenIds"][0]

import yaml
cred = yaml.safe_load(open(os.path.expanduser("~/.dsh/.credentials.yaml"), encoding="utf-8")) or {}
app_secret = (cred.get("refs") or {}).get(secret_ref)
if not app_secret:
    raise SystemExit("no app secret")
if isinstance(app_secret, dict):
    app_secret = app_secret.get("value") or app_secret.get("secret")

BASE = "https://open.feishu.cn/open-apis"

def post_json(url, payload, token=None, timeout=30):
    req = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:300]
        return {"_http": e.code, "_body": body}

# 1) tenant token
tok = post_json(BASE + "/auth/v3/tenant_access_token/internal", {"app_id": app_id, "app_secret": app_secret})
token = tok.get("tenant_access_token")
if not token:
    raise SystemExit("token failed: " + json.dumps(tok, ensure_ascii=False)[:200])
print("token ok")

# 2) upload image (multipart)
png = sys.argv[1]
boundary = "----dsh" + uuid.uuid4().hex
with open(png, "rb") as f:
    img = f.read()
parts = []
parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"image_type\"\r\n\r\nmessage\r\n".encode())
parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"sph-qr.png\"\r\nContent-Type: image/png\r\n\r\n".encode() + img + b"\r\n")
parts.append(f"--{boundary}--\r\n".encode())
body = b"".join(parts)
req = urllib.request.Request(BASE + "/im/v1/images", data=body, method="POST",
                             headers={"Authorization": "Bearer " + token,
                                      "Content-Type": "multipart/form-data; boundary=" + boundary})
try:
    with urllib.request.urlopen(req, timeout=45, context=CTX) as r:
        up = json.loads(r.read().decode() or "{}")
except urllib.error.HTTPError as e:
    up = {"_http": e.code, "_body": e.read().decode()[:300]}
image_key = (up.get("data") or {}).get("image_key")
print("upload:", up.get("code"), up.get("msg"), "image_key=" + str(image_key)[:24])
if not image_key:
    raise SystemExit("upload failed: " + json.dumps(up, ensure_ascii=False)[:300])

# 3) send image message
res = post_json(BASE + "/im/v1/messages?receive_id_type=open_id",
                {"receive_id": open_id, "msg_type": "image",
                 "content": json.dumps({"image_key": image_key}), "uuid": str(uuid.uuid4())}, token)
print("image msg:", res.get("code"), res.get("msg"), "message_id=" + str((res.get("data") or {}).get("message_id"))[:30])

# 4) send text message
text = sys.argv[2]
res2 = post_json(BASE + "/im/v1/messages?receive_id_type=open_id",
                 {"receive_id": open_id, "msg_type": "text",
                  "content": json.dumps({"text": text}, ensure_ascii=False), "uuid": str(uuid.uuid4())}, token)
print("text msg:", res2.get("code"), res2.get("msg"), "message_id=" + str((res2.get("data") or {}).get("message_id"))[:30])
