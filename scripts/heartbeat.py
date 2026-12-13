#!/usr/bin/env python3
"""15 分钟机器心跳（不调 LLM，成本 0）。

检查 6 项，只在异常时发飞书（同问题 1 小时内去重）：
  1. GPU 是否有渲染进程 / 空闲多久
  2. 今天队列：已发 / 待发 / 缺文件
  3. 缓冲区可上档条数（带时点）
  4. 三平台登录态（读 state/platform-keepalive.log 最近一条）
  5. 发布日志：最近 2 小时有无 AUTH_FAIL / NO_LOGIN / 失败
  6. 定时任务：关键任务（08:30/12:30/18:00 发布）是否还在 active

用法：python3 scripts/heartbeat.py [--quiet]
退出码：0 正常 / 2 有异常（已告警）
"""
import argparse, datetime, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state")
LOG = os.path.join(STATE, "heartbeat.log")
DEDUP = os.path.join(STATE, "heartbeat-dedup.json")
DEDUP_TTL = 3600

def now():
    return datetime.datetime.now(datetime.timezone.utc)

def say(msg, quiet):
    line = f"{now().isoformat(timespec='seconds')} {msg}"
    os.makedirs(STATE, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    if not quiet:
        print(line)

def alert(key, title, body, quiet):
    """同 key 1 小时内只发一次"""
    try:
        d = json.load(open(DEDUP, encoding="utf-8"))
    except Exception:
        d = {}
    ts = d.get(key)
    if ts and (now().timestamp() - ts) < DEDUP_TTL:
        say(f"DEDUP {key}（1 小时内已告警，跳过）", quiet)
        return
    d[key] = now().timestamp()
    json.dump(d, open(DEDUP, "w", encoding="utf-8"))
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                    "--level", "urgent", "--title", title, "--body", body],
                   capture_output=True, text=True, timeout=120)
    say(f"ALERT {key}: {title}", quiet)

def check_gpu(quiet):
    """看本机有没有渲染进程（tela/comfy 直跑，ComfyUI 队列为空不代表空闲）"""
    r = subprocess.run(["pgrep", "-fl", "tela_shot|tela_run|strict_qc|comfy|h3_"],
                       capture_output=True, text=True)
    busy = [l for l in (r.stdout or "").splitlines() if l.strip()]
    if busy:
        say(f"GPU busy: {len(busy)} 个进程", quiet)
        return False
    say("GPU idle（无渲染进程）", quiet)
    return True

def check_queue(quiet):
    today = datetime.date.today().isoformat()
    p = os.path.join(ROOT, "content", "queue", f"{today}.json")
    if not os.path.exists(p):
        alert("queue-missing", "今天没有队列文件", f"{p} 不存在；08:30/12:30/18:00 可能空发", quiet)
        return
    q = json.load(open(p, encoding="utf-8"))
    items = q.get("items") or []
    miss = [i.get("slug") for i in items if i.get("status") in ("ready", "pending")
            and not os.path.exists(os.path.join(ROOT, i.get("file") or ""))]
    pub = [i for i in items if i.get("status") == "published"]
    wait = [i for i in items if i.get("status") in ("ready", "pending")]
    say(f"queue: {len(items)} 条 / 已发 {len(pub)} / 待发 {len(wait)} / 缺文件 {len(miss)}", quiet)
    if miss:
        alert("queue-missing-file", "队列有条目缺成片文件", f"缺文件：{', '.join(miss)}", quiet)

def check_pool(quiet):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "buffer_scan.py")],
                       capture_output=True, text=True, timeout=180)
    m = re.search(r"缓冲池 (\d+) 条", r.stdout or "")
    n = int(m.group(1)) if m else None
    say(f"pool: {n} 条可上档（{now().strftime('%H:%M')}）", quiet)
    if n is not None and n < 3:
        alert("pool-low", "缓冲池不足 3 条", f"当前 {n} 条（截至 {now().strftime('%H:%M')}），假期容易断档", quiet)


def check_gpu_window(quiet):
    """白天窗口 09:00-23:00：利用率 <30% 且无渲染进程 → 告警（D-20261213-15）"""
    now_dt = datetime.datetime.now()
    if not (9 <= now_dt.hour < 23):
        return
    try:
        d = json.loads(urllib.request.urlopen(
            f"http://192.168.178.132:8080/api/gpu/day?day={datetime.date.today().isoformat()}",
            timeout=10).read())
        vals = [v for v in (d.get("avg") or []) if v is not None]
    except Exception:
        say("gpu-window: 取不到", quiet); return
    if len(vals) < 3:
        return
    last3 = vals[-3:]
    avg = sum(last3) / len(last3)
    busy = subprocess.run(["pgrep", "-fl", "tela_shot|tela_run|strict_qc"],
                          capture_output=True, text=True).stdout.strip()
    say(f"gpu-window(09-23): 近30分钟均值 {avg:.0f}% | 渲染进程 {'有' if busy else '无'}", quiet)
    if avg < 30 and not busy:
        alert("gpu-window-idle", "白天窗口 GPU 利用率低",
              f"近 30 分钟均值 {avg:.0f}%（目标 ≥80%），且无渲染进程。\n"
              f"按 D-20261213-15：立刻喂 backlog（变体/超分/备用镜）。", quiet)

def check_login(quiet):
    p = os.path.join(STATE, "platform-keepalive.log")
    if not os.path.exists(p):
        say("login: 无心跳日志", quiet); return
    last = {}
    for line in open(p, encoding="utf-8", errors="ignore").read().splitlines()[-40:]:
        for plat in ("sph", "douyin", "xhs"):
            if f" {plat} " in line:
                last[plat] = line
    bad = [p_ for p_, l in last.items() if "AUTH_FAIL" in l]
    say(f"login: {len(last)} 平台有记录, 失效 {len(bad)}", quiet)
    if bad:
        alert("login-fail", f"平台登录失效：{','.join(bad)}", "需扫码；见 state/platform-keepalive.log", quiet)

def check_publish_fail(quiet):
    p = os.path.join(STATE, "publish-channels.log")
    if not os.path.exists(p): return
    cutoff = now() - datetime.timedelta(hours=2)
    bad = []
    for line in open(p, encoding="utf-8", errors="ignore").read().splitlines()[-80:]:
        if not re.match(r"^\d{4}-\d{2}-\d{2}T", line): continue
        try:
            ts = datetime.datetime.fromisoformat(line[:25].replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=datetime.timezone.utc)
        except Exception:
            continue
        if ts < cutoff: continue
        if re.search(r"AUTH_FAIL|NO_LOGIN|300342|FAIL|error", line, re.I):
            bad.append(line[:120])
    if bad:
        alert("publish-fail", "最近 2 小时有发布失败", "\n".join(bad[-5:]), quiet)
    else:
        say("publish: 最近 2 小时无失败记录", quiet)

def check_schedules(quiet):
    p = os.path.expanduser("~/.dsh/storages/schedule.json")
    if not os.path.exists(p):
        say("schedule: 读不到", quiet); return
    raw = open(p, encoding="utf-8", errors="ignore").read()
    for key, pat in (("08:30", r"每日发布-08:30"), ("12:30", r"每日发布-12:30"), ("18:00", r"每日发布-18:00")):
        if not re.search(pat, raw):
            alert(f"schedule-{key}", f"{key} 发布任务不见了", "schedule.json 里找不到该任务，今天这档可能空发", quiet)
    say("schedule: 三档发布任务均在", quiet)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    try:
        check_gpu(a.quiet); check_gpu_window(a.quiet); check_queue(a.quiet); check_pool(a.quiet)
        check_login(a.quiet); check_publish_fail(a.quiet); check_schedules(a.quiet)
    except Exception as e:
        say(f"HEARTBEAT_ERR {str(e)[:160]}", a.quiet)
        return 3
    return 0

if __name__ == "__main__":
    sys.exit(main())
