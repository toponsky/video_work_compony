#!/usr/bin/env python3
"""复用 xhs-flow 的 ego 发布器发到 视频号/抖音/YouTube。
用法：
  python3 scripts/publish_platform.py sph --file a.mp4 --title "标题" --desc "描述" [--short 短标题]
  python3 scripts/publish_platform.py dy  --file a.mp4 --title "标题" --desc "描述"
  python3 scripts/publish_platform.py yt  --file a.mp4 --title "标题" --desc "描述"
"""
import argparse, datetime, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # 允许被 import / 从任意 cwd 调
from xhs_title import fit_title, units as xhs_units

FLOW = "/Users/yimingliu/Documents/deepseek-harness/default-workspace/xhs-flow"
EGO = "/Users/yimingliu/.local/bin/ego-browser"
CFG = {
  "xhs": {"js": "/Users/yimingliu/视频翻拍公司/scripts/vendor/xhs_publish.js", "job": "job.json", "mark": "XHS_RESULT:"},
  "sph": {"js": "/Users/yimingliu/视频翻拍公司/scripts/vendor/sph_publish.js", "job": "sph_job.json", "mark": "SPH_RESULT:"},
  "dy":  {"js": "dy_publish.js",  "job": "dy_job.json",  "mark": "DY_RESULT:"},
  # 2026-12-16 主管：yt 分支原来指向不存在的 yt_publish.js（回程清单）→ 改为委派 scripts/publish_youtube.py
  # （sau 唯一上传工具；线上还有 YT_QC_GATE：qc.json/fails/human/sha）。sau 未登录会返回 YT_LOGIN_REQUIRED。
  "yt":  {"js": "", "job": "yt_job.json", "mark": "YT_RESULT:"},
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("platform", choices=CFG)
    ap.add_argument("--file", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--desc", default="")
    ap.add_argument("--short", default="")
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--profile", default=None, help="ego profile id/name，用于多账号")
    ap.add_argument("--dry", action="store_true", help="只走到「发表」按钮可用为止，不提交")
    ap.add_argument("--slug", default="", help="片子 slug；给了就回写中台 platforms + publish_events")
    ap.add_argument("--day", default="", help="发布日 YYYY-MM-DD（默认今天）")
    a = ap.parse_args()
    c = CFG[a.platform]
    if a.platform == "yt":
        # 委派给唯一实现（publish_youtube.py）；不再走 ego + yt_publish.js（文件不存在）
        py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "publish_youtube.py")
        cmd = [sys.executable, py, "--file", a.file, "--title", a.title, "--desc", a.desc]
        r = subprocess.run(cmd)
        return r.returncode if hasattr(r, "returncode") else 0
    job = {"file": os.path.abspath(a.file), "title": a.title, "desc": a.desc, "timeout_min": a.timeout}
    if a.dry:
        job["dry"] = True
    if a.platform == "sph":
        job["short"] = (a.short or a.title)[:16]
        if a.profile: job["profile"] = a.profile
    if a.platform == "xhs":
        # 2026-12-15：小红书标题上限 20（中文 1 / ASCII 0.5 / emoji 2，向上取整；实测口径见 xhs_title.py）。
        # 超限时发布页只弹「标题最多输入20字哦~」不提交，旧脚本误报 PUBLISH_CLICK_FAILED。
        # 这里统一自动适配（零信息损失优先：去空格/千分位 → 丢尾句 → 截断），原题与适配题留痕。
        _orig = a.title
        _fit = fit_title(a.title)
        if _fit != _orig.strip():
            print(f"XHS_TITLE_FIT {xhs_units(_orig)}/20 -> {xhs_units(_fit)}/20：{_orig!r} -> {_fit!r}", flush=True)
            try:
                os.makedirs(os.path.join(FLOW, "state"), exist_ok=True)
                with open(os.path.join(FLOW, "state", "xhs-title-adapt.log"), "a", encoding="utf-8") as _f:
                    _f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')}\t"
                             f"{xhs_units(_orig)}->{xhs_units(_fit)}\t{_orig}\t{_fit}\n")
            except Exception as _e:
                print(f"XHS_TITLE_ADAPT_LOG_WARN {str(_e)[:80]}", flush=True)
            a.title = _fit
        job = {"file": os.path.abspath(a.file), "title": a.title, "body": a.desc,
               "timeout_min": a.timeout, "dry_run": bool(a.dry)}
    os.makedirs(os.path.join(FLOW, "state"), exist_ok=True)
    with open(os.path.join(FLOW, "state", c["job"]), "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False)
    js_path = c["js"] if os.path.isabs(c["js"]) else os.path.join(FLOW, c["js"])
    script = open(js_path, encoding="utf-8").read()
    r = subprocess.run([EGO, "nodejs"], input=script, capture_output=True, text=True, timeout=1800)
    # 2026-12-18 事故：只清本平台自己的 ego space；全量 --close 会把并发在飞的别的发布空间关掉
    # （CC dy 08:33:05「Task space does not exist」= 另一会话 sph_api_precheck 全量清场所致）。
    _pfx = {"dy": "dy-pub-", "xhs": "xhs-publish", "sph": "sph-pub-"}.get(a.platform)
    if _pfx:
        try:
            subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "ego_spaces.py"),
                            "--close", "--prefix", _pfx, "--keep", "sph-login-qr"],
                           capture_output=True, text=True, timeout=120)
        except Exception:
            pass
    out = (r.stdout or "") + "\n" + (r.stderr or "")
    res = {}
    for line in out.splitlines():
        if line.startswith(c["mark"]):
            try: res = json.loads(line[len(c["mark"]):])
            except Exception: pass
    print(json.dumps(res, ensure_ascii=False)[:600])
    if not res.get("ok"):
        print("--- tail ---")
        print(out[-800:])

    # 回写中台（2026-12-11）：成功/失败都记，/publish 三平台列与去重都靠它
    if a.slug and not a.dry and a.platform in ("dy", "xhs", "sph"):
        plat = {"dy": "douyin", "xhs": "xhs", "sph": "sph"}[a.platform]
        cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "record_publish.py"),
               "--slug", a.slug, "--platform", plat,
               "--status", "success" if res.get("ok") else "failed",
               "--title", a.title,
               "--error", ("" if res.get("ok") else str(res.get("error") or res.get("stage") or "FAIL"))[:120]]
        if a.day:
            cmd += ["--day", a.day]
        subprocess.run(cmd, timeout=120)

if __name__ == "__main__":
    main()
