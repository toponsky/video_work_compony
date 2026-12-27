#!/usr/bin/env python3
"""IT launchd 纯脚本任务的统一执行器（D-20261218-12 迁 launchd；不建 DSH 会话、不耗 LLM）。

用法：python3 scripts/launchd_job.py <job>
- 每个 job 按原 DSH 任务 prompt 的命令 1:1 执行（self-alert 脚本保持原告警）。
- preflight 类：preflight_sph.py rc != 0 → 调 alert.py urgent（保留 CFO 要求的飞书/邮件告警语义）。
- 每次都追加一行到 state/audit/launchd-jobs.log（rc/耗时）。
"""
import datetime
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
LOG = os.path.join(ROOT, "state", "audit", "launchd-jobs.log")


def run(cmd, cwd=ROOT):
    t0 = time.time()
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = ((r.stdout or "") + (r.stderr or "")).strip()
    print(f"$ {' '.join(cmd)}\n{out[-2000:]}")
    return r.returncode, out, time.time() - t0


def alert(level, title, body):
    subprocess.run([PY, os.path.join(ROOT, "scripts", "alert.py"), "--level", level,
                    "--title", title, "--body", body], cwd=ROOT, capture_output=True, text=True, timeout=240)


JOBS = {
    # --- 第一批高频（今晚） ---
    "comfy-probe": {"cmd": [PY, "scripts/comfy_probe.py"]},
    "keepalive": {"cmd": [PY, "scripts/platform_keepalive.py"]},
    "ego-sweep": {"cmd": [PY, "scripts/ego_sweep.py"]},
    "verify-platforms": {"cmd": [PY, "scripts/verify_platforms.py"]},
    "preflight-1730": {"preflight": True, "cmd": [PY, "scripts/preflight_sph.py"], "alert_title": "视频号登录失效（17:30 preflight）",
                       "alert_body": "300342/300333，需扫码 https://channels.weixin.qq.com/platform；18:00 自动发布将失败（sph 降级 dy/xhs）；请协调员出码、鸣总扫码"},
    "preflight-2140": {"preflight": True, "cmd": [PY, "scripts/preflight_sph.py"], "alert_title": "视频号登录失效（21:40 双检）",
                       "alert_body": "300342/300333，需扫码 https://channels.weixin.qq.com/platform；明天 08:30 会自动降级 dy/xhs"},
    # --- 其余纯脚本（12-19 12:00 前装） ---
    "backend-2155": {"cmd": [PY, "scripts/audit_backend_count.py"]},
    "backend-0525": {"cmd": [PY, "scripts/audit_backend_count.py"]},
    "preflight-1200": {"preflight": True, "cmd": [PY, "scripts/preflight_sph.py"], "alert_title": "视频号登录失效（12:00 preflight）",
                       "alert_body": "300333/300342，需扫码 https://channels.weixin.qq.com/platform；12:30 自动发布将降级 dy/xhs"},
    "preflight-1400": {"preflight": True, "cmd": [PY, "scripts/preflight_sph.py"],
                       "alert_title": "视频号登录失效（14:00 TTL 主动检）",
                       "alert_body": "sph 登录态 TTL≈24h：14:00 主动检失败，请协调员出码、鸣总扫码；次日 08:30 前未恢复将降级 dy/xhs + 报备（CFO 12-19/20 令）"},
    "preflight-2300": {"preflight": True, "cmd": [PY, "scripts/preflight_sph.py"],
                       "alert_title": "视频号登录失效（23:00 主动检）→ 请出码",
                       "alert_body": "23:00 主动重扫失败：请值班/协调员起看守出新码并飞书投鸣总；未恢复则次日 08:30 按降级链（CFO 2026-12-22 批）"},
    "preflight-0800": {"preflight": True, "cmd": [PY, "scripts/preflight_sph.py"], "alert_title": "视频号登录失效（08:00 自检）",
                       "alert_body": "300333/300342，需扫码 https://channels.weixin.qq.com/platform；08:30 自动发布将失败（sph 降级 dy/xhs）；请协调员出码、鸣总扫码"},
    "gpu-handover": {"cmd": [PY, "scripts/gpu_handover.py"]},
    "collect-sph-1530": {"cmd": ["/bin/bash", "scripts/collect_video_stats.sh", "channels"]},
    "gallery-archive-1630": {"steps": ["gallery-archive"]},
    "budget-deepseek": {"cmd": [PY, "scripts/budget_guard.py", "--deepseek-only"]},
    "linseek-2355": {"cmds": [[PY, "scripts/linseek_watch.py"], [PY, "scripts/linseek_cost_sync.py"]]},
    "linseek-2358": {"cmd": [PY, "scripts/linseek_watch.py", "--snap-only"]},
    "linseek-0002": {"cmd": [PY, "scripts/linseek_watch.py", "--snap-only"]},
    "linseek-0005": {"steps": ["recon", "sync-yesterday"]},
    "collect-0500": {"cmd": ["/bin/bash", "scripts/collect_video_stats.sh"]},
    "collect-0510": {"cmd": [PY, "scripts/collect_retry.py", "--days", "7"]},
    "collect-2150": {"cmd": [PY, "scripts/collect_retry.py", "--days", "7"]},
    "fans-0520": {"cmd": [PY, "scripts/collect_platform_fans.py"]},
    "pulse-0805": {"cmd": [PY, "scripts/check_pulse_fresh.py"]},
    "gallery-0805": {"cmd": [PY, "scripts/daily_gallery.py"]},
    "queue-precheck-1750": {"cmd": [PY, "scripts/daily_publish.py", "--precheck"]},
    # --- 第二批（CFO 已批：媒体备份 / 10:05 看门狗；12-19 12:00 后装） ---
    "backup-2300": {"cmd": ["/bin/bash", "scripts/media_backup_nas.sh"]},
    "stuck-turns": {"cmd": [PY, "scripts/dsh_stuck_turns.py"]},
    "watchdog-1005": {"cmds": [[PY, "scripts/api_credit_watch.py"], [PY, "scripts/budget_guard.py"],
                               [PY, "scripts/gate_audit.py"], [PY, "scripts/linseek_watch.py"],
                               [PY, "scripts/linseek_cost_sync.py"]]},
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in JOBS:
        print("usage: launchd_job.py <job>; jobs:", ", ".join(JOBS))
        return 2
    name = sys.argv[1]
    spec = JOBS[name]
    t0 = time.time()
    rcs = []
    if name == "gallery-archive-1630":
        import zoneinfo
        d = (datetime.datetime.now(zoneinfo.ZoneInfo("Asia/Shanghai")) - datetime.timedelta(days=1)).date().isoformat()
        rc, out, _ = run([PY, "scripts/daily_gallery.py", "--day", d])
        rcs.append(rc)
    elif name == "linseek-0005":
        rc, out, _ = run([PY, "scripts/linseek_recon.py", "--days", "2"])
        rcs.append(rc)
        y = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
        rc, out, _ = run([PY, "scripts/linseek_cost_sync.py", "--day", y])
        rcs.append(rc)
    elif "cmds" in spec:
        for c in spec["cmds"]:
            rc, out, _ = run(c)
            rcs.append(rc)
    else:
        rc, out, _ = run(spec["cmd"])
        rcs.append(rc)
        if name == "preflight-0800":
            rc2, out2, _ = run([PY, "scripts/sph_api_precheck.py"])
            rcs.append(rc2)
            rc3, out3, _ = run([PY, "scripts/daily_publish.py", "--precheck"])
            rcs.append(rc3)
            q = os.path.join(ROOT, "content", "queue", datetime.date.today().isoformat() + ".json")
            if os.path.exists(q):
                rc4, out4, _ = run([PY, "scripts/gate_align.py", "--queue", q])
                rcs.append(rc4)
        if spec.get("preflight") and rc != 0:
            # 保留原 DSH prompt 的告警语义：rc!=0 → urgent（飞书+邮件）
            alert("urgent", spec["alert_title"], spec["alert_body"])
            rcs.append("ALERTED")
    bad = [r for r in rcs if r not in (0, "ALERTED")]
    line = f"{datetime.datetime.now().isoformat(timespec='seconds')} job={name} rc={rcs} secs={time.time()-t0:.0f} {'FAIL' if bad else 'OK'}"
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        open(LOG, "a", encoding="utf-8").write(line + "\n")
    except Exception:
        pass
    print(line)
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())
