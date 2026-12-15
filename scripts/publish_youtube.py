#!/usr/bin/env python3
"""YouTube 上传（走 sau CLI，唯一上传工具；采集 token 只有 readonly，不能上传）。

2026-12-15 主管：原 `publish_platform.py yt` 指向 `yt_publish.js`（不存在）→ yt 路径断裂。
本脚本是 yt 的**唯一实现**：调 `~/sau/.venv/bin/sau youtube upload-video`。

前置：`sau youtube check --account creator` 必须 valid（浏览器登一次，需 Owner/IT）。
未登录时本脚本返回 `YT_LOGIN_REQUIRED`（不尝试登录、不扫码）。

用法：
  python3 scripts/publish_youtube.py --file xx.mp4 --title "..." --desc "..." [--tags a,b] [--visibility public]
  python3 scripts/publish_youtube.py --check      # 只看登录状态
"""
import argparse
import json
import os
import shutil
import subprocess
import sys

SAU = os.path.expanduser("~/sau/.venv/bin/sau")
ACCOUNT = "creator"


def sau(*args, timeout=600):
    if not os.path.exists(SAU):
        return 127, "SAU_NOT_FOUND"
    r = subprocess.run([SAU, *args], capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + "\n" + (r.stderr or "")


def login_state():
    rc, out = sau("youtube", "check", "--account", ACCOUNT, timeout=180)
    txt = out.strip()
    valid = ("valid" in txt.lower()) and ("invalid" not in txt.lower())
    return valid, txt[-200:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--title")
    ap.add_argument("--desc", default="")
    ap.add_argument("--tags", default="")
    ap.add_argument("--visibility", default="public", choices=["public", "unlisted", "private"])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    valid, st = login_state()
    if a.check:
        print(json.dumps({"ok": valid, "account": ACCOUNT, "state": st}, ensure_ascii=False))
        return 0 if valid else 2
    if not valid:
        print(json.dumps({"ok": False, "error": "YT_LOGIN_REQUIRED",
                          "detail": f"sau youtube check = {st}；需在浏览器登录一次（Owner/IT）"},
                         ensure_ascii=False))
        return 2
    for k in ("file", "title"):
        if not getattr(a, k):
            print(json.dumps({"ok": False, "error": f"MISSING_{k.upper()}"}, ensure_ascii=False))
            return 1
    if len(a.title) > 100:
        print(json.dumps({"ok": False, "error": "TITLE_TOO_LONG >100"}, ensure_ascii=False))
        return 1
    args = ["youtube", "upload-video", "--account", ACCOUNT, "--file", a.file,
            "--title", a.title, "--desc", a.desc, "--visibility", a.visibility]
    if a.tags:
        args += ["--tags", a.tags]
    rc, out = sau(*args, timeout=3600)
    ok = rc == 0
    print(json.dumps({"ok": ok, "rc": rc, "tail": out[-400:]}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
