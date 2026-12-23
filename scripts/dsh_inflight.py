#!/usr/bin/env python3
"""输出「正在跑、DSH 重启会打断」的进程（供 dsh_restart_2205.sh 的 SKIP_BUSY 用）。

2026-12-22 23:43 事故：旧版 pgrep -f 把 `bash -c "sleep 3450; ... python3 scripts/check_12h.py ..."` 的
延时监控/等待脚本误判为在飞 → SKIP_BUSY 挡住了重启。这里只认真正的 python / ffmpeg 进程。
"""
import os
import re
import subprocess
import sys

# 2026-12-23 00:00 修：只列「真会被重启打断/该等」的进程。只读探测（preflight_sph / sph_api_precheck /
# gpu_handover / comfy_probe）与独立 LaunchAgent（heartbeat / platform_keepalive / ego_sweep / 看守）
# 不算在飞（它们不依赖 DSH，重启不打断）——23:56 槽因 watcher 的 preflight_sph 被误判 SKIP_BUSY。
NAMES = ("daily_publish", "publish_platform", "publish_sph_api", "publish_all", "sync_company",
         "sph_stats_api", "collect_platform_fans", "views_12h_snapshot", "check_12h",
         "audit_backend", "cards_render", "tela_assemble", "collect_retry", "collect_video_stats")
pat = re.compile(r"scripts/(?:%s)(?:\.py|\.sh)" % "|".join(NAMES))
out = subprocess.run(["ps", "-Ao", "pid=,args="], capture_output=True, text=True).stdout
me = str(os.getpid())
for ln in out.splitlines():
    parts = ln.strip().split(None, 1)
    if len(parts) < 2:
        continue
    pid, cmd = parts
    if pid == me:
        continue
    first = cmd.split()[0]
    is_ffmpeg = os.path.basename(first).startswith("ffmpeg")
    is_py = bool(re.match(r"^.*(python[0-9.]*|Python)$", os.path.basename(first)))
    if not (is_py or is_ffmpeg):
        continue  # 排除 bash -c 延时/监控命令（其命令行里会带脚本名文本）
    if is_ffmpeg:
        print(cmd[:160]); continue
    if pat.search(cmd) and "dsh_restart" not in cmd and "sph_login_recover" not in cmd:
        print(f"{pid} {cmd[:160]}")
