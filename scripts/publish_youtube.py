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
    ap.add_argument("--qc", default="", help="qc.json 路径（给了就做发布闸；默认 <file 同目录>/qc.json）")
    ap.add_argument("--force", action="store_true", help="跳过 QC 闸（需在 note 留痕；仅主管/CFO 批）")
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
    # 2026-12-15 值班：YouTube 侧无发布闸 → 加：qc.json 存在 / fails 空 / human_checked 非空 / sha 对得上
    if not a.force:
        import hashlib
        qp = a.qc or os.path.join(os.path.dirname(os.path.abspath(a.file)), "qc.json")
        try:
            q = json.load(open(qp, encoding="utf-8"))
        except Exception as e:
            print(json.dumps({"ok": False, "error": "YT_NO_QC", "detail": f"读不到 {qp}: {e}"}, ensure_ascii=False))
            return 3
        _problems = []
        if q.get("fails"):
            _problems.append(f"qc.fails={q['fails']}")
        if not q.get("human_checked"):
            _problems.append("human_checked 为空（G5 未签）")
        _qca = (q.get("qc_assembly") or {}).get("final") or {}
        _qsha = str(_qca.get("sha") or _qca.get("sha256") or "")[:12]
        try:
            _rsha = hashlib.sha256(open(a.file, "rb").read()).hexdigest()[:12]
        except Exception:
            _rsha = ""
        if _qsha and _rsha and _qsha != _rsha:
            _problems.append(f"qc_assembly.sha={_qsha} ≠ file sha={_rsha}（签的是旧版）")
        if _problems:
            print(json.dumps({"ok": False, "error": "YT_QC_GATE", "detail": "；".join(_problems)}, ensure_ascii=False))
            return 4
        print(f"YT_QC_GATE ok（qc={qp}）", flush=True)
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
