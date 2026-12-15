#!/usr/bin/env python3
"""视频号删除单条作品（HTTP API，后台同款调用，不点界面）。

唯一合法用途
------------
发布后发现**同一条内容被重复发布**，删除多余副本（保留正本）。
禁止：删除原创内容、下架任何「觉得不好」的片子（下架 = Owner 级）、
用于规避发布失败（应修链路而不是删痕迹）、在 publish_all / publish_platform
里被自动调用（不许脚本互调）。
执行人：仅有后台权限的会话；需主管或 CFO 口头批准，并在审计里写批准人
（`--approval`）。删除属不可逆操作。

接口来自后台前端 bundle（不发散猜测）：
    deletePost(e){ return this.post({url: this.getApiUrl("delete"),
                                    data: {objectId: e}}) }
    {"name":"delete","path":"/post/post_delete"}
即 POST /micro/content/cgi-bin/mmfinderassistant-bin/post/post_delete
body: {"objectId": "<post_list 里的 objectId>"}
注意：内容接口 `/post/post_list` 返回的 objectId 是 `export/UzFf...` 形式
（与统计接口的纯数字 object_id 不同），删前请以本脚本 dry-run 打印的
`target.objectId` 为准。

护栏（2026-12-14 审查后补齐的 5 项 + 原有护栏）
----------------------------------------------
1. `--reason` 必填且非空；缺失 → 非 0 退出，不启动 ego、不写审计。
2. 审计留痕：每次执行（含 dry-run、含护栏中止）写**一行** JSON 到
   `state/audit/sph-delete-YYYYMMDD.log`（UTC 日期）。字段含 UTC 时间、
   operator/session、reason、approval、create_time、objectId、dry、
   result/aborted、desc_prefix、同前缀命中数、before/after 计数、delete 结果。
   参数校验在前，写入在后；每次执行只写一行。
3. 重复性前置校验：抓取列表后，同一 `--desc-prefix` 且与目标 createTime
   相距 ≤24h 的条目必须 ≥2 条；目标唯一 → `NOT_A_DUPLICATE` 中止。
   `--create-time` 命中多条 → `AMBIGUOUS_TARGET` 中止。
   dry-run 也会打印同前缀命中数（全量 + 24h 窗口）。
4. 单次只删 1 条；同一 `--desc-prefix` 24h 内最多删成功 2 条
   （只统计审计日志里 `dry=false`、未中止且 `delete.errCode==0` 的记录）；
   超限 → `RATE_LIMITED`，不启动 ego / 不删除。
5. 二次确认：`--yes` 必须同时给 `--confirm-object-id <id>`，且等于脚本从
   post_list 查到的目标 objectId；不符 → `CONFIRM_MISMATCH` 中止，不调用
   post_delete。dry-run 会打印目标 objectId 供二次确认。
   若同时给 `--dry` 与 `--yes`，以 `--dry` 为准（强制 dry-run）。

原有护栏保留：默认 dry-run（`--yes` 才真删）、`--desc-prefix` 必须命中目标
描述前缀否则 `DESC_PREFIX_MISMATCH`、删前/删后各拉一次 post_list 并报告
条数/是否仍在、`completeTaskSpace(keep:false)` 关闭本次打开的 tab。
接口路径与 post_delete payload 不变。

分页
----
旧版只取 `post_list` 的 pageSize=10，12-13 的目标帖排在 ~17 条之后无法定位。
现改为 pageSize=50 + `currentPage` 翻页（最多 MAX_PAGES 页，按 objectId 去重），
覆盖 12-13 旧帖；同时利用 `totalCount`/`continueFlag` 判断是否截断，并在审计里
记录 `pages/totalCount/fetched/truncated`。

用法
----
  # dry-run（默认；不删除任何内容）
  python3 scripts/sph_delete_post.py --create-time 1797150893 \\
      --desc-prefix "水壶底结了白垢" --reason "12-13 水壶重复条 dry-run 核对"

  # 真删前必须先 dry-run 记下 target.objectId，再二次确认：
  python3 scripts/sph_delete_post.py --create-time 1797150893 \\
      --desc-prefix "水壶底结了白垢" --reason "12-13 水壶重复条去重" \\
      --approval "CFO 2026-12-15 批" --operator "lead" \\
      --yes --confirm-object-id "export/UzFfBgAAxMeTbD85Sgv-kszT4DCaRVfv23ufNThsw3snfZde1A"

退出码：0 = dry-run 通过 / 真删成功且删后目标消失；1 = ego/审计/解析异常；
2 = 护栏中止（含参数缺失、RATE_LIMITED、CONFIRM_MISMATCH、NOT_A_DUPLICATE 等）。
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_AUDIT_DIR = "state/audit"
DEFAULT_PROFILE = "Profile 2"
PAGE_SIZE = 50
MAX_PAGES = 10
# 重复条判定窗口：与目标 createTime 相距 ≤24h 的同前缀条目才算「同一批次」。
DUP_WINDOW_SECONDS = 24 * 3600
# 频率闸：同一 desc 前缀 24h 内最多成功删除 2 条。
RATE_LIMIT_MAX = 2
RATE_LIMIT_WINDOW_SECONDS = 24 * 3600
EGO_TIMEOUT_SECONDS = 300

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_ABORTED = 2

JS_TMPL = r'''
const SPACE = "sph-del-" + Date.now();
const task = await taskSpace(SPACE, { profileId: __PROFILE__ });
let out = { aborted: "EGO_SCRIPT_ERROR" };
try {
  const p = task.page("p1");
  await p.goto("https://channels.weixin.qq.com/platform/post/list", { waitUntil: "domcontentloaded", timeout: 60000 }).catch(()=>{});
  await p.waitForTimeout(2500);
  out = await p.evaluate(async (cfg) => {
    const finder = localStorage.getItem("finder_username") || "";
    const api = (name) => "/micro/content/cgi-bin/mmfinderassistant-bin/post/" + name +
        "?_aid=" + crypto.randomUUID() + "&_rid=" + crypto.randomUUID() +
        "&_pageUrl=" + encodeURIComponent("https://channels.weixin.qq.com/platform/post/list");
    const common = { timestamp: String(Date.now()), _log_finder_uin: "", _log_finder_id: finder,
                     rawKeyBuff: "", pluginSessionId: null, scene: 7, reqScene: 7 };
    const call = async (name, body) => {
      const res = await fetch(api(name), { method: "POST",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      let j = null;
      try { j = await res.json(); } catch (e) {}
      return { http: res.status, errCode: j && j.errCode, errMsg: j && j.errMsg, body: j };
    };
    const norm = (it) => {
      const d = it.desc || {};
      const st = Array.isArray(d.shortTitle)
        ? (((d.shortTitle[0] || {}).shortTitle) || "")
        : (d.shortTitle || "");
      return { objectId: it.objectId, createTime: Number(it.createTime),
               short: st, desc: (d.description || "").trim() };
    };
    // pageSize=50 + currentPage 翻页；按 objectId 去重，直到 continueFlag=false /
    // totalCount 取满 / 空页 / 读到 MAX_PAGES 页。
    const listAll = async () => {
      const all = [], seen = new Set();
      let pages = 0, totalCount = null, continueFlag = null, truncated = false, listErr = null;
      for (let pg = 1; pg <= cfg.maxPages; pg++) {
        const x = await call("post_list", { pageSize: cfg.pageSize, currentPage: pg, ...common });
        pages = pg;
        if (x.errCode !== 0) {
          listErr = { http: x.http, errCode: x.errCode, errMsg: x.errMsg };
          break;
        }
        const d = (x.body && x.body.data) || {};
        if (d.totalCount != null) totalCount = d.totalCount;
        if (d.continueFlag != null) continueFlag = d.continueFlag;
        const items = (d.list || []).map(norm);
        let added = 0;
        for (const it of items) {
          if (!it.objectId || seen.has(it.objectId)) continue;
          seen.add(it.objectId); all.push(it); added++;
        }
        if (items.length === 0 || added === 0) break;
        if (continueFlag === false || continueFlag === 0) break;
        if (totalCount != null && all.length >= totalCount) break;
      }
      if (!listErr && totalCount != null && all.length < totalCount && pages >= cfg.maxPages)
        truncated = true;
      return { items: all, pages, totalCount, continueFlag, truncated, err: listErr };
    };
    const pick = (it) => ({ objectId: it.objectId, createTime: it.createTime, short: it.short });
    const prefixAll = (items) => items.filter(it => it.desc.startsWith(cfg.descPrefix));
    const dupWindow = (items, targetCt) => items.filter(
      it => it.desc.startsWith(cfg.descPrefix) &&
            Math.abs(it.createTime - targetCt) <= cfg.dupWindowSeconds);

    const before = await listAll();
    const out = {
      finder,
      list: { pages: before.pages, totalCount: before.totalCount, fetched: before.items.length,
              truncated: before.truncated, err: before.err },
      beforeCount: before.items.length,
      beforeTop: before.items.slice(0, 3).map(pick),
    };
    if (before.err) return { ...out, aborted: "POST_LIST_ERROR", error: before.err };

    const matches = before.items.filter(it => it.createTime === cfg.createTime);
    out.targetCreateTimeMatches = matches.length;
    out.samePrefixCount = prefixAll(before.items).length;
    out.samePrefixObjectIds = prefixAll(before.items).map(it => it.objectId);
    if (matches.length === 0) return { ...out, aborted: "TARGET_CREATE_TIME_NOT_FOUND" };
    if (matches.length > 1) {
      out.ambiguousTargets = matches.map(pick);
      return { ...out, aborted: "AMBIGUOUS_TARGET" };
    }

    const target = matches[0];
    // 同一批次：同前缀且与目标 createTime 相距 ≤ dupWindowSeconds。
    const dup = dupWindow(before.items, target.createTime);
    out.target = { objectId: target.objectId, createTime: target.createTime,
                   short: target.short, descHead: target.desc.slice(0, 80) };
    out.samePrefixWindowCount = dup.length;
    out.samePrefixWindowObjectIds = dup.map(it => it.objectId);
    if (!target.desc.startsWith(cfg.descPrefix))
      return { ...out, aborted: "DESC_PREFIX_MISMATCH" };
    if (dup.length < 2)
      return { ...out, aborted: "NOT_A_DUPLICATE" };

    if (cfg.dry) return { ...out, dry: true, planned: pick(target) };

    // 二次确认：--yes 必须带与目标一致的 confirmObjectId，否则绝不调用 post_delete。
    if (cfg.confirmObjectId !== target.objectId)
      return { ...out, aborted: "CONFIRM_MISMATCH", confirmObjectId: cfg.confirmObjectId };

    out.delete = await call("post_delete", { objectId: target.objectId });
    await new Promise(r => setTimeout(r, 3000));
    const after = await listAll();
    const afterMatches = after.items.filter(it => it.createTime === cfg.createTime);
    const afterDup = dupWindow(after.items, cfg.createTime);
    // 删后拉列表失败时不能把空列表当作「已删掉」：显式置 null，由 Python 判未验证。
    out.afterCount = after.err ? null : after.items.length;
    out.afterHasTarget = after.err ? null : afterMatches.length > 0;
    out.afterTargetCount = after.err ? null : afterMatches.length;
    out.afterSamePrefixWindowCount = after.err ? null : afterDup.length;
    out.afterList = { pages: after.pages, totalCount: after.totalCount,
                      fetched: after.items.length, truncated: after.truncated, err: after.err };
    out.afterTop = after.items.slice(0, 3).map(pick);
    return out;
  }, __CFG__);
} catch (e) {
  out = { aborted: "EGO_SCRIPT_ERROR", error: String(e).slice(0, 300) };
}
console.log("DEL:" + JSON.stringify(out));
try { await completeTaskSpace(task.id ?? task.taskId ?? SPACE, { keep: false }); } catch (e) {}
'''


# ---------------------------------------------------------------------------
# 纯本地辅助函数（可单测；不依赖浏览器/网络）
# ---------------------------------------------------------------------------

def utc_now():
    return datetime.now(timezone.utc)


def iso_utc(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def audit_log_path(audit_dir, dt):
    """审计日志按 UTC 日期分文件：state/audit/sph-delete-YYYYMMDD.log。"""
    return Path(audit_dir) / ("sph-delete-" + dt.astimezone(timezone.utc).strftime("%Y%m%d") + ".log")


def resolve_audit_dir(value):
    p = Path(value).expanduser()
    if p.is_absolute():
        return p
    return ROOT / p


def default_operator():
    for key in ("SPH_DELETE_OPERATOR", "DSH_OPERATOR", "USER"):
        v = (os.environ.get(key) or "").strip()
        if v:
            return v
    return "unknown"


def default_session():
    for key in ("SPH_DELETE_SESSION", "DSH_SESSION_ID"):
        v = (os.environ.get(key) or "").strip()
        if v:
            return v
    return ""


def validate_invocation(a):
    """返回 None 表示参数通过；否则返回中止码。"""
    if not (a.reason or "").strip():
        return "REASON_REQUIRED"
    if not (a.desc_prefix or "").strip():
        return "DESC_PREFIX_REQUIRED"
    if a.max_pages < 1:
        return "BAD_MAX_PAGES"
    return None


def needs_confirm(a):
    """仅真删（--yes 且未显式 --dry）需要 --confirm-object-id。"""
    return bool(a.yes) and not bool(a.dry)


def confirm_matches(confirm_object_id, target_object_id):
    """二次确认必须与 post_list 查到的 objectId 完全一致。"""
    if not confirm_object_id or not target_object_id:
        return False
    return str(confirm_object_id).strip() == str(target_object_id).strip()


def event_epoch(ev):
    ts = ev.get("ts_epoch")
    if isinstance(ts, (int, float)):
        return float(ts)
    raw = ev.get("ts_utc") or ev.get("time")
    if not raw:
        return None
    try:
        return datetime.fromisoformat(str(raw).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def is_live_delete_success(ev):
    """只统计 dry=false、未中止且 delete.errCode==0 的真删记录。"""
    if ev.get("dry") is not False:
        return False
    if ev.get("aborted"):
        return False
    delete = ev.get("delete")
    if not isinstance(delete, dict):
        return False
    return delete.get("errCode") == 0


def count_recent_live_deletes(events, desc_prefix, now_epoch,
                              window_seconds=RATE_LIMIT_WINDOW_SECONDS):
    n = 0
    for ev in events:
        if not isinstance(ev, dict):
            continue
        if ev.get("desc_prefix") != desc_prefix:
            continue
        if not is_live_delete_success(ev):
            continue
        ts = event_epoch(ev)
        if ts is None:
            continue
        if 0 <= now_epoch - ts <= window_seconds:
            n += 1
    return n


def read_audit_events(audit_dir):
    events = []
    d = Path(audit_dir)
    if not d.exists():
        return events
    for p in sorted(d.glob("sph-delete-*.log")):
        try:
            with open(p, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(ev, dict):
                        events.append(ev)
        except OSError:
            continue
    return events


def append_audit(audit_dir, record, dt):
    """追加一行 JSON；返回落盘路径。"""
    path = audit_log_path(audit_dir, dt)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return path


def base_record(a, dt, operator, session, prior_live_deletes):
    live = needs_confirm(a)
    return {
        "ts_utc": iso_utc(dt),
        "ts_epoch": int(dt.timestamp()),
        "operator": operator,
        "session": session,
        "reason": (a.reason or "").strip(),
        "approval": (getattr(a, "approval", "") or "").strip() or None,
        "create_time": a.create_time,
        "desc_prefix": (a.desc_prefix or "").strip(),
        "dry": not live,
        "object_id": None,
        "result": "aborted",
        "aborted": None,
        "confirm_object_id": (a.confirm_object_id or "").strip() or None,
        "same_prefix_count": None,
        "same_prefix_window_count": None,
        "same_prefix_window_object_ids": None,
        "target_create_time_matches": None,
        "before_count": None,
        "after_count": None,
        "after_has_target": None,
        "after_same_prefix_window_count": None,
        "delete": None,
        "list": None,
        "after_list": None,
        "target": None,
        "prior_live_deletes_24h": prior_live_deletes,
        "rate_limit": {"max": RATE_LIMIT_MAX, "window_hours": 24},
        "profile": a.profile,
        "script": "scripts/sph_delete_post.py",
        "version": 2,
    }


def build_parser():
    ap = argparse.ArgumentParser(
        description="视频号重复帖删除（默认 dry-run；仅删重复副本，禁止删原创/下架）")
    ap.add_argument("--create-time", type=int, required=True,
                    help="目标条目的 createTime（秒级时间戳，post_list 字段）")
    ap.add_argument("--desc-prefix", default="",
                    help="目标描述必须以此开头；同时用于同前缀重复校验与 24h 频率闸（必填）")
    ap.add_argument("--reason", default="",
                    help="删除理由（必填非空，如「12-14 slot1 双发去重」）")
    ap.add_argument("--operator", default="",
                    help="操作人/会话（默认取 env SPH_DELETE_OPERATOR/DSH_OPERATOR/USER，再回退 unknown）")
    ap.add_argument("--session", default="",
                    help="会话标识（默认取 env SPH_DELETE_SESSION/DSH_SESSION_ID）")
    ap.add_argument("--approval", default="",
                    help="批准人（主管/CFO 口头批准记录，写入审计）")
    ap.add_argument("--profile", default=DEFAULT_PROFILE)
    ap.add_argument("--yes", action="store_true", help="真删；不给则 dry-run")
    ap.add_argument("--dry", action="store_true", help="显式 dry-run（与默认一致；优先于 --yes）")
    ap.add_argument("--confirm-object-id", default="",
                    help="--yes 时必填，必须等于 post_list 查到的目标 objectId（export/... 形式）")
    ap.add_argument("--audit-dir", default=DEFAULT_AUDIT_DIR,
                    help="审计日志目录（默认 <repo>/state/audit；测试可指向临时目录）")
    ap.add_argument("--max-pages", type=int, default=MAX_PAGES,
                    help="post_list 最多翻页数（pageSize=50/页，默认 %d）" % MAX_PAGES)
    return ap


def main(argv=None):
    ap = build_parser()
    a = ap.parse_args(argv)

    # 1) 参数级校验：不通过直接非 0 退出，不启动 ego、不写审计（先校验后写）。
    err = validate_invocation(a)
    if err:
        print("ABORT: " + err + "（--reason 与 --desc-prefix 必填非空；未启动 ego、未写审计）",
              file=sys.stderr)
        return EXIT_ABORTED

    prefix = a.desc_prefix.strip()
    live = needs_confirm(a)
    now = utc_now()
    now_epoch = now.timestamp()
    audit_dir = resolve_audit_dir(a.audit_dir)
    operator = (a.operator or "").strip() or default_operator()
    session = (a.session or "").strip() or default_session()

    # 审计目录预检：写不进去就不进入任何浏览器/删除动作。
    try:
        audit_dir.mkdir(parents=True, exist_ok=True)
        if not os.access(audit_dir, os.W_OK):
            raise OSError("audit dir not writable: %s" % audit_dir)
    except OSError as e:
        print("AUDIT_DIR_ERROR: %s" % e, file=sys.stderr)
        return EXIT_ERROR

    events = read_audit_events(audit_dir)
    prior = count_recent_live_deletes(events, prefix, now_epoch)

    rec = base_record(a, now, operator, session, prior)

    def finish(exit_code):
        try:
            path = append_audit(audit_dir, rec, now)
        except OSError as e:
            print("AUDIT_WRITE_FAILED: %s" % e, file=sys.stderr)
            print(json.dumps(rec, ensure_ascii=False, indent=1))
            return EXIT_ERROR
        out = dict(rec)
        out["audit_log"] = str(path)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        if rec.get("aborted"):
            print("ABORTED: " + str(rec["aborted"]))
        elif rec.get("dry"):
            t = rec.get("target") or {}
            print("DRY_RUN (no delete). TARGET_OBJECT_ID=" + str(t.get("objectId", "")))
        return exit_code

    # 5) 二次确认参数缺失：--yes 必须带 --confirm-object-id；不启动 ego。
    if live and not (a.confirm_object_id or "").strip():
        rec["aborted"] = "CONFIRM_OBJECT_ID_REQUIRED"
        return finish(EXIT_ABORTED)

    # 4) 频率闸：同一前缀 24h 内成功删满 2 条后拒绝；不启动 ego、不删除。
    if prior >= RATE_LIMIT_MAX:
        rec["aborted"] = "RATE_LIMITED"
        return finish(EXIT_ABORTED)

    # 2/3/5) 拉起 ego：分页抓取 → 重复性校验 → （真删时）confirm 校验 → delete → 再拉列表。
    cfg = {
        "createTime": a.create_time,
        "descPrefix": prefix,
        "dry": not live,
        "confirmObjectId": (a.confirm_object_id or "").strip(),
        "pageSize": PAGE_SIZE,
        "maxPages": a.max_pages,
        "dupWindowSeconds": DUP_WINDOW_SECONDS,
    }
    js = (JS_TMPL.replace("__PROFILE__", json.dumps(a.profile))
                 .replace("__CFG__", json.dumps(cfg)))
    try:
        r = subprocess.run(["ego-browser", "nodejs"], input=js,
                           capture_output=True, text=True, timeout=EGO_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        rec["aborted"] = "EGO_TIMEOUT"
        return finish(EXIT_ERROR)
    except FileNotFoundError:
        rec["aborted"] = "EGO_NOT_FOUND"
        return finish(EXIT_ERROR)

    raw = (r.stdout or "") + (r.stderr or "")
    line = next((l for l in raw.splitlines() if l.startswith("DEL:")), None)
    if not line:
        rec["aborted"] = "EGO_NO_RESULT"
        rec["error"] = raw[-600:]
        return finish(EXIT_ERROR)
    try:
        d = json.loads(line[4:])
    except json.JSONDecodeError:
        rec["aborted"] = "EGO_BAD_RESULT"
        rec["error"] = line[:600]
        return finish(EXIT_ERROR)

    target = d.get("target") or None
    target_id = target.get("objectId") if isinstance(target, dict) else None

    # 把 ego 返回的观测值写入审计记录。
    rec.update({
        "object_id": target_id,
        "target": target,
        "target_create_time_matches": d.get("targetCreateTimeMatches"),
        "same_prefix_count": d.get("samePrefixCount"),
        "same_prefix_window_count": d.get("samePrefixWindowCount"),
        "same_prefix_window_object_ids": d.get("samePrefixWindowObjectIds"),
        "before_count": d.get("beforeCount"),
        "after_count": d.get("afterCount"),
        "after_has_target": d.get("afterHasTarget"),
        "after_same_prefix_window_count": d.get("afterSamePrefixWindowCount"),
        "delete": d.get("delete"),
        "list": d.get("list"),
        "after_list": d.get("afterList"),
    })
    if d.get("error"):
        rec["error"] = d.get("error")
    if d.get("ambiguousTargets"):
        rec["ambiguous_targets"] = d.get("ambiguousTargets")

    aborted = d.get("aborted")

    # Python 侧二次复核 --yes + confirm（JS 已在 delete 前拦截；这里再兜底）。
    if live and target_id is not None and not confirm_matches(a.confirm_object_id, target_id):
        if aborted is None:
            aborted = "CONFIRM_MISMATCH"
        # 若 JS 竟已执行删除，明确标记，绝不当作成功。
        if d.get("delete") is not None and not aborted.startswith("CONFIRM_MISMATCH"):
            aborted = "CONFIRM_MISMATCH"

    if aborted:
        rec["result"] = "aborted"
        rec["aborted"] = aborted
        return finish(EXIT_ABORTED)

    if d.get("dry"):
        rec["result"] = "dry_run"
        rec["aborted"] = None
        return finish(EXIT_OK)

    delete = d.get("delete") or {}
    if delete.get("errCode") != 0:
        rec["result"] = "delete_failed"
        rec["aborted"] = "DELETE_FAILED"
        return finish(EXIT_ABORTED)

    after_list = d.get("afterList") or {}
    if (d.get("afterHasTarget") is False and d.get("afterTargetCount") == 0
            and d.get("afterCount") is not None and not after_list.get("err")):
        rec["result"] = "deleted"
        rec["aborted"] = None
        return finish(EXIT_OK)

    rec["result"] = "delete_unverified"
    rec["aborted"] = "AFTER_VERIFY_FAILED"
    return finish(EXIT_ABORTED)


if __name__ == "__main__":
    sys.exit(main())
