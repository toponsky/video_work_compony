#!/usr/bin/env python3
"""ComfyUI 存活探测（CFO 2026-12-14 P0：每 15 分钟，挂了就飞书）。

探测 http://192.168.178.104:8188/queue：
  - 200 → 记录 run/pend，写 state/comfy-probe.log
  - 非 200 / 超时 → alert.py urgent 飞书（30 分钟内只告警一次，避免刷屏），退出码 2
用法：python3 scripts/comfy_probe.py [--no-email] [--force-alert]
"""
import argparse, datetime, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = os.environ.get("COMFY_URL", "http://192.168.178.104:8188/queue")
LOG = os.path.join(ROOT, "state", "comfy-probe.log")
STATE = os.path.join(ROOT, "state", "comfy-probe-state.json")


def probe_asr(now, no_email=False, force_alert=False):
    """2026-12-16 CFO：ASR 服务（104:8765）也要有人知道它崩了。不静默。"""
    import urllib.request, json as _j
    url = os.environ.get("ASR_URL", "http://192.168.178.104:8765/health")
    st_path = os.path.join(ROOT, "state", "asr-probe-state.json")
    log_path = os.path.join(ROOT, "state", "asr-probe.log")
    try:
        d = _j.load(urllib.request.urlopen(url, timeout=8))
        line = f"{now} OK {d.get('model')}/{d.get('compute')}/threads={d.get('threads')}"
        print("ASR " + line)
        open(log_path, "a", encoding="utf-8").write(line + "\n")
        _j.dump({"ok": True, "at": now, "alerted_at": None}, open(st_path, "w"))
        return 0
    except Exception as e:
        err = str(e)[:120]
        line = f"{now} DOWN {err}"
        print("ASR " + line)
        open(log_path, "a", encoding="utf-8").write(line + "\n")
        st = {}
        try: st = _j.load(open(st_path))
        except Exception: pass
        last = 0
        try: last = datetime.datetime.fromisoformat(st.get("alerted_at")).timestamp()
        except Exception: pass
        alerted_at = st.get("alerted_at")
        if force_alert or (datetime.datetime.now().timestamp() - last) > 1800:
            alerted_at = now
            if not no_email:
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                                "--title", "ASR 服务 8765 不可达", "--body",
                                f"{err}\n104 上自启任务 ASR_Service + 每 5 分钟 ASR_Watchdog；手动：Start-ScheduledTask -TaskName ASR_Service"],
                               timeout=90)
        _j.dump({"ok": False, "at": now, "alerted_at": alerted_at}, open(st_path, "w"))
        return 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-email", action="store_true")
    ap.add_argument("--force-alert", action="store_true")
    a = ap.parse_args()
    now = datetime.datetime.now().isoformat(timespec="seconds")
    try:
        d = json.load(urllib.request.urlopen(URL, timeout=8))
        run = len(d.get("queue_running") or [])
        pend = len(d.get("queue_pending") or [])
        line = f"{now} OK run={run} pend={pend}"
        print(line)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        json.dump({"ok": True, "at": now, "alerted_at": None}, open(STATE, "w"))
        probe_asr(now, a.no_email, a.force_alert)
        return 0
    except Exception as e:
        err = str(e)[:120]
        line = f"{now} DOWN {err}"
        print(line)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        # 30 分钟冷却：按上次告警时间算，避免每 15 分钟重复轰炸
        st = {}
        try:
            st = json.load(open(STATE))
        except Exception:
            pass
        last_alert = 0
        try:
            last_alert = datetime.datetime.fromisoformat(st.get("alerted_at")).timestamp()
        except Exception:
            pass
        alerted_at = st.get("alerted_at")
        if a.force_alert or (datetime.datetime.now().timestamp() - last_alert) > 1800:
            alerted_at = now
            if not a.no_email:
                subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"), "--level", "urgent",
                                "--title", "ComfyUI 8188 不可达", "--body",
                                f"探测失败：{err}\n主机 192.168.178.104。重启：ssh liuyi@192.168.178.104 后 Start-Process D:\\Comfy_UI\\_dsh_start.bat（key 登录可用）"],
                               timeout=90)
        json.dump({"ok": False, "at": now, "alerted_at": alerted_at}, open(STATE, "w"))
        probe_asr(now, a.no_email, a.force_alert)
        sys.exit(2)


if __name__ == "__main__":
    raise SystemExit(main())
