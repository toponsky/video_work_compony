#!/usr/bin/env python3
"""发布后 12h 播放快照（CFO D-20261216-04：上线 12h 视频号播放 <100 → 停该片/形态/方向）。

背景：现有采集 05:00/05:10/21:50 → 拿不到「上线后 12h」那个点；本脚本在 20:35 / 00:35 / 06:10 跑，
把「已到 12h」的条目快照进 state/views-12h.jsonl（每 slug 一次，不重复写）。

用法：python3 scripts/views_12h_snapshot.py [--dry] [--min-hours 11.5]
数据源：state/publish-ledger.json 的 **channels（视频号）首次发布时刻**（缺则回退任意平台）+ /api/company views（=视频号）
"""
import argparse
import datetime
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(ROOT, "state", "publish-ledger.json")
OUT = os.path.join(ROOT, "state", "views-12h.jsonl")
API = "http://192.168.178.132:8080/api/company"


def parse(ts):
    ts = str(ts or "").replace("Z", "")
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"):
        try:
            return datetime.datetime.fromisoformat(ts.split("+")[0])
        except Exception:
            continue
    return None


def first_publish():
    d = json.load(open(LEDGER, encoding="utf-8")).get("items") or {}
    out = {}
    # 2026-12-16 CFO：first_publish 必须是 **视频号（channels）的首次发布时刻**，不是 dy/xhs
    # （ledger 里 platform 值：channels = 视频号；douyin / xhs 另列）→ 只取 channels；缺则回退任意平台最早
    pick = {}
    fallback = {}
    for _k, v in d.items():
        ts = parse(v.get("at"))
        s = v.get("slug")
        if not ts or not s:
            continue
        if s not in fallback or ts < fallback[s]:
            fallback[s] = ts
        if v.get("platform") == "channels" or v.get("platform") == "sph":
            if s not in pick or ts < pick[s]:
                pick[s] = ts
    out = dict(fallback)
    out.update(pick)
    return out


def sph_state_from_rc(rc, out=""):
    """2026-12-17 18:28 CFO P0：**按退出码判 sph 三态**（文本判据已过时：真登录失效=exit2 "LOGIN_REQUIRED"，ego=exit3 "EGO_ERR"）。
    返回 (ok, note)。**凡 rc!=0 一律不算 OK**（快照 SKIP，不写 jsonl）。"""
    if rc == 0:
        return True, ""
    if rc == 2:
        return False, "sph 300342"
    if rc == 3:
        return False, "ego 不可用"
    return False, "preflight 失败"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--no-collect", action="store_true", help="stale 时不要自动补采（测试/只读用）")
    ap.add_argument("--min-hours", type=float, default=11.5, dest="min_hours")
    ap.add_argument("--max-hours", type=float, default=14.0, dest="max_hours",
                    help="只抓 11.5–14h 窗口内的（真 12h 快照；更老的已不可回溯，记未核）")
    a = ap.parse_args()
    # 2026-12-17 00:28 值班：**sph 300342 期间不要拿 /api/company 的旧数当 12h 值**（会记成 0/旧值）
    # → 先 preflight；sph 失效 → 记「未核（sph 300342）」并跳过（不写 jsonl，避免假数据触发 <100 判）
    _sph_ok = True
    _sph_note = ""
    try:
        import subprocess as _sp
        _r = _sp.run([os.sys.executable, os.path.join(ROOT, "scripts", "preflight_sph.py")],
                     capture_output=True, text=True, timeout=120)
        _o = (_r.stdout or "") + (_r.stderr or "")
        # 2026-12-17 18:27 发布班：**按退出码判**（真 300342 → exit2 LOGIN_REQUIRED；ego 无判定 → exit3 EGO_ERR；两者都不含 "300342"/"ERROR" 文本）
        _sph_ok, _sph_note = sph_state_from_rc(_r.returncode, _o)
        if not _sph_ok and _r.returncode == 3:
            # ego 不可用 → 再看 API：API_OK 仅记「ego；API_OK」，**仍不写快照**（数据不可信）
            try:
                _pc = _sp.run([os.sys.executable, os.path.join(ROOT, "scripts", "sph_api_precheck.py")],
                              capture_output=True, text=True, timeout=120)
                if "API_OK" in ((_pc.stdout or "") + (_pc.stderr or "")):
                    _sph_note = "ego 不可用（API_OK）"
            except Exception:
                pass
    except Exception as e:
        # 2026-12-17 18:45 CFO：**fail-open 改 fail-closed**（preflight 超时/异常绝不能被当 OK 写旧数快照）
        _sph_ok = False
        _sph_note = f"preflight 异常（未核）{str(e)[:40]}"
    if not _sph_ok:
        now0 = datetime.datetime.now()
        _log = os.path.join(ROOT, "state", "views-12h.log")
        try:
            with open(_log, "a", encoding="utf-8") as f:
                f.write(f"{now0.isoformat(timespec='seconds')}\tsnapped=0\twindow={a.min_hours}-{a.max_hours}h\t slugs=UNVERIFIED_SPH_DOWN({_sph_note})\n")
        except Exception:
            pass
        print(f"SKIP_SPH_DOWN（{_sph_note}）→ 本轮记「未核」，不写 views-12h.jsonl（不用旧数冒充 12h）")
        return 0
    fp = first_publish()
    try:
        comp = json.load(urllib.request.urlopen(API, timeout=20)).get("items") or []
    except Exception as e:
        print("COMPANY_API_FAIL", e)
        comp = []
    seen = set()
    if os.path.exists(OUT):
        for line in open(OUT, encoding="utf-8"):
            try:
                seen.add(json.loads(line)["slug"])
            except Exception:
                pass
    now = datetime.datetime.now()

    def _scan(comp_):
        rows_, stale_ = [], []
        for it in comp_:
            s = it.get("slug")
            if not s or s in seen or s not in fp:
                continue
            hrs = (now - fp[s]).total_seconds() / 3600.0
            if hrs < a.min_hours or hrs > a.max_hours:
                continue
            # 2026-12-18 CFO D-20261218-01⑤①：**数据过期门禁**——item.updated_at > 2h 前 → 记「未核（数据过期 Nh）」
            # 不写 12h 数、不判正常/异常（本轮 15:33 旧数据被当 07:16 判点素材）
            _age = None
            try:
                _u = str(it.get("updated_at") or "").replace("Z", "+00:00")
                _ud = datetime.datetime.fromisoformat(_u)
                if _ud.tzinfo is not None:
                    _ud = _ud.astimezone().replace(tzinfo=None)
                _age = (now - _ud).total_seconds() / 3600.0
            except Exception:
                pass
            if _age is not None and _age > 2.0:
                stale_.append((s, round(_age, 1), it.get("views")))
                continue
            rows_.append((s, it.get("title"), round(hrs, 1), it.get("views"), fp[s].isoformat(timespec="seconds"), _age))
        rows_.sort(key=lambda x: x[2])
        return rows_, stale_
    rows, stale = _scan(comp)
    # 2026-12-19 01:47 CFO：**stale 时先补采再快照**（采集 05:00/21:50 与快照 20:35/00:35/01:45/03:50 错位）
    if stale and not a.dry and not getattr(a, 'no_collect', False):
        print('STALE_SKIP -> 先补采', stale, flush=True)
        try:
            import subprocess as _spc
            _rc = _spc.run([os.sys.executable, os.path.join(ROOT, 'scripts', 'collect_retry.py'), '--days', '2'],
                           capture_output=True, text=True, timeout=600)
            print('COLLECT_RETRY rc=', _rc.returncode, (_rc.stdout or '')[-200:], flush=True)
        except Exception as _e:
            print('COLLECT_RETRY_ERR', str(_e)[:120], flush=True)
        try:
            comp = json.load(urllib.request.urlopen(API, timeout=20)).get('items') or []
        except Exception as _e:
            print('COMPANY_API_FAIL2', _e)
        rows, stale = _scan(comp)
        if stale:
            print('STILL_STALE', stale, flush=True)
    if stale:
        print("STALE_SKIP", stale)
        try:
            import subprocess as _sp2
            _sp2.run([os.sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "normal",
                      "--subject", "12h 快照数据过期（未核）",
                      "--body", "item.updated_at > 2h 前，未写 12h 数/未判正常异常：" + ",".join(f"{x[0]}({x[1]}h)" for x in stale[:8])],
                     timeout=120, capture_output=True)
        except Exception:
            pass
    for r in rows:
        print("SNAP", r)
        if not a.dry:
            with open(OUT, "a", encoding="utf-8") as f:
                f.write(json.dumps({"slug": r[0], "title": r[1], "hours": r[2], "views": r[3],
                                    "first_publish": r[4], "data_age_h": (round(r[5], 1) if r[5] is not None else None),
                                    "snapshot_at": now.isoformat(timespec="seconds")},
                                   ensure_ascii=False) + "\n")
    # 2026-12-16 CFO：**NO_NEW 也要留一行**（别静默 —— 让人知道"这轮没新片"，不是脚本坏了）
    _log = os.path.join(ROOT, "state", "views-12h.log")
    try:
        with open(_log, "a", encoding="utf-8") as f:
            f.write(f"{now.isoformat(timespec='seconds')}\t"
                    f"snapped={len(rows)}\twindow={a.min_hours}-{a.max_hours}h\t"
                    f"slugs={','.join(r[0] for r in rows) if rows else 'NO_NEW'}"
                    + (f"\tstale={','.join(f'{x[0]}({x[1]}h)' for x in stale)}" if stale else "") + "\n")
    except Exception:
        pass
    if not rows:
        print("NO_NEW_12H_SNAPSHOT（已在 state/views-12h.log 记一行）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
