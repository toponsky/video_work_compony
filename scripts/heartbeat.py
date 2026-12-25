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
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from login_expected import split_bad as _split_login_expected  # D-20261214-43 计划内登录失效窗口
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

def alert(key, title, body, quiet, ttl=None):
    """同 key 在 ttl 秒内只发一次（默认 DEDUP_TTL=3600）。
    返回 True = 已发/已被去重（视作已告警），False = 发送异常未发出（调用方可下轮重试）。"""
    ttl = DEDUP_TTL if ttl is None else ttl
    try:
        d = json.load(open(DEDUP, encoding="utf-8"))
    except Exception:
        d = {}
    ts = d.get(key)
    if ts and (now().timestamp() - ts) < ttl:
        say(f"DEDUP {key}（{ttl//60} 分钟内已告警，跳过）", quiet)
        return True
    d[key] = now().timestamp()
    json.dump(d, open(DEDUP, "w", encoding="utf-8"))
    # 2026-12-15 值班：alert.py 超时 120s 会顶死心跳（16:36 HEARTBEAT_ERR → 告警未建会话）
    # 修：超时收到 45s + 捕获异常；**发送失败则把 dedup 回滚**（下一轮可重试，不被 TTL 吞）
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                        "--level", "urgent", "--title", title, "--body", body],
                       capture_output=True, text=True, timeout=45)
        say(f"ALERT {key}: {title}", quiet)
        return True
    except Exception as e:
        try:
            d.pop(key, None)
            json.dump(d, open(DEDUP, "w", encoding="utf-8"))
        except Exception:
            pass
        try:
            _pq = os.path.join(STATE, "alerts-pending.json")
            try:
                _pl = json.load(open(_pq, encoding="utf-8"))
            except Exception:
                _pl = []
            _pl.append({"key": key, "title": title, "body": body, "tries": 1,
                        "at": now().isoformat(timespec="seconds")})
            json.dump(_pl, open(_pq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        except Exception:
            pass
        say(f"ALERT_SEND_FAIL {key}: {title}（{type(e).__name__}: {str(e)[:80]}）→ 入 pending", quiet)
        return False

# ── 2026-12-15 09:10 误报修复（D-20261215-10）────────────────────────────
# 旧版 check_gpu 与 check_gpu_window 用了两套 pgrep：后者只认 tela_shot|tela_run|strict_qc，
# 漏掉 ComfyUI 驱动（h3_audio_drive / h3_* / comfy_gen / qwen_compose / upscale_video 等），
# 长口播/新闻数字人起渲时同一轮心跳会同时出现「GPU busy: 1 个进程」+「渲染进程: 无」，
# 并在 09:10（08:00–09:00 计划 0 窗之后）误发 gpu-window-idle。统一为 _gpu_busy()：
# 本机渲染进程（含 gpu_gate 持锁的 GPU 脚本）或 活 gpu.lock（pid 存活/未过期）都算忙。
# 2026-12-15 主管评审：**strict_qc 已排除**（CPU/whisper 重、不占 GPU）——
# 它若被算"忙"，GPU 真空转时会被遮住（假阴性）。
GPU_PROC_PAT = ("tela_shot|tela_run|tela_assemble|h3_|"
                "comfy_gen|qwen_compose|upscale_video|faceswap_reactor")


def _gpu_busy():
    """本机 GPU 忙判据：渲染进程或活 gpu.lock。返回 (busy: bool, 证据: str)。

    2026-12-15 15:45 主管：旧版 `pgrep -fl <pattern>` 会把**命令行里提到 h3_/tela_ 的
    bash -c / grep / pgrep 包装进程**也算忙（实测 13:45=9 个、14:32=5 个「假忙」，
    遮住 47 分钟空转告警）。改为 ps 逐行判：**排除 shell/grep 包装 + 排除本心跳**；
    证据带 pid:cmd 便于复核。
    """
    pat = re.compile(GPU_PROC_PAT)
    skip_exe = {"bash", "sh", "zsh", "grep", "rg", "pgrep", "awk", "sed", "tail", "head"}
    procs = []
    try:
        out = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
        for line in out.splitlines():
            parts = line.strip().split(None, 1)
            if len(parts) < 2:
                continue
            pid, cmd = parts
            exe = os.path.basename(cmd.split()[0])
            if exe in skip_exe or exe in ("-bash", "-zsh"):
                continue
            # 2026-12-15：**只认"可执行/脚本名"**，不认"参数里提到 h3_" ——
            # 实测 deepseek-pro 的 pro.py 在 prompt 里写 h3_ 也被算忙（假忙 47min 的真凶之一）
            toks = cmd.split()
            names = []
            for t in toks[:4]:
                b = os.path.basename(t)
                if b.endswith(".py"):
                    names.append(b)
            names.append(exe)
            hit = next((n for n in names if pat.search(n)), "")
            if not hit:
                continue
            if any(n in ("heartbeat.py", "gpu_gate.py", "alert.py") for n in names):
                continue
            procs.append((pid, cmd[:120], hit))
    except Exception:
        procs = []
    if procs:
        ev = f"{len(procs)} 个:" + " | ".join(f"{p}:{n}" for p, _c, n in procs[:3])
        return True, ev
    try:
        import gpu_gate  # 同目录；持锁且 pid 存活、未过期
        st = gpu_gate.status()
        if st.get("held") and st.get("alive") and not st.get("stale"):
            return True, f"gpu.lock {st.get('engine')} pid={st.get('pid')}"
    except Exception:
        pass
    # 2026-12-15：ComfyUI 队列兜底（本机 ps 看不到远端/容器内的驱动进程）
    try:
        import gpu_gate
        cq = gpu_gate.comfy_queue() if hasattr(gpu_gate, "comfy_queue") else None
        if cq:
            run = (cq.get("queue_running") or cq.get("run") or []) if isinstance(cq, dict) else (cq[0] if isinstance(cq, (list, tuple)) else [])
            if run:
                return True, f"ComfyUI queue run={len(run)}"
    except Exception:
        pass
    return False, ""


def check_gpu(quiet):
    """看本机有没有渲染进程（tela/comfy 直跑，ComfyUI 队列为空不代表空闲）"""
    busy, evidence = _gpu_busy()
    if busy:
        say(f"GPU busy: {evidence}", quiet)
        return False
    say("GPU idle（无渲染进程）", quiet)
    return True

# ── 2026-12-14 00:08 误报治理：建队班 22:30 写队列时，把当晚 23:30–02:30 才出片的条目写成
# status=pending / gate=pending_production，文件本来就不存在。旧判据把「pending + 无文件」
# 一律当「缺成片文件」，于是 12-14 队列 00:00 落盘、生产刚起渲就发 urgent，把休假的 Owner
# 半夜叫醒（01:08 还会再报一次）。按公司「两段判据」改：先看该不该有（pending_production
# 且在生产夜窗口内 → 不该有），再看有没有；只有「ready 却缺」或「过了 03:00 收尾仍未出片」
# 才是真异常。发布前另有 08:15/12:15/17:45 precheck 兜底，不会静默空发。
PRODUCTION_WINDOW_START = "22:30"   # 22:30 建队 → 23:30 起渲
PRODUCTION_DEADLINE = "03:00"       # 02:30 收尾，03:00 后仍缺 = 真异常


def _in_production_window(now):
    """22:30（建队）→ 次日 03:00（收尾）之间，pending_production 条目缺文件属正常态。"""
    hm = now.strftime("%H:%M")
    return hm >= PRODUCTION_WINDOW_START or hm < PRODUCTION_DEADLINE


def _queue_missing_split(items, now):
    """把「待发但缺文件」的条目分成 (真异常, 生产窗口内正常)。"""
    real, in_prod = [], []
    for it in items:
        if it.get("status") not in ("ready", "pending"):
            continue
        if os.path.exists(os.path.join(ROOT, it.get("file") or "")):
            continue
        if it.get("gate") == "pending_production" and _in_production_window(now):
            in_prod.append(it.get("slug"))
        else:
            real.append(it.get("slug"))
    return real, in_prod


def check_queue(quiet):
    today = datetime.date.today().isoformat()
    p = os.path.join(ROOT, "content", "queue", f"{today}.json")
    if not os.path.exists(p):
        alert("queue-missing", "今天没有队列文件", f"{p} 不存在；08:30/12:30/18:00 可能空发", quiet)
        return
    q = json.load(open(p, encoding="utf-8"))
    items = q.get("items") or []
    real_miss, in_prod = _queue_missing_split(items, datetime.datetime.now())
    pub = [i for i in items if i.get("status") == "published"]
    wait = [i for i in items if i.get("status") in ("ready", "pending")]
    tail = f" / 生产中 {len(in_prod)}（生产夜窗口内，不告警）" if in_prod else ""
    say(f"queue: {len(items)} 条 / 已发 {len(pub)} / 待发 {len(wait)} / 缺文件 {len(real_miss)}{tail}", quiet)
    if real_miss:
        alert("queue-missing-file", "队列有条目缺成片文件", f"缺文件：{', '.join(real_miss)}", quiet)

def check_pool(quiet):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "buffer_scan.py")],
                       capture_output=True, text=True, timeout=180)
    m = re.search(r"缓冲池 (\d+) 条", r.stdout or "")
    n = int(m.group(1)) if m else None
    say(f"pool: {n} 条可上档（{now().strftime('%H:%M')}）", quiet)
    if n is not None and n < 3:
        alert("pool-low", "缓冲池不足 3 条", f"当前 {n} 条（截至 {now().strftime('%H:%M')}），假期容易断档", quiet)


# 2026-12-13 新增：交接期 / 计划性停渲豁免（值班经理 17:1x 请求；D-20261213-09）
EXPECTED_IDLE_WINDOWS = [("16:50", "17:10"), ("23:05", "23:45"), ("04:55", "05:40")]


def _in_expected_window(now_dt):
    hm = now_dt.strftime("%H:%M")
    for a, b in EXPECTED_IDLE_WINDOWS:
        if a <= hm <= b:
            return f"交接期 {a}-{b}"
    p = os.path.join(STATE, "gpu-idle-expected.yaml")
    if os.path.exists(p):
        # 2026-12-14 CFO 令：豁免文件必须「带日期时刻 + owner」，24h 自动失效；
        # 过期/无日期/无 owner → 不静默跳过（告警 + 忽略），防止把告警关死
        try:
            txt = open(p, encoding="utf-8").read()
            until = owner = None
            for line in txt.splitlines():
                if line.strip().startswith("until:"):
                    until = line.split(":", 1)[1].strip().strip('"\'')
                if line.strip().startswith("owner:"):
                    owner = line.split(":", 1)[1].strip().strip('"\'')
            if not until or not owner:
                return None   # 缺 until/owner → 不豁免（调用方会告警一次）
            has_date = any(ch.isdigit() for ch in until[:4]) and len(until) >= 10
            if not has_date:
                say(f"gpu-window: 豁免文件 until={until!r} 无日期 → 忽略（CFO 令：必须带日期时刻）", True)
                return None
            try:
                until_dt = datetime.datetime.fromisoformat(until.replace(" ", "T"))
            except Exception:
                return None
            if now_dt > until_dt:
                say(f"gpu-window: 豁免文件已过期（until={until}, owner={owner}）→ 忽略并告警", True)
                alert("gpu-exempt-expired", "【豁免文件过期】gpu-idle-expected.yaml 未清理",
                      f"until={until} owner={owner} 已过期；告警不再静默跳过。\n"
                      "处置：确认卡是否真空转；如需豁免请重写带日期时刻的新文件。", True, ttl=6 * 3600)
                return None
            if (until_dt - now_dt).total_seconds() > 24 * 3600:
                say(f"gpu-window: 豁免文件有效期 >24h（until={until}）→ 忽略", True)
                return None
            return f"计划性空闲（until {until}, owner {owner}）"
        except Exception:
            pass
    return None


def _last_busy_hm(vals):
    """最近一次 >30% 出现在第几段（当前进行中段会明确写「当前段」；旧版「1 段前」= 当前段）"""
    for i in range(len(vals) - 1, -1, -1):
        if vals[i] and vals[i] > 30:
            if i == len(vals) - 1:
                return "当前段（进行中）>30%"
            return f"{len(vals)-i} 段前（>30%）"
    return None


def _window_last3(raw_avg):
    """最近 3 个非空 10 分钟桶：[(桶序号, 利用率), ...]；不足 3 桶返回 None。"""
    pairs = [(i, v) for i, v in enumerate(raw_avg or []) if v is not None]
    return pairs[-3:] if len(pairs) >= 3 else None


def _window_plan_avg(last, plan):
    """计划感知：按被平均的 3 个桶各自所属小时的 expected 取均值（缺失 → None）。

    2026-12-15 修：旧版拿「当前小时 expected」判「过去 30 分钟」——08:00–09:00 是计划 0
    发布窗，09:10 的窗里 20/30 分钟本来就是 0；即使 09:00 准点满速起渲，avg 也只有
    ~33%，必 < 75% → 每天 09:10 必误报。改为窗口对齐后，09:10 窗 expected=60 → 线 45。
    真空转（全 0%）不受影响：0 < 45 照告警/自动派单。
    """
    if not plan:
        return None
    exps = [float(plan[i // 6]) for i, _ in last if 0 <= i // 6 < len(plan)]
    return sum(exps) / len(exps) if exps else None


def check_gpu_window(quiet):
    """白天窗口 09:00-23:00：近 30 分钟均值 < 窗口计划−15pp 且无渲染进程 → 告警。

    口径：D-20261213-15 / D-20261213-07b / D-20261214-25 / D-20261214-42 / D-20261214-45。
    """
    now_dt = datetime.datetime.now()
    if not (9 <= now_dt.hour < 23):
        return
    exempt = _in_expected_window(now_dt)
    if exempt:
        say(f"gpu-window: 跳过（{exempt}）", quiet)
        return
    try:
        d = json.loads(urllib.request.urlopen(
            f"http://192.168.178.132:8080/api/gpu/day?day={datetime.date.today().isoformat()}",
            timeout=10).read())
        raw_avg = d.get("avg") or []
    except Exception:
        say("gpu-window: 取不到", quiet); return
    last = _window_last3(raw_avg)
    if not last:
        return
    vals = [v for v in raw_avg if v is not None]
    last3 = [v for _, v in last]
    avg = sum(last3) / len(last3)
    busy, busy_ev = _gpu_busy()
    say(f"gpu-window(09-23): 近30分钟均值 {avg:.0f}% | 渲染进程 {'有' if busy else '无'}"
        + (f"（{busy_ev}）" if busy else ""), quiet)

    # 2026-12-14 23:47 CFO：目标 80%；告警要带「计划性」判断（别刷屏）
    # 读 state/gpu-plan-<day>.json 的 hourly expected：expected=0 视为计划性空窗（不告警）
    _exp = None
    _plan = None
    try:
        _pp = os.path.join(STATE, f"gpu-plan-{datetime.date.today().isoformat()}.json")
        _pd = json.load(open(_pp, encoding="utf-8"))
        _plan = _pd["expected_pct_by_hour"]
        _exp = _plan[now_dt.hour]
    except Exception:
        _exp = None
    _win_exp = _window_plan_avg(last, _plan)
    _thr = 80 if _win_exp is None else min(80, max(0, round(_win_exp) - 15))
    if _exp is not None and _exp == 0:
        say(f"gpu-window: 计划性空窗（{now_dt.hour:02d}时 expected=0，D-20261214 排表）→ 不告警", quiet)
        try:   # 2026-12-15：早 return 也要清 dedup，否则下一小时真空转会被旧 TTL 吞掉
            _d = json.load(open(DEDUP, encoding="utf-8"))
            if "gpu-window-idle" in _d:
                _d.pop("gpu-window-idle"); json.dump(_d, open(DEDUP, "w", encoding="utf-8"))
        except Exception:
            pass
        return
    if avg < _thr and not busy:
        # 证据：功率/占用/lock/最近忙时点，让值班 1 秒判断「真空转 vs 计划性停」
        try:
            nv = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,power.draw", "--format=csv,noheader"],
                                capture_output=True, text=True, timeout=8).stdout.strip()
        except Exception:
            nv = "n/a"
        lock = os.path.join(STATE, "gpu.lock")
        lock_owner = "-"
        if os.path.exists(lock):
            try:
                lock_owner = open(lock, encoding="utf-8").read().strip()[:40]
            except Exception:
                lock_owner = "?"
        last_busy = f"{last_busy_hm}" if (last_busy_hm := _last_busy_hm(vals)) else "n/a"

        # 2026-12-14 CFO 令③：白天窗 GPU <20% 持续 20 分钟 → **自动派 backlog**（不只告警）
        if avg < 20 and 9 <= now_dt.hour < 20:
            try:
                cand = _pick_backlog()
                dp = os.path.join(STATE, "gpu-dispatch.json")
                payload = {"at": now_dt.isoformat(timespec="seconds"), "avg": round(avg, 1),
                           "candidates": cand, "note": "heartbeat 自动派单：白天窗空转 ≥20 分钟"}
                json.dump(payload, open(dp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
                if cand:
                    alert("gpu-dispatch", "【空转派单】白天窗 GPU 空转 → 请执行方接 backlog",
                          f"近 30 分钟均值 {avg:.0f}%（<20%）｜候选：{', '.join(cand[:3])}\n"
                          "执行方：按 state/gpu-dispatch.json 取一条上卡（spec/素材须已就绪）；"
                          "若不可用请回一条原因。\n"
                          "规则：D-20261214（CFO 23:02）——空转不许只告警，必须派得出手。",
                          quiet, ttl=1800)
                else:
                    say("gpu-dispatch: 无 backlog 候选（需补 ≥3 条可渲任务）", quiet)
            except Exception as e:
                say(f"gpu-dispatch FAIL {str(e)[:80]}", quiet)

        _win_txt = f"{_win_exp:.0f}%" if _win_exp is not None else "未知"
        _exp_txt = f"{_exp}%" if _exp is not None else "未知"
        alert("gpu-window-idle", "白天窗口 GPU 利用率低（带判据）",
              f"近 30 分钟均值 {avg:.0f}%（本30分钟窗计划 {_win_txt}｜本小时 {_exp_txt}）｜目标 80%（鸣总 2026-12-14 定），告警线 {_thr}%｜nvidia-smi: {nv}（本机无卡时 n/a，权威看 Pi 桶）｜渲染进程: {'有' if busy else '无'}｜gpu.lock: {lock_owner}｜最近一次 >30%: {last_busy}\n"
              f"若这是计划性停渲：写 state/gpu-idle-expected.yaml（until: 必须带日期时刻 ISO + owner 必填，>24h 无效，D-20261214-42）才停止告警。\n"
              f"否则按 D-20261213-07：立刻喂 backlog（变体/超分/备用镜）。",
              quiet, ttl=1200)  # 20 分钟，不再 1 小时
    else:
        # GPU 恢复忙 → 解除去重键，下次真掉下去能立刻再报
        try:
            d = json.load(open(DEDUP, encoding="utf-8"))
            if "gpu-window-idle" in d:
                d.pop("gpu-window-idle"); json.dump(d, open(DEDUP, "w", encoding="utf-8"))
        except Exception:
            pass

def _pick_backlog():
    """挑「可立刻上卡」的 backlog（2026-12-14 修：旧版 glob backlog-* 会把已完成成品当待跑任务）。

    可上卡 = spec 存在 + 静帧齐（stills 且 G0 已签 .feet-checked）+ 未在队列/未发布
             + 未完成（无 final/qc）+ 不在缓冲池 + 不在已判死清单。
    来源：state/backlog/README-*.md 里声明的 spec 路径；无声明则退化为扫描 content/*/*.json 中
    带 demand 且未被队列引用、且输出目录存在 stills/ 的 spec。
    2026-12-15 修（D-20261215-10）：12-16 队列未建时，c23/c24 已出 final+qc 并进 buffer，
    旧判据 `stills or final.mp4` 把两条成品当「可上卡」返回（违反 D-20261214-26）。
    """
    import glob as _g
    out = []
    q_slugs = set()
    for qp in _g.glob(os.path.join(ROOT, "content", "queue", "*.json")):
        try:
            for it in (json.load(open(qp, encoding="utf-8")).get("items") or []):
                q_slugs.add(it.get("slug"))
        except Exception:
            pass
    # 已完成/已入池的成品：不许再当待渲任务派（D-20261214-26）
    done_slugs = set()
    try:
        for it in (json.load(open(os.path.join(STATE, "buffer.json"), encoding="utf-8")).get("items") or []):
            if it.get("slug"):
                done_slugs.add(it["slug"])
    except Exception:
        pass

    # 2026-12-15 值班/F4：**已经有渲单（in-flight）的 slug 不再派** —— 否则 backlog 会重复派同一单
    try:
        _orders = os.listdir(os.path.join(ROOT, "state", "render-orders"))
    except Exception:
        _orders = []
    try:
        _inbox = []
        for _d in os.listdir(os.path.join(ROOT, "state", "render-orders", "_inbox")):
            _pp = os.path.join(ROOT, "state", "render-orders", "_inbox", _d)
            if os.path.isfile(_pp) and _d.endswith(".md"):
                try:
                    _inbox.append((_d, open(_pp, encoding="utf-8", errors="ignore").read()))
                except Exception:
                    pass
    except Exception:
        _inbox = []

    def _has_order(slug):
        for fn in _orders:
            if slug and slug in fn and fn.endswith(".md"):
                return True
        for _fn, txt in _inbox:
            if slug and slug in txt:
                return True
        return False

    def _ready(slug):
        """spec 的素材是否真就绪：stills + G0 签核 + 无 final/qc + 未在渲单里。"""
        od = os.path.join(ROOT, "content", "output", slug)
        if slug in q_slugs or slug in done_slugs:
            return False
        if _has_order(slug):
            return False
        if os.path.exists(os.path.join(od, "final.mp4")) or os.path.exists(os.path.join(od, "qc.json")):
            return False
        return (os.path.isdir(os.path.join(od, "stills"))
                and os.path.exists(os.path.join(od, "stills", ".feet-checked")))

    # 1) README 声明的 spec 路径
    for md in _g.glob(os.path.join(ROOT, "state", "backlog", "README-*.md")):
        try:
            for m in re.finditer(r"(content/[\w\-/]+\.json)", open(md, encoding="utf-8").read()):
                sp = os.path.join(ROOT, m.group(1))
                if os.path.exists(sp):
                    slug = os.path.splitext(os.path.basename(sp))[0]
                    if slug in out:
                        continue
                    if _ready(slug):
                        out.append(slug)
        except Exception:
            pass
    # 2) 兜底：扫 spec（有 demand、未进队列、stills+G0 存在、未完成）
    if not out:
        for sp in _g.glob(os.path.join(ROOT, "content", "*", "*.json")):
            try:
                d = json.load(open(sp, encoding="utf-8"))
            except Exception:
                continue
            slug = os.path.splitext(os.path.basename(sp))[0]
            if not d.get("demand") or slug in out:
                continue
            if _ready(slug):
                out.append(slug)
    # 2026-12-15 CFO 00:02 裁：**日期过滤分层**
    #   短片   → 目标日 ≤ 明天（证据衰减快）
    #   长口播 → 目标日 ≤ **后天**（shelf-life 长；夜班 02:30–08:00 可预产）
    import datetime as _dt
    d1 = (_dt.date.today() + _dt.timedelta(days=1)).strftime("%Y%m%d")
    d2 = (_dt.date.today() + _dt.timedelta(days=2)).strftime("%Y%m%d")
    def _day_of(slug_):
        m = re.match(r"^(\d{8})", slug_ or "")
        return m.group(1) if m else ""
    def _is_long(slug_):
        s_ = (slug_ or "").lower()
        return ("longform" in s_) or ("talkhead" in s_) or ("long-01" in s_)
    out = [x for x in out if _day_of(x) and _day_of(x) <= (d2 if _is_long(x) else d1)]
    return out[:3]


def _fresh(path, max_min=20):
    """2026-12-15 CFO：任何"读文件/读日志"的判据先看新鲜度（>N 分钟 → 标 stale/实时复核）。"""
    try:
        age = (time.time() - os.path.getmtime(path)) / 60.0
        return age <= max_min, age
    except Exception:
        return False, None


def check_whisper_locked(quiet):
    """2026-12-16 00:05 过载事故：ad-hoc `whisper` CLI 绕过 whisperq 的全局锁 → 多路并行。
    检测：有 whisper 进程在跑，但其父进程不是 whisperq.py（且 /tmp/whisper.lock 未被持有）→ 告警。"""
    try:
        out = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True).stdout
    except Exception:
        return
    rows = {}
    for line in (out or "").splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) == 3:
            rows[parts[0]] = (parts[1], parts[2])
    bad = []
    for pid, (ppid, cmd) in rows.items():
        first = os.path.basename(cmd.split()[0])
        if first != "whisper" and "/bin/whisper" not in cmd.split()[0]:
            continue
        parent_cmd = (rows.get(ppid) or ("", ""))[1]
        if "whisperq.py" in parent_cmd:
            continue
        bad.append(f"{pid}(parent={os.path.basename(parent_cmd.split()[0] if parent_cmd else '?')})")
    if bad:
        say(f"whisper: **未走 whisperq 锁** {len(bad)} 路：{','.join(bad[:4])}", quiet)
        alert("whisper-unlocked", "有 whisper 绕过全局锁（whisperq.py）",
              f"未走锁的 whisper 进程：{', '.join(bad[:4])}\n"
              "规则：ASR 一律走 `python3 scripts/whisperq.py ...`（/tmp/whisper.lock 全局串行）；"
              "ad-hoc CLI 直接调 whisper 会与 strict_qc 并行 → 00:05 过载事故根因。", quiet, ttl=1800)
    else:
        say("whisper: 无绕过锁的进程", quiet)


def check_machine(quiet):
    """机器负载/内存（2026-12-15 19:16 重启后 CFO 要求：之前没有内存/负载记录 → 现在开始记）。"""
    import shutil
    try:
        l1, l5, l15 = os.getloadavg()
    except Exception:
        return
    ncpu = os.cpu_count() or 1
    rec = {"at": now().isoformat(timespec="seconds"), "load": [round(l1, 2), round(l5, 2), round(l15, 2)], "cpu": ncpu}
    # 内存：sysctl 总内存 + vm_stat 空闲页（macOS）；Linux 退回 /proc/meminfo
    free_ratio = None
    try:
        total = int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True).stdout.strip())
        vs = subprocess.run(["vm_stat"], capture_output=True, text=True).stdout
        page = 4096
        for line in vs.splitlines():
            if "page size of" in line:
                try:
                    page = int(line.split("page size of")[1].split()[0])
                except Exception:
                    pass
        # macOS「Pages free」天然很小（文件缓存占大头）→ 用 **free+inactive+speculative 作可用**
        free = 0
        for line in vs.splitlines():
            st = line.strip()
            if st.startswith("Pages free") or st.startswith("Pages inactive") or st.startswith("Pages speculative"):
                try:
                    free += int(st.split(":")[1].strip().rstrip("."))
                except Exception:
                    pass
        free_ratio = round(100.0 * free * page / total, 1) if total else None
    except Exception:
        free_ratio = None
    rec["mem_free_pct"] = free_ratio
    try:
        d = json.load(open(os.path.join(STATE, "machine-load.json"), encoding="utf-8"))
    except Exception:
        d = []
    if isinstance(d, list):
        d.append(rec)
        json.dump(d[-2000:], open(os.path.join(STATE, "machine-load.json"), "w", encoding="utf-8"), ensure_ascii=False)
    say(f"machine: load={rec['load']} cpu={ncpu} mem_free={free_ratio}%", quiet)
    # 告警线：load5 > 2×核数（明显超载），或空闲内存 <4%
    if l5 > 2 * ncpu or (free_ratio is not None and free_ratio < 5.0):
        alert("machine-load", "机器过载/内存告急",
              f"load(1/5/15)={rec['load']} cpu={ncpu}｜mem_free={free_ratio}%"
              "｜处置：看 top/ps 内存大头；必要时停非关键任务（不碰发布/长口播渲）", quiet, ttl=1800)


def _clear_dedup(key):
    """登录已确认 OK → 清掉该 key 的 dedup。

    2026-12-15 19:32 误报把 login-fail 的 TTL 设成 60min；若不清，之后 60 分钟内真失效
    （即使实时 preflight 已判失败）会被 alert() 的 dedup 静默吞掉（独立核验 verifier 指出的遗留风险）。
    """
    try:
        d = json.load(open(DEDUP, encoding="utf-8"))
        if key in d:
            d.pop(key, None)
            json.dump(d, open(DEDUP, "w", encoding="utf-8"))
    except Exception:
        pass


def sph_preflight_kind(rc, out=""):
    """2026-12-17 18:28 CFO P0：sph preflight 三态按退出码（ok/login/ego/unknown）。"""
    if rc == 0:
        return "ok"
    if rc == 2 or "LOGIN_REQUIRED" in (out or ""):
        return "login"
    if rc == 3 or "EGO_ERR" in (out or ""):
        return "ego"
    return "unknown"


def check_login(quiet):
    p = os.path.join(STATE, "platform-keepalive.log")
    if not os.path.exists(p):
        say("login: 无心跳日志", quiet); return
    last = {}
    for line in open(p, encoding="utf-8", errors="ignore").read().splitlines()[-40:]:
        # D-20261215-08：按「时间戳后第 1 个字段 = 平台」认结果行。
        # 旧写法 `f" {plat} " in line` 会被 `QUIET_WINDOW sph …` 这类说明行覆盖掉真正的 AUTH_FAIL 行
        # （2026-12-15 07:09/07:24/07:39 心跳误报「失效 0」，计划窗口内看似静默实为漏检）。
        parts = line.split()
        if len(parts) >= 2 and parts[1] in ("sph", "douyin", "xhs"):
            last[parts[1]] = line
    bad = [p_ for p_, l in last.items() if "AUTH_FAIL" in l]
    # D-20261214-43：计划内登录失效窗口（state/login-expected-down.yaml，到 until 自动失效）内不重复告警；
    # 窗口内登录页已关、无码可扫，重复「需扫码」无意义且会整夜叫醒休假的鸣总。窗口外/缺字段/过期照旧告警。
    quiet_bad, real_bad, notes = _split_login_expected(bad)
    tail = f"（计划内窗口静默 {len(quiet_bad)}：{','.join(quiet_bad)}）" if quiet_bad else ""
    say(f"login: {len(last)} 平台有记录, 失效 {len(bad)}{tail}", quiet)
    for p_ in quiet_bad:
        say(f"login: {p_} 处于计划内登录失效窗口 → 不告警（{notes.get(p_, '')}）", quiet)
    # 2026-12-15 19:32 误报修复：keepalive 每小时才写一次，登录 19:00 已恢复但日志仍是 18:40 AUTH_FAIL
    # → 告警前**对 sph 实时 preflight 复核**（OK 就不告警；日志旧 ≠ 现在坏）
    if real_bad:
        _still = []
        _ego_unknown = []
        for p_ in real_bad:
            if p_ == "sph":
                try:
                    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "preflight_sph.py")],
                                       capture_output=True, text=True, timeout=40)
                    out = (r.stdout or "") + (r.stderr or "")
                    # 2026-12-17 18:28 CFO P0：**按退出码三态**（ok/login/ego/unknown）；ego 只算"通道异常"不算失效
                    _kind = sph_preflight_kind(r.returncode, out)
                    if _kind == "ok":
                        say("login: sph keepalive 旧记录=AUTH_FAIL，但**实时 preflight OK** → 不告警（日志滞后）", quiet)
                        _clear_dedup("login-fail")  # 已确认 OK → 不留误报的 dedup 吞掉下次真失效
                        continue
                    if _kind in ("ego", "unknown"):
                        _api_ok = False
                        try:
                            _pc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sph_api_precheck.py")],
                                                 capture_output=True, text=True, timeout=60)
                            _api_ok = "API_OK" in ((_pc.stdout or "") + (_pc.stderr or ""))
                        except Exception:
                            pass
                        if _api_ok:
                            say(f"login: sph {_kind} 通道异常，但 sph_api_precheck=API_OK → **不告警/不写扫码**（非登录失效）", quiet)
                            _clear_dedup("login-fail")
                            continue
                        _ego_unknown.append(p_)
                        continue
                except Exception as _exc:
                    # 2026-12-17 18:45 CFO：**preflight 异常不落 _still**（会发「需扫码」误报）→ 走 ego/unknown 通道
                    _api_ok = False
                    try:
                        _pc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sph_api_precheck.py")],
                                             capture_output=True, text=True, timeout=60)
                        _api_ok = "API_OK" in ((_pc.stdout or "") + (_pc.stderr or ""))
                    except Exception:
                        pass
                    if _api_ok:
                        say("login: sph preflight 异常但 sph_api_precheck=API_OK → 不告警/不写扫码（非登录失效）", quiet)
                        _clear_dedup("login-fail")
                        continue
                    say(f"login: sph preflight 异常（{str(_exc)[:60]}）→ 归 ego/未知，不叫扫码", quiet)
                    _ego_unknown.append(p_)
                    continue
            _still.append(p_)
        if _still:
            alert("login-fail", f"平台登录失效：{','.join(_still)}", "需扫码；见 state/platform-keepalive.log", quiet)
        if _ego_unknown:
            alert("login-ego-unknown", f"平台登录通道异常（ego 不可判）：{','.join(_ego_unknown)}",
                  "**先跑 sph_api_precheck**（API_OK=非登录失效，不叫扫码）；仍不可判见 state/platform-keepalive.log", quiet)
    else:
        # 登录正常（或仅计划内窗口）→ 清掉上次 login-fail 的 dedup（D-20261215-14 补：19:32 误报后遗留）
        _clear_dedup("login-fail")

def retry_pending_alerts(quiet):
    """2026-12-15：发送失败的告警入 state/alerts-pending.json，下一轮心跳重试（最多 3 次）。"""
    _pq = os.path.join(STATE, "alerts-pending.json")
    if not os.path.exists(_pq):
        return
    try:
        pl = json.load(open(_pq, encoding="utf-8"))
    except Exception:
        return
    keep = []
    for it in pl:
        try:
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                            "--level", "urgent", "--title", it.get("title", ""), "--body", it.get("body", "")],
                           capture_output=True, text=True, timeout=45)
            say(f"ALERT_RETRY_OK {it.get('key')}", quiet)
        except Exception:
            it["tries"] = int(it.get("tries") or 1) + 1
            if it["tries"] <= 3:
                keep.append(it)
            else:
                say(f"ALERT_RETRY_DROP {it.get('key')}（3 次失败）", quiet)
    try:
        json.dump(keep, open(_pq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass


def check_backlog_stock(quiet):
    """2026-12-15 CFO 令（D-20261214-42）：backlog 可上卡库存——22:30 建队列时播报；<3 条飞书告警。"""
    if not (22 <= datetime.datetime.now().hour <= 23):
        return
    try:
        n = len(_pick_backlog())
    except Exception as e:
        say(f"backlog-stock: 取不到 {str(e)[:60]}", quiet)
        return
    # 2026-12-16 CFO D-20261216-07（B主+A辅）：**双指标** = 备片 ≥12 天 + 待渲可上卡 ≥1（保池期）
    _buf = None
    try:
        _b = json.load(open(os.path.join(STATE, "buffer.json"), encoding="utf-8"))
        _items = _b.get("items") or _b.get("approved") or []
        _buf = len([x for x in _items if x.get("status") != "used"])
    except Exception:
        _buf = None
    say(f"backlog-stock: **备片 {_buf if _buf is not None else '?'} 条（目标 ≥12 天）｜待渲可上卡 {n} 条（保池期 ≥1 / 非保池 ≥3）**", quiet)
    if n < 3:
        alert("backlog-low", "backlog 可上卡 <3（库存缺口）",
              f"当前可上卡 {n} 条（要求 ≥3；D-20261214-42）｜备片 {_buf if _buf is not None else '?'} 条（目标 ≥12）。\n"
              "处置：产品/开发今晚补「0 新图可上卡」候选（c24 3shot / 长口播续集 / 池内已签备片），"
              "或写清为什么补不出。", quiet, ttl=12 * 3600)


def check_send_fail(quiet):
    """2026-12-15：session_send 失败必须「可见」——发送方写 state/send-fail.log（ts 目标 错误）。
    近 60 分钟有记录 → 告警（key=send-fail），提示：改用 inbox 双写 / 重试 / 查通信开关。
    """
    p_ = os.path.join(STATE, "send-fail.log")
    if not os.path.exists(p_):
        return
    try:
        lines = [l.strip() for l in open(p_, encoding="utf-8", errors="ignore").read().splitlines() if l.strip()]
    except Exception:
        return
    import datetime as _dt
    now = _dt.datetime.now()
    recent = []
    for l in lines[-40:]:
        m = re.match(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})", l)
        if not m:
            continue
        try:
            t = _dt.datetime.fromisoformat(m.group(1))
        except Exception:
            continue
        if (now - t).total_seconds() <= 3600:
            recent.append(l)
    say(f"send-fail: 近 60 分钟 {len(recent)} 条 session_send 失败记录", quiet)
    if recent:
        alert("send-fail", "session_send 有失败（消息未送达）",
              "最近记录：\n" + "\n".join(recent[-3:]) +
              "\n处置：① 改 inbox 双写（render-orders/_inbox/）② 重试或换通道 ③ 催方 2 次无回先查 inbox/通信开关",
              quiet, ttl=3600)


def check_publish_fail(quiet):
    """最近 2 小时有 failed 才告警；同 slug+平台之后已 success 的不算（自愈闭环）。

    2026-12-13 22:08 误报：slot5 22:03:52 失败、22:05:10 重试成功，心跳只看到
    failed 行又发了一条 urgent。判据改成「按 slug+平台看最后一次结果」。
    """
    p = os.path.join(STATE, "publish-channels.log")
    if not os.path.exists(p): return
    cutoff = now() - datetime.timedelta(hours=2)
    recs = []   # (ts, slug, plat, status, raw)
    for line in open(p, encoding="utf-8", errors="ignore").read().splitlines()[-200:]:
        if not re.match(r"^\d{4}-\d{2}-\d{2}T", line): continue
        try:
            ts = datetime.datetime.fromisoformat(line[:25].replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=datetime.timezone.utc)
        except Exception:
            continue
        parts = line[26:].split()
        if len(parts) < 3:
            continue
        recs.append((ts, parts[0], parts[1], parts[2], line[:120]))
    bad, healed = [], []
    for ts, slug, plat, status, raw in recs:
        if ts < cutoff or status != "failed":
            continue
        # 之后同 slug+平台 成功过 → 视为自愈，不告警
        if any(t2 >= ts and s2 == slug and p2 == plat and st2 == "success"
               for t2, s2, p2, st2, _ in recs):
            healed.append(raw); continue
        bad.append(raw)
    if healed:
        # 2026-12-13 修：同一次失败被两条链路各写一行 → 计数翻倍（今晚 22:03:52 的 v10 就是 2 行同一事件）
        # 按 (slug, 平台, 小时) 去重后再报数
        _uk = []
        for _raw in healed:
            _pp = _raw[26:].split()
            _k = (_pp[0], _pp[1], _raw[:13]) if len(_pp) >= 3 else (_raw, "", "")
            if _k not in _uk:
                _uk.append(_k)
        say(f"publish: {len(_uk)} 次失败已被后续成功覆盖（自愈，不告警）：" +
            "；".join(f"{a}/{b}@{c[11:13]}时" for a, b, c in _uk), quiet)
    if bad:
        alert("publish-fail", "最近 2 小时有发布失败", "\n".join(bad[-5:]), quiet)
    elif not healed:
        say("publish: 最近 2 小时无失败记录", quiet)

def check_publish_due(quiet):
    """2026-12-17 20:48 CFO P0：**到点 +10min 队列应 published 却没有 → 告警**。
    （check_publish_fail 只看「失败」→ 无发布动作时静默；12:30 c23 被 REFUSE_TOO_SOON 拒了没人知道）"""
    import json as _j
    tz = datetime.timezone(datetime.timedelta(hours=0))
    nowu = datetime.datetime.now(tz)
    qp = os.path.join(ROOT, "content", "queue", f"{nowu.date().isoformat()}.json")
    if not os.path.exists(qp):
        return
    try:
        q = _j.load(open(qp, encoding="utf-8"))
    except Exception:
        return
    sched = q.get("schedule") or {}
    items = {it.get("slot"): it for it in (q.get("items") or [])}
    _empty = set(q.get("empty_slots") or [])
    for hhmm, slots in sched.items():
        # 2026-12-23 发布班：**empty_slots 不算「应发」**（c30 撤档/空槽报备不该误报）
        slots = [sl for sl in (slots or []) if sl not in _empty]
        if not slots:
            continue
        try:
            h, m = [int(x) for x in hhmm.split(":")]
            due = nowu.replace(hour=h, minute=m, second=0, microsecond=0)
        except Exception:
            continue
        # 2026-12-18 CFO D-03②：**档期前 12min 兜底**（08:18–08:30 心跳复查发布进程在不在；08:25 那次会命中）
        # 2026-12-25 发布班/值班：**档前预提醒 3 次误报（08:22/12:24/17:56，任务均到点正常发成）**
        # → 档前 窗口从 12min 收窄到 ≤1min（到点后 由下方 +10min 未发 检测 兜底，不算误报）
        if due - datetime.timedelta(minutes=1) <= nowu < due:
            try:
                _r = subprocess.run(["pgrep", "-f", "daily_publish.py|publish_platform|publish_sph_api|publish_all"],
                                    capture_output=True, text=True, timeout=20)
                if not (_r.stdout or "").strip():
                    alert(f"publish-not-started-{hhmm}", f"{hhmm} 档 1min 内未见发布进程",
                          f"队列 slot{slots} 仍待发；到点后 +10min 未发 会再报（见 publish-missed）", quiet)
            except Exception:
                pass
            continue
        if not (due + datetime.timedelta(minutes=10) <= nowu <= due + datetime.timedelta(hours=3)):
            continue
        for sl in slots:
            if sl in _empty:
                continue
            it = items.get(sl)
            if not it:
                continue
            if it.get("status") in ("published", "published_partial", "deferred", "rejected", "cancelled", "blocked"):
                continue
            alert(f"publish-missed-{hhmm}-{sl}",
                  f"{hhmm} 档 slot{sl} 应发未发",
                  f"{hhmm} 已过 {int((nowu - due).total_seconds() // 60)} 分钟，队列 slot{sl} "
                  f"{it.get('slug')} 仍为 {it.get('status')}（应 published）｜queue={qp}", quiet)
    say("publish-due: 已核（到点+10min 应发未发检测）", quiet)


def check_sph_skipped(quiet):
    """2026-12-17 21:00 CFO：**preflight OK 但当天已发条 platforms 缺 sph → 告警 SPH_SKIPPED**
    （c23 12:53 走降级 dy+xhs 而 12:55 preflight 已 OK → 漏补没人催）"""
    import json as _j, subprocess as _sp
    tz = datetime.timezone(datetime.timedelta(hours=0))
    day = datetime.datetime.now(tz).date().isoformat()
    try:
        d = _j.load(__import__("urllib.request").request.urlopen(f"http://192.168.178.132:8080/api/company?day={day}", timeout=10))
    except Exception:
        return
    miss = []
    for i in (d.get("items") or []):
        if i.get("status") not in ("published", "published_partial"):
            continue
        pl = i.get("platforms") or []
        if isinstance(pl, str):
            try: pl = _j.loads(pl)
            except Exception: pl = []
        if "sph" not in pl:
            miss.append(i.get("slug"))
    if not miss:
        say("sph-skipped: 0", quiet); return
    try:
        r = _sp.run([__import__("sys").executable, os.path.join(ROOT, "scripts", "preflight_sph.py")],
                    capture_output=True, text=True, timeout=120)
        _oc = (r.stdout or "") + (r.stderr or "")
        # 2026-12-17 18:27：按退出码判（真 300342=exit2；ego 无判定=exit3）
        ok = (r.returncode == 0) and "300342" not in _oc and "LOGIN_REQUIRED" not in _oc and "EGO_ERR" not in _oc
    except Exception:
        ok = False
    if ok:
        alert("sph-skipped", "已发条缺视频号但 sph 登录 OK → 应补 sph",
              "preflight OK，但这些已发条 platforms 缺 sph：" + ",".join(miss[:6]), quiet)


SCHEDULE_DELAY_SEEN = os.path.join(STATE, "schedule-delay-seen.json")
SCHEDULE_DELAY_SEEN_TTL_DAYS = 7


def _schedule_delay_key(item):
    return f"{item['title']}|{item['scheduledAt']}|{item['deliveredAt']}"


def _load_schedule_delay_seen():
    """已告警过的「任务标题 + occurrence + 实际交付时刻」集合。

    2026-12-18 修：旧实现只看每个任务 lastDelivery 是否 >10min，同一批历史积压每小时重复告警
    （12-18 当天 22 项旧积压 + 6 项 10:50–13:03 重启风暴积压 → 08:46–14:34 至少 12 次）。
    现按 (title, scheduledAt, deliveredAt) 逐条去重：同一批只告警一次，新批次立刻告警。
    若 seen 文件不存在：先用当天已有 audit 里的条目做种（那些批次已经告过），避免上线后再补发一次旧积压。
    """
    try:
        d = json.load(open(SCHEDULE_DELAY_SEEN, encoding="utf-8"))
        if isinstance(d, dict) and isinstance(d.get("seen"), dict):
            return d
    except Exception:
        pass
    seen = {}
    try:
        fp = os.path.join(STATE, "audit", f"{datetime.date.today().isoformat()}-schedule-delay.json")
        for snap in json.load(open(fp, encoding="utf-8")):
            for it in (snap.get("late") or []):
                seen[_schedule_delay_key(it)] = snap.get("checked_at") or ""
    except Exception:
        pass
    return {"seen": seen, "updated_at": None}


def _save_schedule_delay_seen(seen):
    try:
        os.makedirs(STATE, exist_ok=True)
        json.dump(seen, open(SCHEDULE_DELAY_SEEN, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass


def _prune_schedule_delay_seen(seen, now_dt):
    cutoff = now_dt - datetime.timedelta(days=SCHEDULE_DELAY_SEEN_TTL_DAYS)
    keep = {}
    for k, v in (seen.get("seen") or {}).items():
        try:
            de = k.rsplit("|", 1)[1]
            dd = datetime.datetime.fromisoformat(de.replace("Z", "+00:00"))
            if dd >= cutoff:
                keep[k] = v
        except Exception:
            keep[k] = v
    seen["seen"] = keep


def check_schedule_delay(quiet):
    """2026-12-18 CFO D-20261218-01⑤②：**occurrence 与 delivered 差 >10min → 记 state/audit/ + 告警**。
    （12-17 21:40–12-18 06:10 全部积压，07:09 才一次性放行；DSH web OOM 崩溃）
    每批只告警一次（按 title+scheduledAt+deliveredAt 去重）；新批次立刻发，历史积压不重复。
    """
    p = os.path.expanduser("~/.dsh/storages/schedule.json")
    if not os.path.exists(p):
        return
    try:
        d = json.load(open(p, encoding="utf-8"))
        tasks = (d.get("tables") or d).get("tasks") or d.get("tasks") or {}
    except Exception:
        return
    late = []
    for k, v in tasks.items():
        if not isinstance(v, dict) or v.get("status") != "active":
            continue
        rec = v.get("record") or {}
        ld = v.get("lastDelivery") or {}
        sa, de = ld.get("scheduledAt"), ld.get("deliveredAt")
        if not sa or not de:
            continue
        try:
            a = datetime.datetime.fromisoformat(sa.replace("Z", "+00:00"))
            b = datetime.datetime.fromisoformat(de.replace("Z", "+00:00"))
        except Exception:
            continue
        dly = (b - a).total_seconds() / 60.0
        if dly > 10:
            late.append({"delay_min": round(dly, 1), "title": rec.get("title", "?")[:30],
                         "scheduledAt": sa, "deliveredAt": de})
    if not late:
        say("schedule-delay: 0（scheduled→delivered ≤10min）", quiet)
        return
    now_dt = datetime.datetime.now(datetime.timezone.utc)
    seen = _load_schedule_delay_seen()
    _prune_schedule_delay_seen(seen, now_dt)
    _save_schedule_delay_seen(seen)
    new = [x for x in late if _schedule_delay_key(x) not in seen["seen"]]
    backlog = len(late) - len(new)
    if not new:
        say(f"schedule-delay: 0 新增；历史积压 {len(late)} 项已告警过"
            f"（最大 {max(x['delay_min'] for x in late)}min，不重发）", quiet)
        return
    max_new = max(x["delay_min"] for x in new)
    max_all = max(x["delay_min"] for x in late)
    try:
        os.makedirs(os.path.join(STATE, "audit"), exist_ok=True)
        fp = os.path.join(STATE, "audit", f"{datetime.date.today().isoformat()}-schedule-delay.json")
        old = []
        if os.path.exists(fp):
            try: old = json.load(open(fp, encoding="utf-8"))
            except Exception: old = []
        old.append({
            "checked_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "late": late,
            "new_late": new,
            "backlog_already_alerted": backlog,
            "max_delay_new": max_new,
            "max_delay_all": max_all,
        })
        json.dump(old, open(fp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass
    title = f"调度投递延迟：新增 {len(new)} 项 >10min（最大 {max_new}min）"
    if backlog:
        title += f"；历史积压 {backlog} 项已告警"
    body = "；".join(f"{x['title']} {x['delay_min']}min" for x in new[:6])
    if len(new) > 6:
        body += f"；另 {len(new) - 6} 项见 state/audit/"
    body += "｜已记 state/audit/（DSH 宿主问题找 IT）"
    import hashlib as _hl
    batch = _hl.sha1(",".join(sorted(_schedule_delay_key(x) for x in new)).encode()).hexdigest()[:12]
    ok = alert(f"schedule-delay:{batch}", title, body, quiet, ttl=6 * 3600)
    if ok:
        stamp = datetime.datetime.now().isoformat(timespec="seconds")
        for x in new:
            seen["seen"][_schedule_delay_key(x)] = stamp
        seen["updated_at"] = stamp
        _save_schedule_delay_seen(seen)
    else:
        say(f"schedule-delay: 新增 {len(new)} 项告警未成功发出，未标记已告，下一轮重试", quiet)


def check_sph_qr_old(quiet):
    """2026-12-18 CFO D-01⑤③：**07:00 出码窗无人出码 / QR 仍是前一晚旧码 → 报警**。"""
    import json as _j, subprocess as _sp
    now = datetime.datetime.now()
    if now.hour < 7:
        return
    qr = os.path.join(ROOT, "content", "sph-qr.png")
    if not os.path.exists(qr):
        return
    mtime = datetime.datetime.fromtimestamp(os.path.getmtime(qr))
    today700 = now.replace(hour=7, minute=0, second=0, microsecond=0)
    if mtime >= today700:
        say("sph-qr: 今日 07:00 后有新码", quiet)
        return
    # 只有 sph 仍失效时才报「出码窗未出新码」
    try:
        r = _sp.run([sys.executable, os.path.join(ROOT, "scripts", "preflight_sph.py")],
                    capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            say("sph-qr: QR 旧但登录 OK", quiet); return
    except Exception:
        pass
    # 2026-12-22 值班复盘：标题直接带动作；并标出看守是否在跑（23:49 那条夜间标题写成「07:00 出码窗」易误判）
    try:
        _wl = _sp.run(["pgrep", "-f", "sph_login_recover"], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        _wl = ""
    _w = "在跑" if _wl else "无（看守未起）"
    if now.hour < 10:
        _t = "07:00 出码窗未出新码（QR 仍是旧码）→ 需出码"
    else:
        _t = "sph 登录失效：QR 仍是旧码（无新码）→ 需出码"
    alert("sph-qr-old", _t,
          f"content/sph-qr.png mtime={mtime.strftime('%m-%d %H:%M')}（今日 07:00 前）且 preflight 失效；"
          f"看守={_w} → 请看守/人立刻出新码并飞书投鸣总（旧码已过期，扫了也不落）", quiet)


def check_sph_ttl(quiet):
    """2026-12-22 CFO 批：恢复后 22h TTL 提醒（sph 登录态 TTL≈24h）。"""
    import json as _j, subprocess as _sp, time as _t
    p = os.path.join(ROOT, "state", "sph-login-recovered.json")
    try:
        d = _j.load(open(p, encoding="utf-8"))
    except Exception:
        say("sph-ttl: 无恢复记录", quiet); return
    ts = float(d.get("ts") or 0)
    if not ts:
        return
    age = (_t.time() - ts) / 3600.0
    if age < 22 or age > 48:
        return
    ra = d.get("recovered_at") or ""
    if ra and d.get("reminded_for") == ra:
        say("sph-ttl: 本轮已提醒", quiet); return
    try:
        r = _sp.run([sys.executable, os.path.join(ROOT, "scripts", "preflight_sph.py")],
                    capture_output=True, text=True, timeout=120)
        if r.returncode == 0:
            alert("sph-ttl-22h", "sph 登录态 TTL≈24h：22h 提醒（约 2h 后到期）",
                  f"上次恢复 {ra}（{age:.1f}h 前）；请提前安排出新码/扫码（夜间掉线 FYI：看守自动出码需在看守运行时才有；"
                  f"已有 23:00/08:00/12:00/14:00/17:30/21:40 主动检）", quiet)
            d["reminded_for"] = ra
            try:
                _j.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False)
            except Exception:
                pass
        else:
            say("sph-ttl: 22h 但登录已失效（由登录失效告警接管）", quiet)
    except Exception as e:
        say("sph-ttl err " + str(e)[:80], quiet)


def check_schedules(quiet):
    p = os.path.expanduser("~/.dsh/storages/schedule.json")
    if not os.path.exists(p):
        say("schedule: 读不到", quiet); return
    raw = open(p, encoding="utf-8", errors="ignore").read()
    for key, pat in (("08:30", r"每日发布-08:30"), ("12:30", r"每日发布-12:30"), ("18:00", r"每日发布-18:00")):
        if not re.search(pat, raw):
            alert(f"schedule-{key}", f"{key} 发布任务不见了", "schedule.json 里找不到该任务，今天这档可能空发", quiet)
    say("schedule: 三档发布任务均在", quiet)

COMFY_STATE = os.path.join(STATE, "comfy-liveness.json")


def check_comfy(quiet):
    """ComfyUI 存活探测（D-20261214 20:19 CFO 批）：每 15 分钟 /queue；连续 2 次 000 → 飞书"""
    import json as _json
    import urllib.request as _u
    url = "http://192.168.178.104:8188/queue"
    ok = False
    try:
        with _u.urlopen(url, timeout=5) as r:
            ok = (r.status == 200)
    except Exception:
        ok = False
    st = {"fail": 0, "last": ""}
    try:
        st.update(_json.load(open(COMFY_STATE, encoding="utf-8")))
    except Exception:
        pass
    if ok:
        if st.get("fail"):
            say("comfy: 已恢复", quiet)
        st["fail"] = 0
    else:
        st["fail"] = int(st.get("fail") or 0) + 1
        say(f"comfy: /queue 不可达（第 {st['fail']} 次）", quiet)
        if st["fail"] >= 2:
            # 带一次 ping 结果（CFO 20:20：告警正文带主机+影响+处置+ping）
            _ping = "未测"
            try:
                _p = subprocess.run(["ping", "-c", "1", "-W", "1000", "192.168.178.104"],
                                    capture_output=True, text=True, timeout=10)
                _ping = "ping 通" if _p.returncode == 0 else "ping 不通"
            except Exception:
                pass
            alert("comfy-down", "【ComfyUI 不可达】8188 连续 2 次无响应", quiet,
                  "主机 192.168.178.104:8188；数字人/VoxCPM 依赖它。\n"
                  f"连通性：{_ping}（{'主机在线，是服务没起' if _ping == 'ping 通' else '主机不可达'}）\n"
                  "影响：新闻/长口播 数字人段无法渲染（tela 原生口播可兜底）。\n"
                  "处置：IT 重启 ComfyUI（无 ssh 权限者不得自试）。\n"
                  "注意：服务起来后先确认 /queue 返回 run/pend + 跑通一次小编码，再切回 VoxCPM。")
    st["last"] = now().isoformat(timespec="seconds")
    try:
        _json.dump(st, open(COMFY_STATE, "w", encoding="utf-8"), ensure_ascii=False)
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    try:
        retry_pending_alerts(a.quiet)
        check_gpu(a.quiet); check_gpu_window(a.quiet); check_queue(a.quiet); check_pool(a.quiet)
        check_login(a.quiet); check_publish_fail(a.quiet); check_publish_due(a.quiet); check_sph_skipped(a.quiet); check_schedule_delay(a.quiet); check_sph_qr_old(a.quiet); check_sph_ttl(a.quiet); check_send_fail(a.quiet); check_backlog_stock(a.quiet); check_machine(a.quiet); check_whisper_locked(a.quiet); check_schedules(a.quiet); check_comfy(a.quiet)
    except Exception as e:
        say(f"HEARTBEAT_ERR {str(e)[:160]}", a.quiet)
        return 3
    return 0

if __name__ == "__main__":
    sys.exit(main())
