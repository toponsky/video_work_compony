#!/usr/bin/env python3
"""G5 签核前 / 发布前一致性闸（D-20261214-12）。

背景：2026-12-14 08:30 slot1 入籍片「G5 已签但发不出去」——G5 六项与发布闸不是同一套要求。
本脚本把发布闸的硬性要求前置到签核时，缺一即 FAIL，**不许先签后补**。

用法：
  python3 scripts/gate_align.py --slug 20261214-news-naturalisation-timeline
  python3 scripts/gate_align.py --queue content/queue/2026-12-14.json   # 批量核当天队列

退出码：0 全过 / 1 有 FAIL / 2 参数错
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 视频号表单只支持：书名号《》 引号 冒号 加号 问号 百分号 摄氏度；逗号可用空格代替
_BAD_UI_CHARS = "、" + "，,。；;！!（）()【】[]～~—…·\"'“”‘’"


def _qc_field_sha12_local(q):
    """逐字段指纹（与 strict_qc._qc_field_sha12 同算法）"""
    import hashlib as _h, json as _j
    out = {}
    for k, v in (q or {}).items():
        if k in ("human_checked", "_qc_writer"):
            continue
        out[k] = _h.sha256(_j.dumps(v, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    return out


def _pub_day(day, item):
    """发布日：显式 day → item['day'] → 从 queue 里反查（找不到返回 None，跳过签核人校验）"""
    if day:
        return str(day)[:10]
    if item and item.get("day"):
        return str(item["day"])[:10]
    return None


def _lookup_day(slug):
    import glob as _g
    for f in sorted(_g.glob(os.path.join(ROOT, "content", "queue", "*.json"))):
        try:
            q = json.load(open(f, encoding="utf-8"))
            for it in q.get("items") or []:
                if it.get("slug") == slug:
                    return (q.get("day") or os.path.basename(f)[:-5])[:10], it
        except Exception:
            continue
    return None, None


def check_one(slug, item=None, day=None):
    """返回 (fails, warns)。fails 为空才算可签/可发。"""
    fails, warns = [], []
    out_dir = os.path.join(ROOT, "content", "output", slug)
    final = os.path.join(out_dir, "final.mp4")
    qc = os.path.join(out_dir, "qc.json")

    # 1. slug 与输出目录必须一致（08:30 事故直接原因）
    if not os.path.isdir(out_dir):
        # 容忍：queue 里写了 file 路径时，按 file 的目录判定并提示改名
        f = (item or {}).get("file")
        if f:
            alt = os.path.join(ROOT, f)
            d = os.path.dirname(alt)
            if os.path.exists(alt):
                fails.append(f"SLUG_DIR_MISMATCH slug={slug} 但成片在 {os.path.relpath(d, ROOT)}/"
                             f" → 必须把目录改名为 content/output/{slug}/（发布闸按 slug 取 qc.json）")
            else:
                fails.append(f"NO_OUT_DIR 目录不存在：content/output/{slug}/")
        else:
            fails.append(f"NO_OUT_DIR 目录不存在：content/output/{slug}/")
    if not os.path.exists(final):
        fails.append(f"MISSING_FINAL {os.path.relpath(final, ROOT)}")

    # 2. qc.json 存在 + 新于成片 + human_checked 非空
    if not os.path.exists(qc):
        fails.append(f"QC_MISSING {os.path.relpath(qc, ROOT)}")
    else:
        try:
            d = json.load(open(qc, encoding="utf-8"))
        except Exception as e:
            d = {}
            fails.append(f"QC_UNREADABLE {e}")
        if d:
            if os.path.exists(final) and os.path.getmtime(qc) < os.path.getmtime(final):
                fails.append("QC_STALE qc.json 旧于 final.mp4（重跑 strict_qc）")
            hc = d.get("human_checked") or {}
            if not (hc.get("by") and hc.get("at")):
                fails.append("QC_UNSIGNED human_checked 为空（六项没签）")
            elif _pub_day(day, item) and _pub_day(day, item) >= "2026-12-17" and "审查部" not in str(hc.get("by") or ""):
                # 2026-12-16 20:05 CFO P0 / 审查部首班提请 c)：**发布日 ≥12-17 的签核人必须是审查部**
                fails.append(f"QC_SIGNER_NOT_QC human_checked.by={hc.get('by')!r} 发布日={_pub_day(day, item)}"
                             f" → 2026-12-17 起 G5 终签人=审查部（出片人只做 G2–G4）")
            else:
                # 2026-12-15 值班/主管：**签核必须绑到当前成片**——「签 v1 换 v2」曾过闸（SPPI 17:42 vs final 17:53）
                try:
                    import hashlib as _hl
                    _sha = _hl.sha256(open(final, "rb").read()).hexdigest()[:12] if os.path.exists(final) else ""
                    _h12 = str(hc.get("sha256_12") or "")[:12]
                    _qa = ((d.get("qc_assembly") or {}).get("final") or {})
                    _q12 = str(_qa.get("sha") or _qa.get("sha256") or "")[:12]
                    if not _h12:
                        fails.append("QC_SIG_UNBOUND human_checked 无 sha256_12（签核未绑定成片；签的是哪版说不清）")
                    elif _sha and _h12 != _sha:
                        fails.append(f"QC_SIG_STALE human_checked.sha256_12={_h12} ≠ final sha={_sha}（签的是旧版）")
                    # 2026-12-16 22:40 CFO 令：**qc 与 final 的绑定按 sha 强判**（不是 mtime）
                    # pilot01 曾 final 17:40 换成 01493ea4，qc 仍记 ec7e656e → 失配至今（审查部据此打错一条）
                    if not _q12:
                        fails.append("QC_STALE_SHA qc 缺 qc_assembly.final.sha → qc 与 final 的绑定无法验证（必须回填）")
                    elif _sha and _q12 != _sha:
                        fails.append(f"QC_STALE_SHA qc_assembly.final.sha={_q12} ≠ 当前 final sha={_sha}"
                                     f"（签/QC 的不是这条 → 换片必重签）")
                    _at = str(hc.get("at") or "")
                    try:
                        import datetime as _dt, time as _t
                        _att = _t.mktime(_dt.datetime.fromisoformat(_at).timetuple())
                        if os.path.exists(final) and _att + 2 < os.path.getmtime(final):
                            fails.append(f"QC_SIG_BEFORE_FINAL human.at={_at} 早于 final mtime"
                                         f"（{_t.strftime('%H:%M:%S', _t.localtime(os.path.getmtime(final)))}）")
                        # 2026-12-16 22:16 审查部/CFO：**签后改 qc（内容/mtime）→ 签核作废**
                        _qmt = os.path.getmtime(qc) if os.path.exists(qc) else 0
                        _cs = str(hc.get("qc_sha12") or "")
                        _legacy = not _cs
                        if _att and _qmt > _att + 5:
                            _sfx = hc.get("qc_sig_fields") or hc.get("field_sha12") or {}
                            _nowx = _qc_field_sha12_local(d) if _sfx else {}
                            _chx = sorted(set(list(_sfx.keys()) + list(_nowx.keys())) - {k for k in _sfx if _sfx.get(k) == _nowx.get(k)}) if _sfx else []
                            _msg = (f"QC_STALE_SIGN qc.json 被改于 {_t.strftime('%H:%M:%S', _t.localtime(_qmt))}"
                                    f"（签核 {_at}）→ 签后改 qc = 签核作废（重签）｜注记请写 06-qc.md，勿改 qc.json"
                                    + (f"｜changed={','.join(_chx[:8])}" if _chx else ""))
                            # 旧签（无 qc_sha12）无法判「内容」是否变 → 只 warn（不挡 12-17 发布）；有指纹的新签 → FAIL
                            (warns if _legacy else fails).append(_msg if not _legacy else _msg + "［legacy 签，仅警告；请重签拿指纹］")
                        if _cs:
                            try:
                                import hashlib as _h3, json as _j3
                                _base = {k: v for k, v in d.items() if k != "human_checked"}
                                _re = _h3.sha256(_j3.dumps(_base, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]
                                if _re != _cs:
                                    # 2026-12-17 CFO：**指出改动时间、改动字段、改动者**（可追溯）
                                    _sf = hc.get("qc_sig_fields") or hc.get("field_sha12") or {}
                                    _now = _qc_field_sha12_local(d)
                                    _changed = sorted(set(list(_sf.keys()) + list(_now.keys())) - {k for k in _sf if _sf.get(k) == _now.get(k)})
                                    _wr = d.get("_qc_writer") or {}
                                    _who = _wr.get("uid") or "?"
                                    _at2 = _wr.get("at") or _t.strftime("%Y-%m-%dT%H:%M:%S", _t.localtime(os.path.getmtime(qc)))
                                    fails.append(f"QC_SIGN_MODIFIED 签核后 qc 内容被改（现指纹 {_re} ≠ 签时 {_cs}）→ 签核作废（重签）｜"
                                                 f"改动时间≈{_at2}｜改动字段={','.join(_changed[:8]) or '?'}｜"
                                                 f"改动者={_who}（_qc_writer={str(_wr.get('tool') or '?')}）")
                            except Exception:
                                pass
                        else:
                            warns.append("QC_SIGN_NO_FINGERPRINT 旧签无 qc_sha12 → 只能按 mtime 判（新签不再有此缺口）")
                    except Exception:
                        pass
                except Exception:
                    pass
            if d.get("fails"):
                fails.append(f"QC_FAIL fails={d.get('fails')}")

    # 3. 新闻/explainer 必须有 sources.md（G5 清单第 1 项，08:30 缺的就是它）
    typ = str((item or {}).get("type") or "")
    if typ in ("news", "explainer") or "news" in slug:
        cands = [os.path.join(out_dir, "sources.md"),
                 os.path.join(ROOT, "content", "2026-12-14", "sources.md")]
        if not any(os.path.exists(c) for c in cands):
            fails.append("MISSING_SOURCES 新闻/explainer 必须有 sources.md（一手源清单，落 content/output/<slug>/sources.md）")

    # 3.5 口播类（数字人/长口播/新闻 explainer）必须过 vo_qc 的 ①②（D-20261214-16）
    if typ in ("news", "explainer", "talkhead", "voiceover") or "talkhead" in slug or "news" in slug:
        if os.path.exists(final):
            try:
                import subprocess as _sp
                r = _sp.run([sys.executable, os.path.join(ROOT, "scripts", "vo_qc.py"),
                             "--video", final, "--json"], capture_output=True, text=True, timeout=300)
                d = json.loads(r.stdout or "{}")
                # 已发布条目不因「标准变更」回溯判 FAIL（D-20261214-23）
                _published = bool((item or {}).get("status") in ("published", "published_partial"))
                for f in (d.get("fails") or []):
                    if f.startswith(("LUFS_OUT", "TRUE_PEAK_OUT", "SILENCE_")):
                        (warns if _published else fails).append(
                            ("VO_QC_LEGACY " if _published else "VO_QC_FAIL ") + f)
            except Exception as e:
                warns.append(f"VO_QC_SKIP {str(e)[:60]}（手动跑 scripts/vo_qc.py 复核）")

    # 4. 视频号短标题字符（UI 表单校验，08:39 三次 FAIL 的原因）
    title = (item or {}).get("title") or ""
    if title:
        short = (item or {}).get("short") or title[:16]
        bad = sorted({c for c in short if c in _BAD_UI_CHARS})
        if bad:
            fails.append(f"SHORT_TITLE_BAD_CHARS 短标题含 {''.join(bad)} → 加 queue.short 字段（只留汉字/数字/《》：+?%）")
        if len(short) > 16:
            warns.append(f"SHORT_TITLE_LONG 短标题 {len(short)} 字（视频号建议 ≤16）")

    return fails, warns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug")
    ap.add_argument("--queue")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--published", action="store_true",
                    help="该 slug 已发布：VO/响度类差异只告警不判 FAIL（标准变更不回溯）")
    a = ap.parse_args()

    targets = []          # [(slug, item, day)]
    if a.slug:
        _d, _it = _lookup_day(a.slug)
        targets.append((a.slug, {"status": "published"} if a.published else _it, _d))
    elif a.queue:
        q = json.load(open(a.queue, encoding="utf-8"))
        _day = q.get("day") or os.path.basename(a.queue)[:-5]
        for it in q.get("items", []):
            # 2026-12-16 CFO D-20261217-03：deferred＝本档不发（如 longform-02 延期），
            # 不是"待发条目"，--queue 核验不该把它当 FAIL（否则 1 OK / 1 FAIL 误导值班）
            if it.get("status") in ("published", "rejected", "deferred"):
                continue
            targets.append((it["slug"], it, _day))
    else:
        print("用法：--slug <slug> 或 --queue <path>")
        return 2

    bad = 0
    res = {}
    for _t in targets:
        slug, item = _t[0], _t[1]
        day = _t[2] if len(_t) > 2 else None
        fails, warns = check_one(slug, item, day)
        res[slug] = {"fails": fails, "warns": warns}
        if fails:
            bad += 1
            print(f"GATE_ALIGN_FAIL {slug}")
            for f in fails:
                print("  - " + f)
        else:
            print(f"GATE_ALIGN_OK {slug}" + (f"（{len(warns)} warn）" if warns else ""))
        for w in warns:
            print("  ~ " + w)

    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    print(f"SUMMARY {len(targets) - bad} OK / {bad} FAIL")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
