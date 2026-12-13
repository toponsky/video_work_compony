#!/usr/bin/env python3
"""publish_all.py —— 一条命令把一个 slot 发到全部平台（视频号 / 抖音 / 小红书）

CFO 2026-12-12 12:08 令：假期里没有「12:35 手动补」这种动作，三平台必须是一个命令。

用法：
  python3 scripts/publish_all.py --slot 3                 # 发 slot3 到 sph+dy+xhs
  python3 scripts/publish_all.py --slot 3 --check-only    # 只校验队列与文件，不打开浏览器
  python3 scripts/publish_all.py --slot 3 --platforms dy,xhs
  python3 scripts/publish_all.py --slot 3 --dry           # 走到「发表」按钮为止，不提交

行为：
  1. 读队列 content/queue/<day>.json，取该 slot 的 slug/file/title/desc
  2. 校验：文件存在、qc.json 存在且新于成片、human_checked 非空（复用发布闸门口径）
  3. 逐平台调用 scripts/publish_platform.py（--slug 让他回写中台 platforms）
     3.5 台账里已 success 的平台直接 SKIP（防「重跑一条命令」变成双发）
  4. 任一平台失败 → scripts/alert.py --level urgent 飞书，写清平台+错误
  5. 收尾：跑 scripts/verify_platforms.py --day <day> 打印三平台核验
  6. 全过程写 logs/publish-all-<day>-slot<N>.log
退出码：0 全成功 / 3 部分失败 / 4 前置校验不通过 / 5 队列里没有该 slot
"""
import argparse
import datetime
import time
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAT_NAMES = {"sph": "视频号", "dy": "抖音", "xhs": "小红书", "yt": "YouTube"}


def detect_reason(out):
    """失败原因码：便于统计与告警分诊（D-20261213-40）"""
    t = out or ""
    if "page label not found" in t:
        return "EGO_SPACE"
    if "AUTH_FAIL" in t or "300342" in t or "NO_LOGIN" in t:
        return "AUTH"
    if "timeout" in t.lower():
        return "TIMEOUT"
    if "标题" in t or "title" in t.lower():
        return "TITLE"
    return "UNKNOWN"


def log(path, msg):
    line = f"{datetime.datetime.now().strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_item(queue_path, slot):
    q = json.load(open(queue_path, encoding="utf-8"))
    for it in q.get("items", []):
        if int(it.get("slot", -1)) == int(slot):
            return q, it
    return q, None


def gate(item):
    """返回 (ok, reason)。口径与 daily_publish._qc_gate 一致。"""
    f = item.get("file") or ""
    video = f if os.path.isabs(f) else os.path.join(ROOT, f)
    qc = os.path.join(ROOT, "content", "output", item["slug"], "qc.json")
    if not os.path.exists(video):
        return False, f"成片不存在 {video}"
    if not os.path.exists(qc):
        return False, f"qc.json 不存在（跑 strict_qc --sign）{qc}"
    info = json.load(open(qc, encoding="utf-8"))
    if info.get("fails"):
        return False, "QC_FAIL " + "；".join(info["fails"][:3])
    if not info.get("human_checked"):
        return False, "QC_UNSIGNED（人眼六项未签）"
    if os.path.getmtime(qc) < os.path.getmtime(video):
        return False, "QC_STALE（qc.json 比成片旧）"
    return True, "OK"


PLAT_LEDGER = {"sph": "channels", "dy": "douyin", "xhs": "xhs", "yt": "youtube"}


def ledger_ok(slug, day, p):
    """台账（state/publish-ledger.json）里同 slug+day+平台 已经 success 就不再发。

    口径与 daily_publish.fanout_platforms 的 FANOUT_SKIP_DUP 一致。
    2026-12-13 事故：18:00 批视频号挂 → 降级只发 dy+xhs，两条实际都成功，
    但 publish_all 判失败，告警正文让「重跑 publish_all.py --slot 4」——
    照做会把 dy/xhs 双发。加这一层，重跑自动跳过已成功平台。
    """
    try:
        items = json.load(open(os.path.join(ROOT, "state", "publish-ledger.json"),
                               encoding="utf-8")).get("items", {})
    except Exception:
        return False
    return items.get(f"{slug}|{day}|{PLAT_LEDGER.get(p, p)}", {}).get("status") == "success"


def judge(rc, out):
    """成功判定只认 publish_platform.py 打印的结果 JSON（ok / found_in_manager）。

    旧口径 `'"ok": true' in out.replace(" ", "")` 永远不成立（去空格后子串还带空格），
    曾把成功发布判成失败并发假告警；而 `'success' in out` 又会把 xhs 失败页
    `/publish/success?...` 误判为成功。两种子串都不能用。
    """
    if rc != 0:
        return False
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if isinstance(r, dict) and "ok" in r:
            return bool(r.get("ok")) or bool(r.get("found_in_manager"))
    flat = out.replace(" ", "")
    return ('"ok":true' in flat) or ('"found_in_manager":true' in flat)


def alert(title, body):
    if os.environ.get("PUBLISH_TEST_NO_ALERT") == "1":
        print("ALERT_SUPPRESSED(test)", title, flush=True)
        return
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                        "--level", "urgent", "--title", title, "--body", body],
                       capture_output=True, text=True, timeout=90)
    except Exception as e:
        print("ALERT_FAIL", e, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", type=int, required=True)
    ap.add_argument("--queue", default="")
    ap.add_argument("--day", default="")
    ap.add_argument("--platforms", default="sph,dy,xhs")
    ap.add_argument("--profile", default="")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--check-only", action="store_true", dest="check_only")
    a = ap.parse_args()

    day = a.day or datetime.date.today().isoformat()
    queue_path = a.queue or os.path.join(ROOT, "content", "queue", f"{day}.json")
    logdir = os.path.join(ROOT, "logs")
    os.makedirs(logdir, exist_ok=True)
    logf = os.path.join(logdir, f"publish-all-{day}-slot{a.slot}.log")
    if os.path.exists(logf):
        os.remove(logf)

    if not os.path.exists(queue_path):
        log(logf, f"QUEUE_MISSING {queue_path}")
        return 5
    _, item = load_item(queue_path, a.slot)
    if not item:
        log(logf, f"SLOT_NOT_FOUND slot={a.slot} queue={queue_path}")
        return 5

    log(logf, f"=== slot={a.slot} slug={item['slug']} title={item.get('title','')[:30]}")

    ok, reason = gate(item)
    log(logf, f"GATE {'PASS' if ok else 'FAIL'} {reason}")
    if not ok:
        alert(f"发布前置校验不通过 slot={a.slot}", f"{item['slug']}\n{reason}")
        return 4

    plats = [p.strip() for p in a.platforms.split(",") if p.strip()]
    bad = [p for p in plats if p not in PLAT_NAMES]
    if bad:
        log(logf, f"UNKNOWN_PLATFORMS {bad}")
        return 4

    if a.check_only:
        for p in plats:
            cmd = [sys.executable, "scripts/publish_platform.py", p,
                   "--file", item["file"], "--title", item.get("title", ""),
                   "--desc", item.get("desc", ""), "--slug", item["slug"], "--day", day]
            if a.profile:
                cmd += ["--profile", a.profile]
            log(logf, "PLAN " + " ".join(cmd))
        log(logf, "CHECK_ONLY done（未打开浏览器）")
        return 0

    results = {}
    for p in plats:
        if not a.dry and os.environ.get("PUBLISH_TEST_SKIP_LEDGER") != "1" and ledger_ok(item["slug"], day, p):
            results[p] = {"ok": True, "rc": 0, "tail": "SKIP_DUP 台账已 success"}
            log(logf, f"SKIP {p} ({PLAT_NAMES[p]})：台账已 success，不重复发")
            continue
        cmd = [sys.executable, os.path.join(ROOT, "scripts", "publish_platform.py"), p,
               "--file", os.path.join(ROOT, item["file"]) if not os.path.isabs(item["file"]) else item["file"],
               "--title", item.get("title", ""), "--desc", item.get("desc", ""),
               "--slug", item["slug"], "--day", day]
        if a.profile:
            cmd += ["--profile", a.profile]
        if a.dry:
            cmd.append("--dry")
        # 2026-12-13 CFO D-40：重试必须进代码，不许依赖人手动重试（假期没人会重试）
        MAX_RETRY = 2
        attempt = 0
        while True:
            log(logf, f"RUN {p} ({PLAT_NAMES[p]}) attempt={attempt+1}")
            _ff = int(os.environ.get("PUBLISH_FORCE_FAIL", "0"))
            if _ff > attempt:
                log(logf, f"FORCE_FAIL attempt={attempt+1}/{_ff}（测试钩子 PUBLISH_FORCE_FAIL）")
                r = None; out = "forced failure for retry-path test"; good = False
            else:
                try:
                    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
                    out = (r.stdout or "") + (r.stderr or "")
                    good = judge(r.returncode, out)
                except subprocess.TimeoutExpired:
                    r = None; out = "timeout 1800s"; good = False
            if good:
                results[p] = {"ok": True, "rc": (r.returncode if r else 0), "tail": out[-300:]}
                log(logf, f"RESULT {p} OK")
                break
            reason = "TIMEOUT" if r is None else detect_reason(out)
            log(logf, f"RESULT {p} FAIL reason={reason} rc={r.returncode if r else -1}")
            if attempt >= MAX_RETRY:
                results[p] = {"ok": False, "rc": (r.returncode if r else -1), "tail": out[-300:], "reason": reason}
                log(logf, f"GIVE_UP {p} after {attempt+1} attempts reason={reason}")
                break
            attempt += 1
            # 释放被占的浏览器 space（ego_sweep 关掉 agent 创建的 space），再等 60s 重试
            try:
                sp = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "ego_sweep.py")],
                                    capture_output=True, text=True, timeout=120)
                log(logf, f"RETRY_SWEEP {p}: {(sp.stdout or '').strip()[:80]}")
            except Exception as e:
                log(logf, f"RETRY_SWEEP_FAIL {p}: {e}")
            wait_s = int(os.environ.get("PUBLISH_RETRY_WAIT", "60"))
            log(logf, f"RETRY_WAIT {p} {wait_s}s（第 {attempt}/{MAX_RETRY} 次重试）reason={reason}")
            time.sleep(wait_s)

    failed = [p for p, v in results.items() if not v["ok"]]
    log(logf, f"SUMMARY ok={[p for p in results if results[p]['ok']]} failed={failed}")

    if failed:
        detail = "\n".join(f"- {PLAT_NAMES[p]}：rc={results[p]['rc']} {results[p]['tail'][-160:]}" for p in failed)
        alert(f"发布失败 slot={a.slot} {item['slug']}",
              f"平台：{', '.join(PLAT_NAMES[p] for p in failed)}\n{detail}\n"
              f"需要：确认登录/网络后重跑（台账已成功的平台会自动 SKIP）"
              f" python3 scripts/publish_all.py --slot {a.slot}")

    # 收尾核验
    try:
        v = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "verify_platforms.py"),
                            "--day", day, "--no-email"], capture_output=True, text=True, timeout=300)
        for line in (v.stdout or "").splitlines()[-12:]:
            log(logf, "VERIFY " + line)
    except Exception as e:
        log(logf, f"VERIFY_FAIL {e}")

    return 0 if not failed else 3


if __name__ == "__main__":
    sys.exit(main())
