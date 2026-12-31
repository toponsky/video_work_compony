#!/usr/bin/env python3
"""按队列发布当天的「第 N 条」。由定时任务在 09:00/12:30/18:00/21:00 调用。
用法：python3 scripts/daily_publish.py --slot 1 [--queue content/queue/2026-11-25.json] [--dry]
      python3 scripts/daily_publish.py --precheck      # 17:50 只读预检，不发布
出口码：0 正常 / 5 距上一条 <2h / 6 渠道或版本字段没落库 / 7 成片缺失且无备用（QUEUE_BROKEN）

发布闸门：按 company/23-quality-gate.md 校验 qc.json（fails/human_checked/新旧）。
"""
import argparse, json, os, subprocess, sys, datetime, time, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI = "http://192.168.178.132:8080/api/company"

def _req(method, url, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read()


def verify_publish_fields(slug):
    """发布后自检：渠道与版本链接必须落库（2026-12-01 两次漏写，见 decisions D-20261201-06）。"""
    import time as _t
    for attempt in range(2):
        try:
            data = json.load(urllib.request.urlopen("http://192.168.178.132:8080/api/company", timeout=15))
            row = next((i for i in data["items"] if i["slug"] == slug and i["status"] == "published"), None)
            if row and row.get("publish_method") and row.get("versions_json"):
                return "ok"
            if attempt == 0:
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sync_versions.py"), "--slug", slug],
                               capture_output=True, text=True, timeout=300)
                _t.sleep(1)
        except Exception as e:
            print("VERIFY_ERR", str(e)[:120], flush=True)
    return "missing"

def patch_pi(slug, body):
    """PATCH 只更新已登记的记录；slug 不存在时返回 404。"""
    try:
        _req("PATCH", f"{PI}/{slug}", body)
        return "ok"
    except urllib.error.HTTPError as e:
        return "missing" if e.code == 404 else f"err {e.code}"
    except Exception as e:
        return f"err {e}"

def register_pi(day, platform, item, published_at):
    """POST /api/company 是 upsert：新 slug 插入，已存在则更新。"""
    slug = item["slug"]
    parts = slug.split("-")
    vtype = parts[1] if len(parts) > 1 else "unknown"
    body = {"slug": slug, "day": day, "type": vtype, "title": item["title"],
            "platforms": [platform], "status": "published", "published_at": published_at,
            "video_path": item["file"],
            "made_by": "volc" if "volc" in (item.get("file") or "") else "local",
            "note": f"daily_publish 自动登记 slot={item['slot']}"}
    try:
        _req("POST", PI, body)
        return True
    except Exception:
        return False


MIN_GAP_H = float(os.environ.get("MIN_PUBLISH_GAP_H", "2"))


def fanout_platforms(item, q):
    """视频号发成功后自动补抖音+小红书（2026-12-12 CFO 要求：三平台是一个动作）。
    单平台失败不影响其它；失败各自走 alert.py 飞书告警。"""
    if os.environ.get("PUBLISH_FANOUT", "1") != "1":
        print("FANOUT_SKIP 环境变量关闭", flush=True); return
    day = q.get("day") or datetime.date.today().isoformat()
    # 去重：台账里已成功的平台直接跳过（同 slug+day+platform 只发一次）
    led = {}
    try:
        led = json.load(open(os.path.join(ROOT, "state", "publish-ledger.json"), encoding="utf-8")).get("items", {})
    except Exception:
        pass
    pmap = {"dy": "douyin", "xhs": "xhs"}
    results = {}
    for plat in ("dy", "xhs"):
        if led.get(f"{item['slug']}|{day}|{pmap[plat]}", {}).get("status") == "success":
            print(f"FANOUT_SKIP_DUP {plat} {item['slug']}", flush=True)
            results[pmap[plat]] = True
            continue
        cmd = [sys.executable, os.path.join(ROOT, "scripts", "publish_platform.py"), plat,
               "--file", os.path.join(ROOT, item["file"]), "--title", item["title"],
               "--desc", item.get("desc", ""), "--slug", item["slug"], "--day", day]
        print(f"FANOUT {plat} {item['slug']}", flush=True)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
            out = (r.stdout or "") + (r.stderr or "")
        except Exception as e:
            out = f"EXCEPTION {e}"
        ok = '"ok": true' in out or '"found_in_manager": true' in out
        results[pmap[plat]] = bool(ok)
        print(("FANOUT_OK " if ok else "FANOUT_FAIL ") + f"{plat} {item['slug']}", flush=True)
        if not ok:
            print(out[-500:], flush=True)
            try:
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                                "--level", "urgent",
                                "--title", f"{plat} 发布失败（三平台齐发）",
                                "--body", f"{item['slug']} 在 {plat} 失败：\n{out[-400:]}"], timeout=90)
            except Exception as e:
                print("ALERT_FAIL", str(e)[:80], flush=True)
        # 每次发布后清理 ego space，防累积；必须保留扫码登录页
        # （2026-12-15 事故：08:30 批 fanout 三次关掉 sph-login-qr → 废码 + 原看守 57008 重开时崩溃）
        # 2026-12-18 事故：全量 --close 会把**别的会话在飞的发布空间**一起关掉
        # （d9f5cae4 的 sph_api_precheck 全量清场 → 本批 CC dy 08:33:05「Task space does not exist」）。
        # 这里只清本平台自己的前缀；其它残留交 ego_sweep（它只在无发布/采集进程时动手）。
        _pfx = {"dy": "dy-pub-", "xhs": "xhs-publish"}.get(plat, "")
        try:
            _cmd = [sys.executable, os.path.join(ROOT, "scripts", "ego_spaces.py"),
                    "--close", "--keep", "sph-login-qr"]
            if _pfx:
                _cmd += ["--prefix", _pfx]
            subprocess.run(_cmd, capture_output=True, text=True, timeout=180)
        except Exception:
            pass
    return results


def _sync_queue_item(q, item):
    """回写队列前，把发布用副本的状态同步回 q["items"] 原条目。

    2026-12-15 事故：>5MB 成片 AUTO_SHRINK 后 item 被换成浅拷贝，后续
    status/published_at/note 写在副本上，json.dump(q) 落盘仍是旧值（ready）
    → 降级后队列不落 published_partial、补发找不到条目。
    注意：只同步状态字段，不把 file 写回队列（队列保留原成片，QC 新旧校验依赖它）。
    """
    for x in q.get("items", []):
        if x.get("slug") == item.get("slug"):
            for k in ("status", "published_at", "note", "last_error"):
                if k in item:
                    x[k] = item[k]
            return True
    return False


def ensure_company_partial(q, item, platforms):
    """降级分支：确保中台有该条行，扫后 finalize_pi 才有行可 PATCH。

    2026-12-15 补缺口：degrade 分支原不建中台行 → 12:30/18:00 若仍 300342 降级，
    新 slug 在 /api/company 无行；publish_platform/record_publish 只 WARN 不 INSERT，
    扫后 publish_all + finalize_pi 会 FINALIZE_NO_ROW → verify/audit/21:30 汇报漏条。
    无行 → POST upsert（status=published_partial，platforms=实际成功的 dy/xhs）；
    已有行 → GET-merge 后 PATCH platforms/status（不覆盖其它字段）。
    """
    day = q.get("day") or datetime.date.today().isoformat()
    try:
        cur = json.load(urllib.request.urlopen(PI, timeout=15))
    except Exception as e:
        print(f"COMPANY_ROW_GET_FAIL {item['slug']} {e}", flush=True)
        cur = None
    row = None
    for x in (cur or {}).get("items", []):
        if x.get("slug") == item["slug"] and x.get("day") == day:
            row = x
            break
    if row:
        plats = row.get("platforms") or []
        if isinstance(plats, str):
            try:
                plats = json.loads(plats)
            except Exception:
                plats = []
        body = {}
        miss = [p for p in platforms if p not in plats]
        if miss:
            body["platforms"] = plats + miss
        if row.get("status") != "published_partial":
            body["status"] = "published_partial"
            # 2026-12-17 CFO：降级 partial 时**中台 note 要写清「sph 300342→dy+xhs partial，待补 sph」**（别只改 status）
            _pn = "sph 300342→dy+xhs partial，待补 sph"
            _old = str(row.get("note") or "")
            if _pn not in _old:
                body["note"] = (_old + "｜" if _old else "") + _pn
        if body:
            r = patch_pi(item["slug"], body)
            print(f"COMPANY_ROW_PATCH {item['slug']} {body} -> {r}", flush=True)
        else:
            print(f"COMPANY_ROW_OK {item['slug']} platforms={plats}", flush=True)
        return True
    # 无行：upsert（字段口径同 08:30 手工补行：pub 版 video_path、note 记 300342 降级）
    parts = item["slug"].split("-")
    vtype = parts[1] if len(parts) > 1 else "unknown"
    vpath = item.get("file") or ""
    try:
        if vpath and not os.path.isabs(vpath):
            vpath = os.path.relpath(os.path.join(ROOT, vpath), ROOT)
    except Exception:
        pass
    body = {"slug": item["slug"], "day": day, "type": vtype, "title": item.get("title", ""),
            "platforms": list(platforms), "status": "published_partial",
            "published_at": item.get("published_at"), "video_path": vpath,
            "made_by": "volc" if "volc" in vpath else "local",
            "note": (item.get("note", "") + "｜" if item.get("note") else "")
                    + "sph 300342→dy+xhs partial，待补 sph"}
    try:
        _req("POST", PI, body)
        print(f"COMPANY_ROW_INSERT {item['slug']} platforms={platforms}", flush=True)
        return True
    except Exception as e:
        print(f"COMPANY_ROW_INSERT_FAIL {item['slug']} {e}", flush=True)
        return False


def mv_stopped(root):
    """MV 线停线硬闸（2026-12-05 Owner 定，next-plan 第 2 条）。

    12-03/04/05 三条 MV 完播 0.0% / 4.3% / 1.2%，12-05 计划写了停线，mv03 仍被插队发出。
    文字令拦不住写盘，只能做成发布脚本的闸：`state/mv-stop.flag` 在 = 拒发 mv 开头 slug。
    解线时删掉 flag 并写 reviews/ 记录，不要改这段代码。
    """
    return os.path.exists(os.path.join(root, "state", "mv-stop.flag"))
MIN_FILE_MB = float(os.environ.get("MIN_PUBLISH_MB", "1"))
WARN_FILE_MB = float(os.environ.get("WARN_PUBLISH_MB", "5"))


def item_file_state(root, item):
    """成片落盘检查。返回 (ok, mb, why)。

    缺失或 <1MB 判坏（空片/截断）；1–5MB 只告警不动手——
    12 秒、低码率的成片可能只有 3–4MB，硬卡 5MB 会把本来能发的片子拦掉
    （2026-12-02 事故：slot3/slot4 目录里只有 final-v1.2.mp4，队列指向 final.mp4，
     脚本只打印失败不改状态，队列永远 pending，复盘才发现没发）。
    """
    f = item.get("file") or ""
    if not f:
        return False, 0.0, "没有 file 字段"
    p = f if os.path.isabs(f) else os.path.join(root, f)
    if not os.path.exists(p):
        return False, 0.0, f"文件不存在 {f}"
    mb = os.path.getsize(p) / 1024 / 1024
    if mb < MIN_FILE_MB:
        return False, mb, f"只有 {mb:.1f}MB，疑似空片/截断"
    return True, mb, ""


def _save_queue(qpath, q):
    json.dump(q, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def _qc_gate(item):
    """出片前强制看 QC 记录：qc.json 必须存在、fails 为空、有人工签核、且比成片新。"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    slug = item.get("slug", "")
    f = item.get("file") or ""
    video = f if os.path.isabs(f) else os.path.join(root, f)
    qc = os.path.join(root, "content", "output", slug, "qc.json")
    if not os.path.exists(qc):
        print(f"QC_MISSING {slug}：没有 qc.json（跑 scripts/strict_qc.py 并 --sign 签核）")
        sys.exit(8)
    info = json.load(open(qc, encoding="utf-8"))
    if info.get("fails"):
        print(f"QC_FAIL {slug}：" + "；".join(info["fails"][:3]))
        sys.exit(8)
    if not info.get("human_checked"):
        print(f"QC_UNSIGNED {slug}：机检过了但没人眼签核（--sign + --human-ok 六项）")
        sys.exit(8)
    # 2026-12-16 CFO 20:05 P0 / 审查部提案 b：**发布日 ≥12-17 的 G5 必须由审查部终签**（产品部旧签过闸=漏洞）
    try:
        _d = item.get("day")
        if not _d:
            import glob as _g
            for _f in sorted(_g.glob(os.path.join(root, "content", "queue", "*.json")), reverse=True):
                try:
                    _q = json.load(open(_f, encoding="utf-8"))
                    if any((_x.get("slug") == slug) for _x in (_q.get("items") or [])):
                        _d = _q.get("day") or os.path.basename(_f)[:-5]
                        break
                except Exception:
                    continue
        if _d and str(_d)[:10] >= "2026-12-17" and "审查部" not in str(info["human_checked"].get("by") or ""):
            print(f"QC_SIGNER_NOT_QC {slug}：签核人 {info['human_checked'].get('by')!r}，发布日 {str(_d)[:10]}"
                  f" → 2026-12-17 起 G5 终签人=审查部（出片人只做 G2–G4）")
            sys.exit(8)
    except SystemExit:
        raise
    except Exception:
        pass
    if os.path.exists(video) and os.path.getmtime(qc) < os.path.getmtime(video):
        print(f"QC_STALE {slug}：qc.json 比成片旧（成片换过要重新审）")
        sys.exit(8)
    # 2026-12-16 22:40 CFO：**绑定按 sha 强判**（换片必重签）——pilot01 final ec7e656e→01493ea4 而 qc 未跟
    try:
        import hashlib as _h
        _fsha = _h.sha256(open(video, "rb").read()).hexdigest()[:12] if os.path.exists(video) else ""
        _asm = ((info.get("qc_assembly") or {}).get("final") or {})
        _asha = str(_asm.get("sha") or _asm.get("sha256") or "")[:12]
        if not _asha:
            print(f"QC_STALE_SHA {slug}：qc 缺 qc_assembly.final.sha（无法验证 qc 与当前 final 绑定）")
            sys.exit(8)
        if _fsha and _asha != _fsha:
            print(f"QC_STALE_SHA {slug}：qc_assembly.final.sha={_asha} ≠ final sha={_fsha}（签/QC 的不是这条 → 重签）")
            sys.exit(8)
    except SystemExit:
        raise
    except Exception:
        pass
    print(f"QC_OK {slug} 签核 {info['human_checked'].get('by')} @ {info['human_checked'].get('at')}")


def pick_fallback(q, item, root):
    """按 backup 找不到能顶上的条目。item.backup 可以是 {slug,file,title,desc} 或队列里另一条的 slug；
    q.backup 是队列级备用列表。返回 (条目, 文件MB) 或 (None, 0)。"""
    cands = []
    b = item.get("backup")
    if isinstance(b, dict):
        cands.append(b)
    elif isinstance(b, str):
        alt = next((x for x in q.get("items", []) if x.get("slug") == b), None)
        if alt:
            cands.append(alt)
    for c in (q.get("backup") or []):
        if isinstance(c, dict):
            cands.append(c)
    seen = {item.get("slug")}
    for c in cands:
        slug = c.get("slug") or ""
        if not slug or slug in seen:
            continue
        seen.add(slug)
        if c.get("status") in ("published", "failed", "blocked", "cancelled"):
            continue
        ok, mb, _ = item_file_state(root, c)
        if ok:
            return c, mb
    return None, 0.0


def ensure_playable(q, qpath, item):
    """发布前验成片。坏了就 QUEUE_BROKEN：本条记 blocked、按 backup 降级，没有备用就 exit 7。
    不许静默失败（2026-12-02：4 个 slot 只发 2 条，日志里只有一行 publish 失败）。"""
    ok, mb, why = item_file_state(ROOT, item)
    if ok:
        if mb < WARN_FILE_MB:
            print(f"WARN_SMALL {item['slug']} {mb:.1f}MB < {WARN_FILE_MB:g}MB（仍发，请确认不是截断）", flush=True)
        return item
    print(f"QUEUE_BROKEN slot={item['slot']} {item['slug']}：{why}", flush=True)
    item["status"] = "blocked"
    item["last_error"] = f"QUEUE_BROKEN {why}"
    repl, rmb = pick_fallback(q, item, ROOT)
    if not repl:
        item["note"] = ((item.get("note") or "") + "｜QUEUE_BROKEN 无可用备用").strip("｜")
        _save_queue(qpath, q)
        print(f"QUEUE_DEGRADED slot={item['slot']} 没有可用备用条目（file / backup 都不可用）", flush=True)
        # 告警（2026-12-03）：坏片无备用时没人知道，今天必须发邮件
        try:
            import subprocess as _sp
            _sp.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                     "--subject", "【视频翻拍公司】发布失败：无可用备用",
                     "--body", f"slot={item['slot']} {item['slug']} 坏片且无备用，今天这条没发出去。\n{why}"],
                    timeout=120)
            print("QUEUE_DEGRADED_MAILED", flush=True)
        except Exception as e:
            print("邮件失败:", str(e)[:80])
        sys.exit(7)
    if not any(x.get("slug") == repl["slug"] for x in q["items"]):
        q["items"].append(repl)
    for x in q["items"]:
        if x.get("slug") == repl["slug"]:
            x["slot"] = item["slot"]
            x["status"] = "pending"
    # 坏条目让出 slot（只留审计），否则下一次调度又会先捞到它、再降级一遍
    item["slot"] = None
    item["note"] = ((item.get("note") or "") + f"｜QUEUE_BROKEN，slot 由 {repl['slug']} 顶替").strip("｜")
    _save_queue(qpath, q)
    print(f"QUEUE_FALLBACK slot -> {repl['slug']}（{rmb:.1f}MB），原条目记 blocked", flush=True)
    return repl


def precheck(qpath):
    """17:50 只读预检：不发布、不改队列，只回答「今晚的队列能不能发出去」。"""
    q = json.load(open(qpath, encoding="utf-8"))
    good, bad = [], []
    pending_only = []   # 2026-12-14 CFO：预期内「待渲」不当"坏"，分开报，别让日志看起来像事故
    for it in q["items"]:
        # rejected = Owner/质检判死，不占槽也不许算「可发」（2026-12-07：12-08 三条判死后
        # precheck 仍报 3 条可发，09:00/12:30/21:00 实际无条目，属于静默空档）
        # 2026-12-15：published_partial 也要跳过（已发出但缺平台）——否则 precheck 会把
        # "已发 2 条（缺视频号）" 再算成"可发 2 条"，且到期检查被判 OK（假通过）
        if it.get("status") in ("published", "published_partial", "failed", "blocked", "cancelled", "rejected", "deferred"):
            if it.get("status") == "published_partial":
                print(f"PARTIAL slot={it.get('slot')} {it.get('slug')}（已发但缺平台；补发走发布班）")
            if it.get("status") == "deferred":
                print(f"DEFERRED slot={it.get('slot')} {it.get('slug')}（延期不发；不计可发/不计空槽/不计到期未 ready）")
            continue
        ok, mb, why = item_file_state(ROOT, it)
        print(f"{'OK' if ok else 'BROKEN'} slot={it['slot']} {it['slug']} {mb:.1f}MB {why}".rstrip())
        # 2026-12-15 值班：precheck 只查文件存在、不查 qc → v14 只有 final 被算「可发」
        # 整改：文件在也要过 QC（复用 gate_align.check_one 的判据：qc 存在/新于 final/fails/human）
        if ok:
            try:
                import importlib.util as _ilu
                _sp = _ilu.spec_from_file_location("gate_align", os.path.join(ROOT, "scripts", "gate_align.py"))
                _ga = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_ga)
                _f, _w = _ga.check_one(it["slug"], it)
            except Exception as e:
                _f = [f"GATE_ALIGN_ERR {str(e)[:80]}"]; _w = []
            _f = [x for x in _f if not x.startswith(("VO_QC", "MISSING_SOURCES", "SHORT_TITLE"))]
            if _f:
                print(f"  → QC 未过：{_f[0][:90]}")
                if str(it.get("status") or "") == "ready":
                    bad.append(it["slug"])          # 已标 ready 却过不了 QC = 真问题
                else:
                    pending_only.append(it["slug"])  # 还在 pending（待渲/待签）→ 不算坏
                repl, _ = pick_fallback(q, it, ROOT)
                print(f"  → 备用：{repl['slug'] if repl else '无'}")
                continue
            good.append(it)
        else:
            # 待渲 = 条目 status=pending 且成片/qc 尚未产出（今晚要渲的片）
            if str(it.get("status") or "") == "pending" and not os.path.exists(
                    os.path.join(ROOT, "content", "output", it["slug"], "final.mp4")):
                pending_only.append(it["slug"])
            else:
                bad.append(it["slug"])
            repl, _ = pick_fallback(q, it, ROOT)
            print(f"  → 备用：{repl['slug'] if repl else '无'}")
    # 2026-12-15 CFO：exit 0 ≠ 今天能发。按时间到期检查（待渲在 08:15 可接受，08:30 就是事故）
    _now = datetime.datetime.now()
    _hm = _now.strftime("%H:%M")
    _due_slots = []
    _qday = str(q.get("day") or "")
    _tday = _now.date().isoformat()
    if _qday and _qday > _tday:
        _hm = "00:00"   # 队列是明天的：尚未到任何到期点
    if _hm >= "08:15":
        _due_slots += [1, 2]
    if _hm >= "12:30":
        _due_slots += [3]
    if _hm >= "17:50":
        _due_slots += [4, 5]
    _good_slots = {it.get("slot") for it in good}
    # 已发（含 published_partial）不算"到期未 ready"——它已发出，缺的平台由补发处理
    _sent_slots = {it.get("slot") for it in q["items"]
                   if it.get("status") in ("published", "published_partial")}
    # 2026-12-16 CFO D-20261217-03：deferred（延期不发）+ empty_slots（声明空档）都不算"到期未 ready"
    _deferred_slots = {it.get("slot") for it in q["items"] if it.get("status") == "deferred"}
    _empty_declared = set()
    for s in (q.get("empty_slots") or []):
        try:
            _empty_declared.add(int(s))
        except Exception:
            pass
    _due_unready = [sl for sl in _due_slots if sl not in _good_slots and sl not in _sent_slots
                    and sl not in _deferred_slots and sl not in _empty_declared]
    if _due_unready:
        print("PRECHECK_DUE_UNREADY 到期未 ready：slot" + ",slot".join(map(str, _due_unready)) + f"（当前 {_hm}）")
    else:
        print(f"PRECHECK_DUE 到期检查 OK（当前 {_hm}；到期槽 {_due_slots or '无'}）")

    # 已发（含 partial）也算"有内容"——不能再算空槽（否则 12:17 会报 slot1/2 空槽）
    # 2026-12-16：声明在 empty_slots 里的槽也不再报空槽（按 D-03 是计划内空档）
    slotted = {it.get("slot") for it in good} | {it.get("slot") for it in q["items"]
                                                 if it.get("status") in ("published", "published_partial")}
    empty = [s for s in (1, 2, 3, 4) if s not in slotted and s not in _empty_declared]
    if empty:
        print("PRECHECK_EMPTY 空槽 " + ",".join(f"slot{s}" for s in empty))
    if pending_only:
        print(f"PRECHECK {len(good)} 条可发 / {len(bad)} 条坏 / {len(pending_only)} 条待渲（PENDING，非故障）")
        print("PRECHECK_PENDING " + ",".join(pending_only))
    else:
        print(f"PRECHECK {len(good)} 条可发 / {len(bad)} 条坏")
    if bad:
        print("PRECHECK_FAIL " + ",".join(bad))
        sys.exit(7)
    if _due_unready:
        # 到期未 ready = 真问题（不再只是"待渲"）
        sys.exit(8)
    # 21:00 档已取消（Owner 2026-12-08 18:00 D-20261208-04）：队列里再出现 slot 4 就是排错了
    if any(x.get("slot") == 4 for x in q["items"]):
        print("WARN_SLOT4 队列里有 slot 4；2026-12-09 起 slot4 = MV，18:00 发（旧文案「21:00 档已取消」已作废）")
    print("PRECHECK_OK")

def _ego_api_retry(item, q, qpath, root, tries=None, wait=None):
    """2026-12-17 18:25 CFO P0：ego 误判（API_OK）→ 等 20–30s 直发 API 重试 1–2 次。
    返回 (ok, last_output)。可用环境变量 PUBLISH_SPH_API_BIN / EGO_RETRY_TRIES / EGO_RETRY_WAIT 做桩测。"""
    import time as _time
    tries = int(os.environ.get("EGO_RETRY_TRIES", tries or 2))
    wait = float(os.environ.get("EGO_RETRY_WAIT", wait if wait is not None else 25))
    api = os.environ.get("PUBLISH_SPH_API_BIN") or os.path.join(root, "scripts", "publish_sph_api.py")
    prof0 = q.get("profile") or item.get("profile") or "Profile 2"
    out = ""
    for i in range(max(1, tries)):
        if i:
            _time.sleep(wait)
        r = subprocess.run([sys.executable, api,
                            "--file", os.path.join(root, item["file"]),
                            "--title", item["title"], "--desc", item["desc"],
                            "--space", "sph-publish-" + str(prof0).replace(" ", ""),
                            "--profile", str(prof0),
                            "--queue", qpath, "--slug", item["slug"], "--day", q.get("day", ""),
                            "--short", str(item.get("short") or q.get("short") or "")],
                           capture_output=True, text=True, timeout=1200)
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 0 and '"ok": true' in out:
            return True, out
        print(f"API_RETRY_FAIL {i+1}/{tries}", out[-300:], flush=True)
    return False, out


def _degrade_alert_text(slot, slug, chain, ego_false):
    """2026-12-17 18:08 CFO：distinguish ego-misjudge vs real login loss (text testable)."""
    if ego_false:
        return ("【视频翻拍公司】视频号发布通道异常（ego 未返回判定；API 复检 OK，非登录失效）",
                f"slot={slot} {slug}：preflight 全部为 ego 失败（SESSION_FAIL/无判定），"
                f"`sph_api_precheck` = API_OK → **不是登录失效，无需鸣总操作**。\n"
                f"试过的 profile: {chain}\n"
                f"处理：开发部查 ego（今日 c23 同型）；发布按降级/API 重试，登录态以 API 复检为准。")
    return ("【视频翻拍公司】视频号登录失效，发布无法进行",
            f"slot={slot} {slug} 发布前 preflight 全部失败（NO_LOGIN / AUTH_FAIL）。\n"
            f"试过的 profile: {chain}\n"
            f"请扫码：https://channels.weixin.qq.com/platform\n"
            f"扫完回一句，我立刻重跑 slot={slot}")


def last_publish_utc(root, channels=None):
    """读 state/publish-channels.log 里最近一条发布时刻（UTC）。
    channels 给定时只算这些渠道（跨平台不该互相卡 2 小时间隔）。"""
    p = os.path.join(root, "state", "publish-channels.log")
    if not os.path.exists(p):
        return None
    last = None
    for raw in open(p, encoding="utf-8"):
        parts = raw.split()
        if not parts:
            continue
        try:
            t = datetime.datetime.fromisoformat(parts[0])
        except ValueError:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=datetime.timezone.utc)
        ch = parts[2] if len(parts) > 2 else ""
        if channels and ch not in channels:
            continue
        # 2026-12-17 20:48 CFO P0：**补发（离线恢复后补 sph）不算"上一次发布"**——
        # 12:30 定时任务被 10:58 的补发当成最近发布 → REFUSE_TOO_SOON 1.53h<2h → c23 没发
        # 判据：**只有「计划时点 ±10min 内」的发布才算 2h 间隔锚点**（08:30/12:30/18:00；补发/手动不在时点内）
        try:
            _loc = t.astimezone(datetime.timezone(datetime.timedelta(hours=0)))  # 都柏林冬令 = UTC
            _mins = _loc.hour * 60 + _loc.minute
            _slots = (8 * 60 + 30, 12 * 60 + 30, 18 * 60)
            _near = any(abs(_mins - m) <= 10 or abs(_mins + 1440 - m) <= 10 for m in _slots)
            if not _near:
                continue   # 不在计划时点附近 → 视为补发/手动，不作 2h 锚
        except Exception:
            pass
        if last is None or t > last:
            last = t
    return last

def _log_channel(root, slug, channel):
    import datetime
    line = f"{datetime.datetime.now(datetime.timezone.utc).isoformat()} {slug} {channel}\n"
    try:
        with open(os.path.join(root, "state", "publish-channels.log"), "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", type=int, help="发第几条（--precheck 时不需要）")
    ap.add_argument("--slots", default="", help="逗号分隔 slot，一次性同批发多条")
    ap.add_argument("--queue", default=None)
    ap.add_argument("--precheck", action="store_true", help="只读预检：查队列成片是否存在，不发布")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true", help="绕过 2 小时发布间隔硬闸")
    a = ap.parse_args()
    today = datetime.date.today().isoformat()

    # 2026-12-13 并发锁（CFO 08:42 令）：同一 slot 同一天只允许一个进程发，防「定时任务 + 人工补发」双发
    # 只对真正发布的调用加锁；--precheck / --dry / --slots 批（它会自己起子进程）不加
    if not a.precheck and not a.dry and a.slot is not None and not a.slots:
        import fcntl
        lockdir = os.path.join(ROOT, "state", "locks")
        os.makedirs(lockdir, exist_ok=True)
        lockpath = os.path.join(lockdir, f"publish-{today}-slot{a.slot}.lock")
        _lf = open(lockpath, "w")
        try:
            fcntl.flock(_lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"PUBLISH_LOCKED slot={a.slot} 另一个进程正在发这一条（{lockpath}）——已放弃，不重复发布", flush=True)
            sys.exit(12)
        _lf.write(f"{os.getpid()} {datetime.datetime.now().isoformat()}\n"); _lf.flush()

        # 幂等闸：今天已经成功发过这个 slug 就不许再发（防双发）
        _slug_guess = None
        try:
            _q = json.load(open(a.queue or os.path.join(ROOT, "content", "queue", f"{today}.json"), encoding="utf-8"))
            for _it in _q.get("items", []):
                if int(_it.get("slot", -1)) == int(a.slot):
                    _slug_guess = _it.get("slug")
        except Exception:
            pass
        if _slug_guess:
            _logp = os.path.join(ROOT, "state", "publish-channels.log")
            if os.path.exists(_logp):
                with open(_logp, encoding="utf-8") as _fh:
                    for _line in _fh:
                        if not _line.startswith(today) or _slug_guess not in _line:
                            continue
                        if any(k in _line for k in (" ui", " api", "douyin success", "xhs success")):
                            print(f"ALREADY_PUBLISHED {_slug_guess}（今天已有发布记录）——不重复发，退出。若确需重发请 --force", flush=True)
                            if not a.force:
                                sys.exit(13)
                            break

    qpath = a.queue or os.path.join(ROOT, "content", "queue", f"{today}.json")
    if not os.path.exists(qpath):
        print(f"NO_QUEUE {qpath}")
        if a.precheck:
            sys.exit(7)   # 17:50 预检：没有队列本身就是事故，别当「无排期」静默放过
        return
    if a.precheck:
        precheck(qpath); return
    if a.slot is None and not a.slots:
        sys.exit("--slot 必填（或用 --precheck）")
    if a.slots:
        sl=[int(x) for x in a.slots.split(",") if x.strip()]
        rc=0
        for k,slc in enumerate(sl):
            cmd=[sys.executable, os.path.abspath(__file__),"--slot",str(slc),"--force"] + (["--dry"] if a.dry else [])
            if a.queue: cmd += ["--queue", a.queue]
            print(f"=== BATCH {k+1}/{len(sl)} slot={slc}", flush=True)
            r=subprocess.run(cmd)
            rc = r.returncode or rc
            if k < len(sl)-1: time.sleep(20)
        sys.exit(rc)
    q = json.load(open(qpath, encoding="utf-8"))
    item = next((x for x in q["items"] if x["slot"] == a.slot), None)
    if not item:
        print(f"NO_ITEM slot={a.slot}"); return
    if item.get("status") == "published":
        print(f"ALREADY {item['slug']}"); return
    if item.get("status") == "deferred":
        # 2026-12-16 CFO D-20261217-03：deferred＝本档不发（longform-02 延期）。
        # 必须在 _qc_gate 之前拦：旧逻辑只认 published/failed，deferred 会掉进 QC 闸
        # （--slots 4,5 时被报 QC_STALE 假失败；若 qc 被重签还会误发）。
        print(f"DEFERRED {item['slug']}（队列标 deferred＝本档不发；不尝试、不换片）"); return
    # QC 闸门（2026-12-08 立）：没签核、机检 FAIL、或 QC 记录比成片旧，一律不发。
    # 背景：12-07 夜间班自己出片自己判合格，变脸/黑尾/12 段同一机位全放过。
    _qc_gate(item)

    if item.get("status") == "failed":
        print(f"PREV_FAILED {item['slug']}（等人工处理）"); return
    # MV 停线硬闸：停线期间不许任何 slug 以 mv 开头的条目占用发布槽
    if mv_stopped(ROOT) and str(item.get("slug") or "").startswith("mv"):
        print(f"MV_BLOCKED slot={a.slot} {item['slug']}：MV 线停线中（state/mv-stop.flag），拒绝发布")
        sys.exit(3)
    # 成片先验：缺失/损坏 → QUEUE_BROKEN + 记 blocked + 按 backup 降级，没有备用就 exit 7（next-plan 第 3 条）
    item = ensure_playable(q, qpath, item)
    # 发布硬闸（2026-12-01，next-plan 第 1 条）：上一条发出后 2 小时内拒绝发下一条。
    # 11-30 三条在 134 秒内发完（12:22:17 / 12:23:19 / 12:24:29），等于同一波流量切成三份：
    # 播放 1,054 / 679 / 562，合计 2,295 ≈ 前一天两条之和 2,251。这条验收连挂 4 天，不再靠人排班。
    if not a.force:
        lp = last_publish_utc(ROOT, ("api", "ui"))   # 只看视频号自己的发布
        if lp:
            gap = (datetime.datetime.now(datetime.timezone.utc) - lp).total_seconds() / 3600.0
            if gap < MIN_GAP_H:
                print(f"REFUSE_TOO_SOON 上一条 {lp.isoformat()} 距今 {gap:.2f}h < {MIN_GAP_H:g}h，"
                      f"拒绝发布 {item['slug']}（--force 可绕过，但当日复盘判红）")
                sys.exit(5)
    # 发布前硬校验（2026-12-03 事故修复）：文件不存在 = 明确失败，不静默 pending。
    # 12-02 事故：slot3/slot4 指向 final.mp4 但目录里只有 final-v1.2.mp4，
    # 脚本只打印、不改状态、不告警，队列永远 pending，复盘才发现少发两条。
    fpath0 = os.path.join(ROOT, item["file"])
    if not a.dry and not os.path.exists(fpath0):
        msg = (f"GUARD_NO_FILE {item['slug']} 缺失 {item['file']}；"
               f"该目录现有：{sorted(os.listdir(os.path.dirname(fpath0)))[:8] if os.path.isdir(os.path.dirname(fpath0)) else '目录不存在'}")
        print(msg)
        try:
            import subprocess as _sp
            _sp.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                     "--subject", "【视频翻拍公司】发布失败：文件缺失",
                     "--body", msg + f"\n\nslot={a.slot} 队列未改状态，请人工处理。"],
                    timeout=120)
        except Exception as e:
            print("邮件失败:", str(e)[:80])
        item["status"] = "failed"
        item["note"] = (item.get("note") or "") + "｜GUARD_NO_FILE 文件缺失"
        idx = [x for x in q["items"] if x.get("slug") == item.get("slug")]
        for x in idx: x["status"] = "failed"
        json.dump(q, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        sys.exit(6)
    # 空文件也算缺失
    if not a.dry and os.path.getsize(fpath0) < 1024:
        print(f"GUARD_EMPTY_FILE {item['slug']} 文件小于 1KB")
        sys.exit(6)

    # 视频号优先走 API 直发（5 步 HTTP，不依赖页面渲染）；失败再回退浏览器
    # 视频号单分片上传对 >5MB 的文件会 PART_FAIL 404 -5202037；超过就压一版再发
    fpath = os.path.join(ROOT, item["file"])
    if os.path.exists(fpath) and os.path.getsize(fpath) > 5 * 1024 * 1024 and not a.dry:
        # 按 slug 命名，禁用 basename（final.mp4 会让所有条目撞同一个文件，2026-12-02 事故）
        small = os.path.join(ROOT, "content", "output", "pub", f"{item['slug']}.mp4")
        os.makedirs(os.path.dirname(small), exist_ok=True)
        print(f"AUTO_SHRINK {os.path.getsize(fpath)//1024//1024}MB -> {small}", flush=True)
        # 2026-12-31 修：单分片上限 5MB；旧 crf26/720p 对 72s 长片仍 11.35MB → PART_FAIL 404 -5202037。
        # 改阶梯压缩取 ≤4.6MB（scripts/sph_shrink.py）。
        try:
            from sph_shrink import shrink as _sph_shrink
            _dst, _sz = _sph_shrink(fpath, small, lambda m: print(m, flush=True))
        except Exception as _e:
            print(f"AUTO_SHRINK_FAIL {_e}", flush=True)
            _dst, _sz = None, 0
        if _dst and _sz:
            print(f"AUTO_SHRINK_OK {_sz/1024/1024:.2f}MB（≤5MB 单分片）", flush=True)
            # 浅拷贝：后续 status/note/published_at 写在这里，落盘队列前必须 _sync_queue_item(q, item)
            item = {**item, "file": os.path.relpath(_dst, ROOT)}

    if q["platform"] == "sph" and not a.dry:
        prof0 = q.get("profile") or item.get("profile") or "Profile 2"
        space = "sph-publish-" + str(prof0).replace(" ", "")
        api_script = os.path.join(ROOT, "scripts", "publish_sph_api.py")
        if os.path.exists(api_script):
            print(f"PUBLISH_API slot={a.slot} sph {item['slug']}", flush=True)
            rc = subprocess.run([sys.executable, api_script,
                                 "--file", os.path.join(ROOT, item["file"]),
                                 "--title", item["title"], "--desc", item["desc"],
                                 "--space", space,
                                 "--profile", str(prof0),
                                 "--queue", qpath, "--slug", item["slug"],
                                 "--day", q.get("day", ""),
                                 # 2026-12-14 值班 P0：queue.short 没传到 API → 短标题退化成 title[:16]
                                 # （含全角标点、截断数字；UI 回退路径还会被 _BAD_UI_CHARS 拒）
                                 "--short", str(item.get("short") or q.get("short") or "")],
                                capture_output=True, text=True, timeout=1200)
            aout = (rc.stdout or "") + (rc.stderr or "")
            if rc.returncode == 0 and '"ok": true' in aout:
                print("OK_API", item["slug"]); print(aout[-400:])
                _log_channel(ROOT, item["slug"], "api")
                # 2026-12-14 修（值班 12:40 报）：api 路径只写 publish-channels.log，不写 ledger
                # → 按 ledger 判「sph 发没发」会误判（grease / c20 都缺 channels 行）；补一次幂等写入
                try:
                    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "record_publish.py"),
                                    "--slug", item["slug"], "--platform", "sph", "--status", "success",
                                    "--title", item.get("title", ""), "--day", q.get("day", "")],
                                   capture_output=True, text=True, timeout=120)
                except Exception as e:
                    print(f"LEDGER_RECORD_WARN {e}", flush=True)
                try:
                    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "upload_assets.py"),
                                    "--day", q.get("day", "")], timeout=300)
                except Exception as e:
                    print("ASSETS_FAIL", e)
                st = verify_publish_fields(item["slug"])
                # 2026-12-21 P1（发布班建议）：fields missing 时**仍继续 fanout dy/xhs**（防「sph 成功、dy/xhs 未发」半发），
                # 告警 + fanout 完成后仍以 exit 6 标记；不再在 fanout 前退出。
                _fm = st != "ok"
                if _fm:
                    print(f"PUBLISH_FIELDS_MISSING {item['slug']}（渠道/版本未落库，已试 sync_versions 仍缺）→ 继续 fanout 防半发", flush=True)
                    try:
                        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                                        "--subject", "PUBLISH_FIELDS_MISSING（已继续 fanout）",
                                        "--body", f"{item['slug']} fields={st}；sph 已发，继续 dy/xhs fanout"], timeout=120)
                    except Exception as _e:
                        print("ALERT_SKIP", str(_e)[:80], flush=True)
                else:
                    print("FIELDS_OK", item["slug"])
                fanout_platforms(item, q)
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sync_company.py")],
                               capture_output=True, text=True, timeout=180)
                if _fm:
                    sys.exit(6)
                return
            print("API_FAIL 回退浏览器", aout[-400:], flush=True)

    cmd = [sys.executable, os.path.join(ROOT, "scripts", "publish_platform.py"),
           q["platform"], "--file", os.path.join(ROOT, item["file"]),
           "--title", item["title"], "--desc", item["desc"]]
    prof = q.get("profile") or item.get("profile")
    # 主账号失败时按 fallback_profiles 依次尝试（运营者账号）
    chain = [prof] if prof else []
    for fb in q.get("fallback_profiles", []):
        if fb and fb not in chain: chain.append(fb)
    chosen = None
    _ego_only = True   # 2026-12-17 18:08 CFO：**区分 ego 不可用 vs 真登录失效**（今天第 2 次误判）
    for pr in chain:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "preflight_sph.py"),
                            "--profile", pr], capture_output=True, text=True, timeout=240)
        if r.returncode == 0:
            chosen = pr; break
        _o = (r.stdout or "")
        if r.returncode == 3 or "EGO_ERR" in _o:
            print(f"PREFLIGHT_EGO {pr}: {_o.strip()[:80]}", flush=True)
        else:
            _ego_only = False
            print(f"PREFLIGHT_FAIL {pr}: {_o.strip()[:80]}", flush=True)
    _ego_false = False
    if not chosen and _ego_only:
        try:
            _pc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sph_api_precheck.py")],
                                 capture_output=True, text=True, timeout=120)
            if "API_OK" in ((_pc.stdout or "") + (_pc.stderr or "")):
                _ego_false = True
                print("EGO_FALSE_ALARM API_OK（ego 误判；API 通道可用）→ 不叫扫码、不按登录失效处理", flush=True)
        except Exception as _e:
            print("API_PRECHECK_ERR", str(_e)[:80], flush=True)
    if not chosen and _ego_false and not a.dry:
        # 2026-12-17 18:25 CFO P0：**ego 误判（API_OK）→ 等 20–30s 直发重试 1–2 次；成功不降级**
        _ok_retry, _o2 = False, ""
        try:
            _ok_retry, _o2 = _ego_api_retry(item, q, qpath, ROOT)
        except Exception as _e5:
            print("API_RETRY_ERR", str(_e5)[:120], flush=True)
        if _ok_retry:
            try:
                print("OK_API_RETRY", item["slug"], flush=True)
                _log_channel(ROOT, item["slug"], "api")
                try:
                    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "record_publish.py"),
                                    "--slug", item["slug"], "--platform", "sph", "--status", "success",
                                    "--title", item.get("title", ""), "--day", q.get("day", "")],
                                   capture_output=True, text=True, timeout=120)
                except Exception as _e3:
                    print("LEDGER_RECORD_WARN", str(_e3)[:80], flush=True)
                try:
                    fanout_platforms(item, q)
                except Exception as _e4:
                    print("FANOUT_WARN", str(_e4)[:80], flush=True)
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sync_company.py")],
                               capture_output=True, text=True, timeout=180)
                print("EGO_FALSE_ALARM_RECOVERED 未降级（API 重试成功）", flush=True)
                return
            except Exception as _e6:
                print("RECOVER_ERR", str(_e6)[:100], flush=True)
        print("API_RETRY_FAIL_ALL", _o2[-300:], flush=True)
    if not chosen:
        print("NO_LOGIN 所有 profile 均未登录" if not _ego_false else "EGO_ERR 所有 profile 的 ego 均未返回判定（API 复检 OK）", flush=True)
        # 2026-12-11：登录失效必须立刻告警（鸣总假期口径 D-20261211-09：登录失效也算叫醒条件）
        try:
            import subprocess as _sp
            _sub, _body = _degrade_alert_text(a.slot, item["slug"], chain, _ego_false)
            _sp.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                     "--level", "urgent", "--subject", _sub, "--body", _body], timeout=120)
            print("AUTH_ALERT_SENT", flush=True)
        except Exception as e:
            print("告警失败:", str(e)[:80], flush=True)

        # 2026-12-13 假期降级（CFO 18:12 令，policy: publish.degrade_on_sph_fail）
        # sph 挂掉不 abort 整批：继续把该条降级发到 dy + xhs，并响亮标记
        _deg = False
        try:
            _pol = open(os.path.join(ROOT, "state", "policy.yaml"), encoding="utf-8").read()
            _deg = "degrade_on_sph_fail: true" in _pol
        except Exception:
            _deg = False
        if _deg:
            print(("SPH_SKIPPED EGO_FALSE_ALARM（API 复检 OK；ego 误判）降级发 dy+xhs" if _ego_false
                   else "SPH_SKIPPED AUTH_FAIL 降级发 dy+xhs"), flush=True)
            _fan = fanout_platforms(item, q) or {}   # 内部有 DUP 检查，不会重复发
            # 2026-12-15 修：告警/队列 note 按实际结果写（slot1 曾 xhs 失败但文案写「已发抖音+小红书」）
            _got = [n for p, n in (("douyin", "抖音"), ("xhs", "小红书")) if _fan.get(p) is True]
            _miss = [n for p, n in (("douyin", "抖音"), ("xhs", "小红书")) if _fan.get(p) is False]
            _fan_txt = ("已降级发" + "+".join(_got)) if _got else "降级发布未成功"
            _miss_txt = ("；" + "+".join(_miss) + "失败") if _miss else ""
            item["status"] = "published_partial"
            _why = ("缺视频号(ego 重试仍败；API 复检曾 OK)" if _ego_false else "缺视频号(300342)")
            item["note"] = ((item.get("note") or "") + f"｜{_why}，{_fan_txt}{_miss_txt}，待补 sph").strip("｜")
            item["published_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
            # 2026-12-15 补缺口：降级也要有中台行，扫后 finalize_pi 才能 PATCH（否则 FINALIZE_NO_ROW）
            try:
                ensure_company_partial(q, item, [p for p in ("douyin", "xhs") if _fan.get(p) is True])
            except Exception as e:
                print(f"COMPANY_ROW_ENSURE_FAIL {item['slug']} {e}", flush=True)
            _sync_queue_item(q, item)   # 浅拷贝状态回写原队列项（2026-12-15 事故）
            json.dump(q, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            try:
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                                "--level", "urgent",
                                "--subject", (f"【缺视频号·ego 重试仍败】{item['slug']} 已降级发布" if _ego_false
                                              else f"【缺视频号】{item['slug']} 已降级发布"),
                                "--body", (f"slot={a.slot} {item['slug']}\n"
                                           + ("ego 重试仍败（API 复检曾 OK；**不是登录失效**，无需鸣总操作）" if _ego_false
                                              else "视频号 300342 失效")
                                           + f"，{_fan_txt}{_miss_txt}，队列标 published_partial\n"
                                           f"补 sph：python3 scripts/publish_all.py --slot {a.slot} --platforms sph")],
                               timeout=120)
            except Exception:
                pass
            print(f"PARTIAL {item['slug']}（{_fan_txt}{_miss_txt}，sph 待补）", flush=True)
        return
    cmd += ["--profile", chosen]
    print(f"USING_PROFILE {chosen}", flush=True)
    # 2026-12-11 修：--dry 绝不能写发布日志（旧代码先写后判，会把「上次发布」推进 → 触发 2h 间隔误判）
    if a.dry:
        print("DRY", " ".join(cmd)); return
    _log_channel(ROOT, item["slug"], "ui")
    print(f"PUBLISH slot={a.slot} {q['platform']} {item['slug']}", flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    out = (r.stdout or "") + (r.stderr or "")
    ok = '"ok": true' in out or '"ok":true' in out
    if ok:
        item["status"] = "published"
        item["published_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        _sync_queue_item(q, item)   # 浅拷贝状态回写原队列项（2026-12-15 事故）
        json.dump(q, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        # 2026-12-13：platforms 必须 GET-merge 再 PATCH，直接写 [sph] 会把已发的 dy/xhs 抹掉
        _plats = []
        try:
            _cur = json.load(urllib.request.urlopen(f"{PI}", timeout=10))
            _row = next((x for x in _cur.get("items", []) if x.get("slug") == item["slug"]), None)
            if _row:
                _plats = _row.get("platforms") or []
                if isinstance(_plats, str):
                    _plats = json.loads(_plats)
        except Exception:
            _plats = []
        if q["platform"] not in _plats:
            _plats.append(q["platform"])
        r1 = patch_pi(item["slug"], {"status": "published", "platforms": _plats,
                                     "published_at": item["published_at"]})
        if r1 != "ok":
            ok2 = register_pi(q["day"], q["platform"], item, item["published_at"])
            print("PI_REGISTER", item["slug"], "ok" if ok2 else "fail", f"(patch={r1})")
        print("OK", item["slug"]); print(out[-300:])
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "log_cost.py"),
                            "--slug", item["slug"], "--day", q.get("day", "")], timeout=60)
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "upload_assets.py"),
                            "--day", q.get("day", "")], timeout=300)
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sync_publish_events.py"),
                            "--day", q.get("day", "")], timeout=120)
        except Exception as e:
            print("COST_LOG_FAIL", e)
        st = verify_publish_fields(item["slug"])
        _fm = st != "ok"
        if _fm:
            print(f"PUBLISH_FIELDS_MISSING {item['slug']}（渠道/版本未落库）→ 继续 fanout 防半发", flush=True)
            try:
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                                "--subject", "PUBLISH_FIELDS_MISSING（已继续 fanout）",
                                "--body", f"{item['slug']} fields={st}；继续 dy/xhs fanout"], timeout=120)
            except Exception as _e:
                print("ALERT_SKIP", str(_e)[:80], flush=True)
        else:
            print("FIELDS_OK", item["slug"])
        fanout_platforms(item, q)
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sync_company.py")],
                       capture_output=True, text=True, timeout=180)
        if _fm:
            sys.exit(6)
    else:
        item["status"] = "failed"; item["last_error"] = out[-400:]
        _sync_queue_item(q, item)   # 浅拷贝状态回写原队列项（2026-12-15 事故）
        json.dump(q, open(qpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("FAIL", item["slug"]); print(out[-600:])

if __name__ == "__main__":
    main()
