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
  3. 逐平台发：视频号先走 HTTP API（publish_sph_api.py，不点页面），失败才回退
     browser（publish_platform.py）；dy/xhs 走 publish_platform.py（--slug 回写中台 platforms）
     3.5 台账里已 success 的平台直接 SKIP（防「重跑一条命令」变成双发）
  4. 任一平台失败 → scripts/alert.py --level urgent 飞书，写清平台+错误
  5. 收尾：跑 scripts/verify_platforms.py --day <day> 打印三平台核验
  6. 全过程写 logs/publish-all-<day>-slot<N>.log
退出码：0 全成功 / 3 部分失败 / 4 前置校验不通过 / 5 队列里没有该 slot
"""
import argparse, glob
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
    # 2026-12-31 修：旧口径 `"title" in t.lower()` 会把任何含 "title" 字段的 JSON（如 NOT_SUBMITTED 输出）
    # 误标成 TITLE（猫 72s 补发失败被标 TITLE，真因是 NOT_SUBMITTED/PART_FAIL）。只认明确的标题错误。
    if "TITLE_TOO_LONG" in t or "标题" in t:
        return "TITLE"
    if "PART_FAIL" in t:
        return "UPLOAD_PART"
    if "NOT_SUBMITTED" in t:
        return "NOT_SUBMITTED"
    if "NOT_LISTED" in t:
        return "NOT_LISTED"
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
    # 2026-12-14 产品部要求：evidence=查不到 且不是 test_only 的条目不许发
    ok_ev, why_ev = evidence_gate(item)
    if not ok_ev:
        return False, why_ev
    return True, "OK"


def evidence_gate(item):
    """evidence 为「查不到」时，只有 test_only=true 才允许发布（需求先证后产）。"""
    slug = item.get("slug") or ""
    day = item.get("_day") or ""
    cands = []
    if day:
        cands.append(os.path.join(ROOT, "content", day, f"{slug}.json"))
    cands += glob.glob(os.path.join(ROOT, "content", "day*", f"{slug}.json"))
    cands += glob.glob(os.path.join(ROOT, "content", "*", f"{slug}.json"))
    for c in cands:
        if not os.path.exists(c):
            continue
        try:
            d = json.load(open(c, encoding="utf-8"))
        except Exception:
            continue
        ev = str(d.get("evidence") or "")
        if ev.strip().startswith("查不到") and d.get("test_only") is not True:
            return False, f"EVIDENCE_MISSING（{os.path.basename(c)} evidence=查不到 且 test_only≠true）"
        return True, "OK"
    return True, "OK"


PLAT_LEDGER = {"sph": "channels", "dy": "douyin", "xhs": "xhs", "yt": "youtube"}


def _norm_title(t):
    return "".join(ch for ch in (t or "") if ch.isalnum())[:10]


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


def sph_api_publish(item, day, queue_path, logf, dry=False):
    """视频号优先走 HTTP API 直发（不点页面），返回 (ok, output)。

    2026-12-14 slot1 事故：publish_all 原先只走 ego 浏览器（sph_publish.js），
    页面被重置成 chrome://new-tab-page、连试 3 次全挂；几乎同一分钟
    publish_sph_api.py 一次就发成功（08:49:20 后台可见）。与 daily_publish
    口径对齐：视频号 API 优先，浏览器只做兜底（D-20261214-14；发布时误编号 11，与并发 P1 撞号，见 decisions.md 08:59 更正条）。
    """
    f = item.get("file") or ""
    src = f if os.path.isabs(f) else os.path.join(ROOT, f)
    if not os.path.exists(src):
        return False, f"FILE_MISSING {src}"
    fpath = src
    # 单分片上传对 >5MB 的文件会 PART_FAIL（12-14 实测）：先压一版 720p 再发
    if os.path.getsize(src) > 5 * 1024 * 1024:
        small = os.path.join(ROOT, "content", "output", "pub", f"{item['slug']}.mp4")
        log(logf, f"SPH_API_SHRINK {os.path.getsize(src)//1024//1024}MB -> {small}")
        # 2026-12-31 修：单分片上限 5MB；旧 crf26/720p 对 72s 长片仍 11.35MB → PART_FAIL。
        # 改为阶梯压缩取 ≤4.6MB（sph_shrink.py）。
        try:
            from sph_shrink import shrink as _sph_shrink
        except Exception:
            _sph_shrink = None
        if _sph_shrink is None:
            log(logf, "SPH_API_SHRINK_FAIL 无法导入 sph_shrink，用原片继续")
        else:
            dst, sz = _sph_shrink(src, small, lambda m: log(logf, m))
            if dst and sz:
                fpath = dst
                log(logf, f"SPH_API_SHRINK_OK {os.path.getsize(dst)/1024/1024:.2f}MB（≤5MB 单分片）")
            else:
                log(logf, "SPH_API_SHRINK_FAIL 压片没出来，用原片继续")

    prof = item.get("profile") or "Profile 2"
    cmd = [sys.executable, os.path.join(ROOT, "scripts", "publish_sph_api.py"),
           "--file", fpath, "--title", item.get("title", ""), "--desc", item.get("desc", ""),
           "--queue", queue_path, "--slug", item["slug"], "--day", day,
           "--space", "sph-publish-" + str(prof).replace(" ", ""), "--profile", str(prof)]
    # 2026-12-14 值班 P0：queue.short 没传到 API → 短标题退化成 title[:16]（含 ？， 且截断）
    # 修法：把 queue.short / item.short 显式传下去；没有就交给脚本 fallback（不破旧行为）
    _short = (item.get("short") or "").strip()
    if _short:
        cmd += ["--short", _short]
        log(logf, f"SPH_API_SHORT {_short!r}（来源 queue.short）")
    else:
        log(logf, f"SPH_API_SHORT_EMPTY 未给 short → 脚本将用 title[:16]={item.get('title','')[:16]!r}")
    if os.environ.get("PUBLISH_SHORT_CHECK") == "1":
        print(f"SHORT_CHECK short={_short!r} title16={(item.get('title') or '')[:16]!r}")
        if _short and _short != (item.get("short") or ""):
            raise SystemExit("SHORT_MISMATCH")
    if dry:
        cmd.append("--dry")
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=1500)
    except subprocess.TimeoutExpired:
        return False, "SPH_API_TIMEOUT 1500s"
    out = (r.stdout or "") + "\n" + (r.stderr or "")
    ok = judge(r.returncode, out)
    if ok and not dry:
        # 台账必须落，否则下次重跑会当成没发过 → 双发
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "record_publish.py"),
                            "--slug", item["slug"], "--platform", "sph", "--status", "success",
                            "--title", item.get("title", ""), "--day", day],
                           capture_output=True, text=True, timeout=120)
        except Exception as e:
            log(logf, f"SPH_API_LEDGER_WARN {e}")
    return ok, out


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
    if item is not None:
        item["_day"] = day   # evidence_gate 用得到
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

    # 2026-12-14 CFO P0：发前先对后台，后台已有同标题当天条目 → 跳过 sph（防「补发变重复」）
    backend_titles = set()
    if "sph" in plats and not a.dry:
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "audit_backend_count.py"),
                            "--day", day, "--no-email"], capture_output=True, text=True, timeout=600)
            _rep = json.load(open(os.path.join(ROOT, "state", "audits", f"{day}-backend-count.json"), encoding="utf-8"))
            backend_titles = {_t for _t in (_norm_title(x.get("short_title") or x.get("desc"))
                                            for x in (_rep.get("backend") or [])) if _t}
            log(logf, f"BACKEND_PRECHECK {len(backend_titles)} 条当天后台标题")
        except Exception as e:
            log(logf, f"BACKEND_PRECHECK_FAIL {str(e)[:120]}")

    results = {}
    for p in plats:
        if not a.dry and os.environ.get("PUBLISH_TEST_SKIP_LEDGER") != "1" and ledger_ok(item["slug"], day, p):
            results[p] = {"ok": True, "rc": 0, "tail": "SKIP_DUP 台账已 success"}
            log(logf, f"SKIP {p} ({PLAT_NAMES[p]})：台账已 success，不重复发")
            continue
        if p == "sph":
            _key = _norm_title(item.get("title"))
            if _key and _key in backend_titles:
                results[p] = {"ok": True, "rc": 0, "tail": "SKIP_BACKEND_EXISTS 后台已有同标题"}
                log(logf, f"SKIP sph：后台已有同标题「{item.get('title')}」，不重复发")
                continue
            # 视频号 API 优先（2026-12-14 slot1 事故后加固）：浏览器路径只兜底
            log(logf, f"RUN sph (视频号) API{' --dry' if a.dry else ''}")
            aok, aout = sph_api_publish(item, day, queue_path, logf, dry=a.dry)
            if aok:
                results[p] = {"ok": True, "rc": 0, "tail": aout[-300:]}
                log(logf, "RESULT sph OK (API" + (" DRY)" if a.dry else ")"))
                continue
            log(logf, f"RESULT sph API FAIL 回退浏览器：{(aout or '').strip()[-200:]}")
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
