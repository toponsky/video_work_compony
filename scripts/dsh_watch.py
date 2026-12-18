#!/usr/bin/env python3
"""DSH web 宿主机守护（D-20261218-03，IT 2026-12-18）。

背景：12-17 21:30 后 DSH web（node）堆 OOM 崩溃；launchd KeepAlive 拉起时又撞上
llhttp 9.3→9.5 的 dyld 缺失，连败 3 次，直到 07:08 有人补兼容软链才起来 →
21:40–06:10 的 31 条 schedule 全部堆到 07:09–07:10 补投（延迟 60–570min）。
本守护每 5 分钟（launchd StartInterval，不依赖 DSH 自己的调度）检查：
  1) 进程在不在（不在 → urgent 告警；launchd 会拉起）
  2) pid 变了 / etime < 10min → 判为「重启」→ urgent + 写 ~/.dsh/restart.log
  3) RSS 逼近 heap 上限（新 --max-old-space-size=4096）→ >3.2GB urgent / >2.6GB normal
  4) web-3080.log 新增 FATAL/OOM/Library not loaded → urgent（含片段）
  5) 调度补投检测：schedule.json 里最近 20 分钟内交付的 occurrence 若
     (deliveredAt - scheduledAt) > 10min 且 ≥2 条 → normal 告警「调度补投 N 条，最大延迟 X 分钟」
日志：state/audit/dsh-watch.log；状态：state/audit/dsh-watch-state.json
用法：python3 scripts/dsh_watch.py [--once] [--no-email]   默认单次；--loop 由 launchd 不用（launchd StartInterval 更稳）
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "state", "audit", "dsh-watch.log")
STATE = os.path.join(ROOT, "state", "audit", "dsh-watch-state.json")
WEBLOG = os.path.expanduser("~/dsh-gateway/web-3080.log")
RESTARTLOG = os.path.expanduser("~/.dsh/restart.log")
SCHED = os.path.expanduser("~/.dsh/storages/schedule.json")
RESTART_STORM_WINDOW_MIN = 10
RESTART_STORM_THRESHOLD = 2   # CFO 2026-12-18：10min 内 ≥2 次 pid 变化即风暴 → urgent + 停手


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def log(line):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    open(LOG, "a", encoding="utf-8").write(f"{now_iso()} {line}\n")


def sh(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout or ""
    except Exception:
        return ""


def dsh_proc():
    out = sh(["ps", "-Ao", "pid=,etime=,rss=,command="])
    for line in out.splitlines():
        if "dsh --profile web" in line and "grep" not in line and "/usr/local/bin/dsh" in line:
            p = line.split(None, 3)
            try:
                return {"pid": int(p[0]), "etime": p[1], "rss_mb": round(int(p[2]) / 1024, 0), "cmd": p[3][:120]}
            except Exception:
                continue
    return None


def etime_sec(s):
    day = 0
    if "-" in s and ":" in s:
        d, s = s.split("-", 1)
        day = int(d)
    parts = [int(x) for x in s.split(":") if x.isdigit()]
    if len(parts) == 2:
        return day * 86400 + parts[0] * 60 + parts[1]
    if len(parts) == 3:
        return day * 86400 + parts[0] * 3600 + parts[1] * 60 + parts[2]
    return day * 86400 + (parts[0] if parts else 0)


def restart_storm(window_min=None, path=None):
    """返回最近 window 分钟内 start-dsh.sh 的启动时间列表（UTC naive）。

    2026-12-18 10:50–13:03 事故：一次性重启脚本用 `launchctl submit` 提交，launchd 对该类作业
    KeepAlive，脚本退出后每 10s 重跑一次，每次 `kickstart -k` 杀掉刚起的 DSH → 771 次启动/2h13m。
    旧看守只会在采样时报「重启了」，没有「重启风暴」判据。本函数供 main 判 ≥4 次/10 分钟。
    """
    window_min = RESTART_STORM_WINDOW_MIN if window_min is None else window_min
    path = path or RESTARTLOG
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    cutoff = now - datetime.timedelta(minutes=window_min)
    hits = []
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for ln in f:
                m = re.match(r"^=== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})Z start-dsh\.sh \(launchd\) start ===", ln)
                if not m:
                    continue
                try:
                    t = datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")
                except Exception:
                    continue
                if t >= cutoff:
                    hits.append(t)
    except Exception:
        pass
    return hits


def notify(level, title, body):
    try:
        # 2026-12-18：alert.py 的 IM 投递在 DSH 启动窗口内会重试（notify_im.py --wait 120s），
        # 90s 超时会掐断兜底邮件；留足余量。
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", level,
                        "--title", title, "--body", body], timeout=210)
    except Exception as e:
        log(f"NOTIFY_FAIL {str(e)[:80]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--no-email", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now()
    st = {}
    try:
        st = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        pass
    alerts = []
    notes = []

    proc = dsh_proc()
    if not proc:
        alerts.append(("urgent", "DSH web 不在运行",
                       "ps 没有 dsh --profile web；launchd 会拉起。看 ~/dsh-gateway/web-3080.log 最后 20 行"))
        notes.append("proc=DOWN")
    else:
        prev_pid = st.get("pid")
        et = etime_sec(proc["etime"])
        notes.append(f"pid={proc['pid']} etime={proc['etime']} rss={proc['rss_mb']}MB")
        if prev_pid and prev_pid != proc["pid"]:
            alerts.append(("urgent", f"DSH web 重启了（pid {prev_pid} → {proc['pid']}）",
                           f"新进程 etime={proc['etime']} rss={proc['rss_mb']}MB。上一次检查在 {st.get('checked_at')}；"
                           f"重启原因看 web-3080.log 尾部（OOM / dyld / 手动 restart）"))
            # 2026-12-18：pid 变化已报过重启后，10 分钟内的后续轮次不再重复报「刚重启」。
            st["restart_alerted_pid"] = proc["pid"]
            try:
                open(RESTARTLOG, "a", encoding="utf-8").write(
                    f"=== {now.isoformat(timespec='seconds')} dsh_watch: restart detected {prev_pid}->{proc['pid']} ===\n")
            except Exception:
                pass
        elif et < 600 and st.get("restart_alerted_pid") != proc["pid"]:
            # 只用于「首次见到该进程」的补报（如 watcher 刚装/刚醒）；已报过同一 pid 则跳过。
            alerts.append(("urgent", "DSH web 刚重启（etime<10min）",
                           f"pid={proc['pid']} etime={proc['etime']}；原因看 web-3080.log 尾部"))
            st["restart_alerted_pid"] = proc["pid"]
        # RSS 预警（heap 上限 4096 → RSS 通常 1.2×）
        if proc["rss_mb"] > 3200:
            alerts.append(("urgent", "DSH web 内存逼近上限",
                           f"RSS {proc['rss_mb']}MB（--max-old-space-size=4096，OOM 前兆）；"
                           f"建议低峰期重启：launchctl kickstart -k gui/$(id -u)/ai.dsh.web"))
        elif proc["rss_mb"] > 2600:
            alerts.append(("normal", "DSH web 内存偏高", f"RSS {proc['rss_mb']}MB（阈值 2600/3200）"))

    # 重启风暴检测（2026-12-18 10:50–13:03：launchctl submit KeepAlive 每 10s kickstart 一次，共 771 次启动）
    try:
        starts = restart_storm()
        if len(starts) >= RESTART_STORM_THRESHOLD:
            jobs = sh(["launchctl", "list"]).splitlines()
            job_labels = []
            for ln in jobs:
                parts = ln.split()
                if parts and re.search(r"dsh\.(restart|postrestart)", parts[-1]):
                    job_labels.append(parts[-1])
            # 标题保持固定（次数放正文）：alert.py 按 "level|title" 去重，标题里带次数会每轮变 → 去重失效。
            alerts.append(("urgent", f"DSH 重启循环（最近 {RESTART_STORM_WINDOW_MIN} 分钟）",
                           f"最近 {RESTART_STORM_WINDOW_MIN} 分钟 start-dsh.sh 启动 {len(starts)} 次（{starts[0]:%H:%M:%S}–{starts[-1]:%H:%M:%S}Z）；"
                           f"疑似一次性重启任务被 launchd 反复拉起（launchctl submit 会 KeepAlive；12-18 10:50–13:03 因此 771 次）。"
                           f"残留作业：{','.join(job_labels) or '无'}。处置：launchctl remove <label>，确认只剩一个 DSH 进程；"
                           f"重启只用 `launchctl kickstart -k gui/$(id -u)/ai.dsh.web`，不要 submit 一次性脚本。日志 {RESTARTLOG}"))
            notes.append(f"restart_storm={len(starts)}")
            try:
                os.makedirs(os.path.join(ROOT, "state", "locks"), exist_ok=True)
                open(os.path.join(ROOT, "state", "locks", "dsh-restart-storm.flag"), "w", encoding="utf-8").write(
                    f"{now.isoformat(timespec='seconds')} starts={len(starts)}\n")
            except Exception:
                pass
    except Exception as e:
        notes.append(f"storm_err={str(e)[:40]}")

    # 风暴旗标自动清除：连续 30 分钟无风暴 → 删 flag（供人工重启前检查）
    try:
        _flag = os.path.join(ROOT, "state", "locks", "dsh-restart-storm.flag")
        if os.path.exists(_flag):
            _starts = restart_storm()
            _age = now.timestamp() - os.path.getmtime(_flag)
            if len(_starts) < RESTART_STORM_THRESHOLD and _age > 1800:
                os.remove(_flag)
    except Exception:
        pass

    # 日志新 OOM/libllhttp 行
    try:
        size = os.path.getsize(WEBLOG)
        off = int(st.get("weblog_off") or 0)
        if size < off:  # 日志被截断/重建
            off = 0
        with open(WEBLOG, "rb") as f:
            f.seek(off)
            chunk = f.read(2_000_000).decode("utf-8", "ignore")
        pats = ["out of memory", "FATAL ERROR", "Library not loaded", "Abort trap"]
        hits = [ln.strip()[:200] for ln in chunk.splitlines() if any(p in ln for p in pats)]
        if hits:
            alerts.append(("urgent", "DSH web 日志出现致命行",
                           f"新增 {len(hits)} 行（最近一条：{hits[-1]!r}）；日志 {WEBLOG}"))
            notes.append(f"fatal_lines={len(hits)}")
        st["weblog_off"] = size
    except Exception as e:
        notes.append(f"log_err={str(e)[:60]}")

    # 调度补投检测（最近 20 分钟内交付且延迟 > 10min）
    try:
        d = json.load(open(SCHED, encoding="utf-8"))
        early = []
        for k, v in (d.get("tables", {}).get("tasks", {}) or {}).items():
            r = v.get("record") or {}
            ld = v.get("lastDelivery") or {}
            sa, da = ld.get("scheduledAt"), ld.get("deliveredAt")
            if not (sa and da):
                continue
            try:
                sdt = datetime.datetime.fromisoformat(sa.replace("Z", "+00:00")).replace(tzinfo=None)
                ddt = datetime.datetime.fromisoformat(da.replace("Z", "+00:00")).replace(tzinfo=None)
            except Exception:
                continue
            if abs((now - ddt).total_seconds()) > 1200:
                continue
            lag = (ddt - sdt).total_seconds() / 60
            if lag > 10:
                early.append((r.get("title"), lag))
        if len(early) >= 2:
            mx = max(x[1] for x in early)
            alerts.append(("normal", f"DSH 调度批量补投 {len(early)} 条（最大延迟 {mx:.0f}min）",
                           "刚恢复后集中补投，说明期间有停机/阻塞；列表：" +
                           "; ".join(f"{t[:20]}({l:.0f}m)" for t, l in early[:6])))
            notes.append(f"late={len(early)}")
    except Exception as e:
        notes.append(f"sched_err={str(e)[:60]}")

    # 告警去重：同级同题 30 分钟内不重复
    last = st.get("last_alert") or {}
    for lvl, title, body in alerts:
        key = title.split("（")[0]
        la = last.get(key, 0)
        if now.timestamp() - la < 1800:
            log(f"ALERT_SUPPRESS {lvl} {title}")
            continue
        last[key] = now.timestamp()
        log(f"ALERT {lvl} {title} | {body[:200]}")
        if not a.no_email:
            notify(lvl, title, body)
    st.update({"checked_at": now.isoformat(timespec="seconds"), "last_alert": last,
               "pid": proc["pid"] if proc else None,
               "rss_mb": proc["rss_mb"] if proc else None,
               "etime": proc["etime"] if proc else None})
    try:
        json.dump(st, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
    log(" ".join(notes) + (f" alerts={len(alerts)}" if alerts else ""))
    print(" ".join(notes), f"alerts={len(alerts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
