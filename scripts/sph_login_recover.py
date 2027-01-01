#!/usr/bin/env python3
"""视频号扫码登录：自愈看守 + 18:00 批补发（2026-12-13 事故后固化）。

背景（2026-12-13 16:40 起 2 小时故障）：
  - 视频号网页会话到期后必须手机扫码；二维码只在登录页打开时有效，页面一关扫了也不落 cookie。
  - ego 清扫（每 2 小时 :15）会在没有发布进程时把所有 space 关掉 → 登录页被杀，扫码窗口作废。
  - 每封「登录失效」告警会拉起新会话，多会话同时重取二维码 → 互相把对方的码作废（17:27–18:12 至少 6 次）。
  本脚本 = 唯一看守：保持登录页打开、页面被清掉就自己重开、一登录就补发缺的视频号，不再靠人盯。

用法：
  python3 scripts/sph_login_recover.py                 # 后台看守（默认到次日 09:00）
  python3 scripts/sph_login_recover.py --snap          # 现截当前活动码到 content/sph-qr.png（不重载页面，不废码）
  python3 scripts/sph_login_recover.py --snap --deliver # 再复制一份到 ~/.dsh/im/，供 dsh_im_return_file 投递
  python3 scripts/sph_login_recover.py --deadline 2026-12-13T22:00
  python3 scripts/sph_login_recover.py --publish-only  # 已确认登录时，只做一次补发

输出：state/sph-login-recover.log；退出码 0=已恢复并补发完成/无需补发，3=到点仍未扫码，1=异常
"""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJ, "scripts"))
SAW_SCAN = False   # 2026-12-25：只有「页面跳离登录页→preflight OK」才算真扫码；看守起时已登录(LOGIN_OK)不重置 TTL
PY = sys.executable
SPACE = "sph-login-qr"
LOG = os.path.join(PROJ, "state", "sph-login-recover.log")
OUT_PNG = os.path.join(PROJ, "content", "sph-qr.png")
IM_DIR = os.path.expanduser("~/.dsh/im")
PI = "http://192.168.178.132:8080"
POLL = 20            # 每 20s 看一次登录页有没有跳走
PREFLIGHT_EVERY = 180  # 每 3 分钟用接口复核一次（页面没跳走但已登录的情况）
AUTO_STATE = os.path.join(PROJ, "state", "sph-login-autosend.json")
RECOVERED_STATE = os.path.join(PROJ, "state", "sph-login-recovered.json")
AUTO_INTERVAL = 600    # 2026-12-22 CFO 批：看守自动出码节流 10–15min（默认 10min）


def log(msg):
    line = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S") + " " + msg
    print(line, flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ---------- ego 操作 ----------

def _ego(js, timeout=120):
    r = subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=timeout)
    return (r.stdout or "") + (r.stderr or "")


URL_JS = '''(async () => {
  const list = await listTaskSpaces();
  const arr = Array.isArray(list) ? list : (list?.spaces ?? []);
  const s = arr.find(x => x.name === "%s");
  if (!s) { console.log("NOSPACE"); return; }
  const t = await taskSpace(s.id ?? s.taskId);
  const ps = await t.pages();
  console.log("URL:" + (ps[0] ? await ps[0].url() : ""));
})().catch(e => console.log("EGO_ERR:" + String(e).slice(0, 160)));
'''


def page_url():
    out = _ego(URL_JS % SPACE, timeout=90)
    if "NOSPACE" in out:
        return None, "NOSPACE"
    line = next((l[4:] for l in out.splitlines() if l.startswith("URL:")), None)
    if line is None:
        return None, "EGO_ERR " + out.strip().splitlines()[-1][:120] if out.strip() else "EGO_ERR 空输出"
    return line, ""


def reopen_login():
    """重开登录页并出码；页面保持打开（扫码后要它在线才能落 cookie）。

    2026-12-17：登录页 Page.captureScreenshot 反复报 PageUnresponsiveError（截不到图），
    截图路线会让看守直接退出（10:37 重开时即因此挂掉）。改为：确保 sph-login-qr(Profile 2)
    打开登录页 → 用 sph_qr_extract.py 直取 iframe 二维码（不依赖截图，也不调 relogin_sph.shot）。
    """
    open_js = '''(async () => {
      let task = null;
      try {
        const list = await listTaskSpaces();
        const arr = Array.isArray(list) ? list : (list?.spaces ?? []);
        const s = arr.find(x => x.name === "sph-login-qr");
        if (s) task = await taskSpace(s.id ?? s.taskId);
      } catch (e) {}
      if (!task) task = await taskSpace("sph-login-qr", { profileId: "Profile 2" });
      const p = (await task.pages())[0] ?? (await task.newPage());
      await p.goto("https://channels.weixin.qq.com/login.html?t=" + Date.now(), { waitUntil: "load", timeout: 60000 }).catch(() => {});
      console.log("URL:" + (await p.url()));
    })().catch(e => console.log("OPEN_ERR:" + String(e).slice(0, 160)));
    '''
    out = _ego(open_js, timeout=120)
    url = next((l[4:] for l in out.splitlines() if l.startswith("URL:")), "")
    if "login" in url:
        r = subprocess.run([PY, os.path.join(PROJ, "scripts", "sph_qr_extract.py")],
                           capture_output=True, text=True, timeout=300, cwd=PROJ)
        tail = ((r.stdout or "") + (r.stderr or "")).strip().splitlines()
        log("REOPEN 登录页已重开；iframe 直取出码 rc=%s %s" % (r.returncode, (tail[-1] if tail else "")[:120]))
    else:
        why = (url or (out.strip().splitlines()[-1] if out.strip() else "空输出"))[:100]
        log("REOPEN 未确认登录页：" + why)
    # D-20261214-43：页面重开 = 可以扫码了 → 结束「计划内登录失效窗口」静默，告警恢复正常
    try:
        exp = os.path.join(PROJ, "state", "login-expected-down.yaml")
        if os.path.exists(exp):
            os.remove(exp)
            log("EXPECTED_DOWN cleared（登录页已重开 → 恢复登录失效告警）")
    except Exception as e:
        log("EXPECTED_DOWN clear fail " + str(e)[:80])
    return url


def snap(fresh=False):
    """现截当前页面的活动码（默认不重载，避免把正在被扫的码作废）。"""
    import relogin_sph
    if fresh:
        return OUT_PNG, reopen_login()
    raw = os.path.join("/tmp", "sph-qr-snap.png")
    js = '''(async () => {
      const list = await listTaskSpaces();
      const arr = Array.isArray(list) ? list : (list?.spaces ?? []);
      const s = arr.find(x => x.name === "%s");
      if (!s) { console.log("NOSPACE"); return; }
      const t = await taskSpace(s.id ?? s.taskId);
      const ps = await t.pages();
      if (!ps[0]) { console.log("NOPAGE"); return; }
      await ps[0].screenshot({ path: "%s" });
      console.log("URL:" + await ps[0].url());
    })().catch(e => console.log("EGO_ERR:" + String(e).slice(0, 160)));
    ''' % (SPACE, raw)
    out = _ego(js, timeout=120)
    if "NOSPACE" in out or "NOPAGE" in out:
        return None, "NOSPACE"
    if "EGO_ERR" in out:
        return None, out.strip().splitlines()[-1][:160]
    relogin_sph.RAW_PNG = raw
    try:
        relogin_sph.crop_qr()
    except SystemExit:
        return None, "没裁到二维码（可能仍「加载失败」或已登录）"
    url = next((l[4:] for l in out.splitlines() if l.startswith("URL:")), "")
    return OUT_PNG, url


def deliver(path):
    os.makedirs(IM_DIR, exist_ok=True)
    dst = os.path.join(IM_DIR, "sph-qr-" + datetime.datetime.now().strftime("%H%M%S") + ".png")
    shutil.copyfile(path, dst)
    return dst


def qr_expired(path):
    """判断裁出的码是不是「已过期」那张。

    微信把过期码糊化并在中心盖刷新图标：纯黑像素几乎消失。实测有效码
    纯黑(<20)占比 0.22–0.23，过期糊化码 ≈0，取阈值 0.05。
    （2026-12-13 19:53 现截投给鸣总的就是一张过期码，白等一轮，故加此自检。）
    """
    try:
        from PIL import Image
        im = Image.open(path).convert("L")
        n = float(im.width * im.height)
        black = sum(1 for v in im.getdata() if v < 20)
        return black / n < 0.05
    except Exception:
        return False


def _load_json(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return {}


def _save_json(p, obj):
    try:
        json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass


def auto_send_code(interval=AUTO_INTERVAL, reason="watch"):
    """2026-12-22 CFO 批：看守检测失效 → 自动出新码 + 飞书投鸣总（节流 10–15min）。
    只在登录失效时调用；新码有效约 2 分钟；不自动扫码/不点确认。"""
    st = _load_json(AUTO_STATE)
    now = time.time()
    if now - float(st.get("last_send") or 0) < interval:
        return False
    try:
        if (not os.path.exists(OUT_PNG)) or now - os.path.getmtime(OUT_PNG) > 120:
            reopen_login()  # 重开登录页 → iframe 直取新码（旧码作废）
        if not os.path.exists(OUT_PNG):
            log("AUTO_SEND skip: 无 QR 文件"); return False
        if qr_expired(OUT_PNG):
            log("AUTO_SEND skip: 码已糊化（过期）"); return False
        sha = hashlib.sha256(open(OUT_PNG, "rb").read()).hexdigest()[:16]
        txt = (f"视频号登录失效·新码（{datetime.datetime.now():%H:%M:%S}，{os.path.getsize(OUT_PNG)}B sha {sha[:8]}）——"
               f"请鸣总扫码，扫后点『确认登录』；未恢复则发布按降级链 dy+xhs+partial+报备")
        r = subprocess.run([PY, os.path.join(PROJ, "scripts", "feishu_qr_send.py"), OUT_PNG, txt],
                           capture_output=True, text=True, timeout=120)
        out = ((r.stdout or "") + (r.stderr or "")).replace("\n", " ")[:200]
        ok = (r.returncode == 0 and "image_key" in (r.stdout or "") and "upload: 0" in (r.stdout or ""))
        log(f"AUTO_SEND rc={r.returncode} ok={ok} {out}")
        st.update({"last_send": now, "last_sha": sha, "last_ts": datetime.datetime.now().isoformat(timespec="seconds"),
                   "reason": reason, "ok": ok})
        _save_json(AUTO_STATE, st)
        return ok
    except Exception as e:
        log(f"AUTO_SEND ERR {str(e)[:160]}")
        return False


# ---------- 登录态 / 补发 ----------

def preflight():
    try:
        r = subprocess.run([PY, os.path.join(PROJ, "scripts", "preflight_sph.py")],
                           capture_output=True, text=True, timeout=180)
        out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip().splitlines()
        return r.returncode, (out[-1] if out else "")
    except Exception as e:
        return 1, "EXC " + str(e)[:80]


KEEPALIVE_LOG = os.path.join(PROJ, "state", "platform-keepalive.log")


def _clear_login_dedup():
    """登录已确认 OK → 清掉 heartbeat 的 login-fail dedup（误报留下的 60min TTL 会吞掉之后真失效）。"""
    try:
        p = os.path.join(PROJ, "state", "heartbeat-dedup.json")
        if not os.path.exists(p):
            return
        d = json.load(open(p, encoding="utf-8"))
        if "login-fail" in d:
            d.pop("login-fail", None)
            json.dump(d, open(p, "w", encoding="utf-8"))
            log("DEDUP_CLEARED login-fail（登录已确认 OK）")
    except Exception as e:
        log("DEDUP_CLEAR_FAIL " + str(e)[:80])


def mark_keepalive_ok():
    """登录态已确认 OK 时，立刻把 sph OK 写进保活日志并清 login-fail dedup（D-20261215-14）。

    2026-12-15 19:00 扫码恢复后 platform-keepalive.log 最后一条 sph 仍是 18:40 的
    AUTH_FAIL（:40 保活才刷新）→ 19:32 心跳读旧记录误报「平台登录失效：sph 需扫码」。
    格式与 platform_keepalive.py 一致（`<UTC ISO> sph OK finder=True`）；
    只在最后一条 sph 记录不是 OK 时追加（下一轮 :40 保活仍会写一条 OK，无害）。
    """
    try:
        _clear_login_dedup()
        last = ""
        if os.path.exists(KEEPALIVE_LOG):
            for line in open(KEEPALIVE_LOG, encoding="utf-8", errors="ignore").read().splitlines()[-80:]:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "sph":
                    last = parts[2] if len(parts) >= 3 else ""
        if last == "OK":
            return False
        now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        with open(KEEPALIVE_LOG, "a", encoding="utf-8") as f:
            f.write(f"{now} sph OK finder=True (login-recovered)\n")
        log(f"KEEPALIVE_OK {now} sph（恢复后刷新保活日志，防心跳读旧 AUTH_FAIL 误报）")
        return True
    except Exception as e:
        log("KEEPALIVE_OK_FAIL " + str(e)[:80])
        return False


def load_day():
    """优先看守的补发日：环境变量 > 最近一个 published_partial 的日子。"""
    env = os.environ.get("SPH_RECOVER_DAY")
    if env:
        return env
    best = None
    qdir = os.path.join(PROJ, "content", "queue")
    for fn in sorted(os.listdir(qdir), reverse=True):
        if not fn.endswith(".json"):
            continue
        try:
            q = json.load(open(os.path.join(qdir, fn), encoding="utf-8"))
        except Exception:
            continue
        part = [it for it in q.get("items", []) if it.get("status") == "published_partial"]
        if part:
            return fn[:-5]
    return best or datetime.date.today().isoformat()


def pending_slots(day):
    q = json.load(open(os.path.join(PROJ, "content", "queue", f"{day}.json"), encoding="utf-8"))
    return [(int(it.get("slot")), it.get("slug")) for it in q.get("items", [])
            if it.get("status") == "published_partial" and it.get("slug")]


def sph_already(slug, day):
    try:
        data = json.load(urllib.request.urlopen(f"{PI}/api/company", timeout=15))
        for r in data.get("items", []):
            if r.get("day") == day and r.get("slug") == slug:
                plats = r.get("platforms") or []
                if isinstance(plats, str):
                    try:
                        plats = json.loads(plats)
                    except Exception:
                        plats = []
                if "sph" in plats:
                    return "PI"
    except Exception as e:
        log(f"PI_CHECK_FAIL {e}")
    for lp in ("state/publish-ledger.json",):
        try:
            d = json.load(open(os.path.join(PROJ, lp), encoding="utf-8"))
            if f"{slug}|{day}|sph" in d:
                return "LEDGER"
        except Exception:
            pass
    return ""


def alert(level, title, body):
    try:
        subprocess.run([PY, os.path.join(PROJ, "scripts", "alert.py"),
                        "--level", level, "--title", title, "--body", body],
                       capture_output=True, text=True, timeout=120)
    except Exception as e:
        log("ALERT_FAIL " + str(e)[:80])


def finalize_pi(slug, day):
    base = f"{PI}/api/company"
    try:
        data = json.load(urllib.request.urlopen(base, timeout=15))
    except Exception as e:
        log(f"FINALIZE_GET_FAIL {slug} {e}")
        return False
    row = next((i for i in data.get("items", []) if i.get("slug") == slug and i.get("day") == day), None)
    if not row:
        log(f"FINALIZE_NO_ROW {slug}")
        return False
    plats = row.get("platforms") or []
    if isinstance(plats, str):
        try:
            plats = json.loads(plats)
        except Exception:
            plats = []
    for p in ("sph", "douyin", "xhs"):
        if p not in plats:
            plats.append(p)
    body = json.dumps({"platforms": plats, "status": "published"}, ensure_ascii=False).encode()
    req = urllib.request.Request(f"{base}/{slug}", data=body,
                                 headers={"Content-Type": "application/json"}, method="PATCH")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            ok = resp.status in (200, 204)
        log(f"FINALIZE {slug} platforms={plats} status=published ok={ok}")
        return ok
    except Exception as e:
        log(f"FINALIZE_PATCH_FAIL {slug} {e}")
        return False


def publish_sph(slot, slug, day):
    lockpath = os.path.join(PROJ, "state", "locks", f"publish-{day}-slot{slot}.lock")
    os.makedirs(os.path.dirname(lockpath), exist_ok=True)
    lf = open(lockpath, "a+")
    try:
        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        log(f"SLOT{slot} LOCKED 另一发布进程占锁，放弃（不重复发布）")
        lf.close()
        return False
    try:
        r = subprocess.run([PY, os.path.join(PROJ, "scripts", "publish_all.py"),
                            "--slot", str(slot), "--platforms", "sph", "--day", day],
                           capture_output=True, text=True, timeout=1800, cwd=PROJ)
        tail = "\n".join(((r.stdout or "") + (r.stderr or "")).strip().splitlines()[-4:])
        log(f"SLOT{slot} PUBLISH rc={r.returncode} :: {tail[:400]}")
        alert("normal" if r.returncode == 0 else "urgent",
              f"视频号补发 slot={slot} {slug} " + ("成功" if r.returncode == 0 else "失败"), tail)
        return r.returncode == 0
    finally:
        try:
            fcntl.flock(lf, fcntl.LOCK_UN)
        finally:
            lf.close()


def expire_lock():
    """看守结束（已恢复或到点）→ 立刻让 lock 过期，清扫任务就能照常回收 space。"""
    try:
        now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        with open(os.path.join(PROJ, "state", "locks", "sph-login-owner.lock"), "a", encoding="utf-8") as f:
            f.write(f"\nclosed_at={now}\nexpires={now}\n")
        log("LOCK expired（看守结束）")
    except Exception as e:
        log("LOCK_EXPIRE_FAIL " + str(e)[:80])


def republish(start=None):
    day = load_day()
    log(f"REPUBLISH 检查 {day} 的 published_partial 条目")
    done = []
    for slot, slug in pending_slots(day):
        why = sph_already(slug, day)
        if why:
            log(f"SLOT{slot} {slug} sph 已在册（{why}），跳过")
            done.append((slot, "skip"))
            continue
        if start and time.time() < start:
            log(f"SLOT{slot} 未到最早补发时间，暂缓")
            continue
        ok = publish_sph(slot, slug, day)
        if ok:
            finalize_pi(slug, day)
            done.append((slot, "ok"))
        else:
            done.append((slot, "fail"))
    summary = ",".join(f"slot{s}={r}" for s, r in done) or "无待补发条目"
    log("REPUBLISH_RESULT " + summary)
    return summary, done


# ---------- 主流程 ----------

def check_loop(deadline, publish_start=None, auto_send=True, auto_interval=AUTO_INTERVAL):
    global SAW_SCAN
    if page_url()[0] is None:
        reopen_login()
    n = 0
    last_pf = 0.0
    last_rc = None
    last_auto = 0.0
    saw_invalid = False   # 2027-01-01 修（假恢复）：本轮是否见过 preflight 失效；只有「见过失效后转 OK」或「页面跳离」才算真恢复
    while time.time() < deadline:
        n += 1
        url, err = page_url()
        if err == "NOSPACE":
            log(f"#{n} 登录页不见了（可能被清扫关掉）→ 重开")
            reopen_login()
            time.sleep(5)
            continue
        if err:
            log(f"#{n} 查页面失败：{err}")
        if url and "login" not in url:
            log(f"#{n} 页面已跳离登录页（疑似扫码完成）：{url[:90]}")
            rc, out = preflight()
            log(f"#{n} preflight rc={rc} {out[:80]}")
            if rc == 0:
                SAW_SCAN = True
                return True
        if time.time() - last_pf >= PREFLIGHT_EVERY:
            last_pf = time.time()
            rc, out = preflight()
            last_rc = rc
            if rc == 0:
                if SAW_SCAN or saw_invalid:
                    log(f"#{n} preflight LOGIN_OK（本轮已见失效/跳离 → 判真恢复）{out[:60]}")
                    return True
                # 2027-01-01 修（假恢复，10:57:51/23:00:44 两次）：看守起时旧登录仍有效（preflight LOGIN_OK）但没扫码
                # → 之前误判 LOGIN_RECOVERED（假 alert + 看守退 + main 写 recovered_at 条件已拦但 alert 已发）。
                # 现在：未见失效/跳离 → 不判恢复、不出 alert、不退看守；继续待扫（TTL 前后再判）。
                log(f"#{n} WATCH 待扫：preflight LOGIN_OK，但本轮未见失效/页面跳离（旧登录仍在 TTL 内）→ 不判恢复/不退 {out[:60]}")
            else:
                saw_invalid = True
                log(f"#{n} preflight rc={rc} {out[:70]} url={'login' if (url and 'login' in url) else (url or '')[:60]}")
        elif n % 6 == 0:
            log(f"#{n} 看守中 url={'login' if (url and 'login' in url) else (url or '')[:60]}")
        # 2026-12-22 CFO 批：失效期间自动出新码+飞书投鸣总（每 10–15min 节流；不自动扫码）
        if auto_send:
            # 2027-01-01：以 preflight 为准失效（旧的套用 url=login 会在旧登录仍有效时也自动出码）
            invalid = (last_rc is not None and last_rc != 0)
            if invalid and time.time() - last_auto >= auto_interval:
                last_auto = time.time()
                auto_send_code(interval=auto_interval, reason="watch")
        time.sleep(POLL)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--snap", action="store_true", help="现截当前活动码（不重载）")
    ap.add_argument("--fresh", action="store_true", help="配合 --snap：重开登录页再截")
    ap.add_argument("--deliver", action="store_true", help="把码复制到 ~/.dsh/im/")
    ap.add_argument("--publish-only", action="store_true", help="只做一次补发")
    ap.add_argument("--deadline", default="", help="看守截止时间，如 2026-12-13T22:00；默认次日 09:00")
    ap.add_argument("--publish-start", default="", help="早于该时间不补发（避免深夜误发），如 2026-12-14T08:30")
    ap.add_argument("--no-auto-send", action="store_true", help="关闭自动出码（默认开：失效时每 10–15min 出新码+飞书投鸣总）")
    ap.add_argument("--auto-interval", type=int, default=AUTO_INTERVAL, help="自动出码节流秒，默认 600")
    a = ap.parse_args()

    if a.snap:
        p, url = snap(fresh=a.fresh)
        if not p:
            print("SNAP_FAIL " + str(url))
            return 1
        expired = qr_expired(p)
        if expired and not a.fresh:
            log("SNAP 当前码已过期（糊化+刷新图标）→ 重载登录页重取，不投过期码")
            print("SNAP_EXPIRED 当前码已过期 → 重载重取")
            p, url = snap(fresh=True)
            if not p:
                print("SNAP_FAIL " + str(url))
                return 1
            expired = qr_expired(p)
        if expired:
            print("SNAP_STALE 重载后码仍糊化（iframe 可能加载失败），不投递 " + str(url)[:80])
            return 2
        print("SNAP_OK " + p + " " + str(url)[:90])
        if a.deliver:
            print("DELIVER " + deliver(p))
        return 0

    if a.publish_only:
        rc, out = preflight()
        log(f"publish-only preflight rc={rc} {out[:80]}")
        if rc != 0:
            print("NOT_LOGGED_IN " + out[:120])
            return 2
        mark_keepalive_ok()  # 已确认登录 → 立刻刷新保活日志，不等 :40
        print("REPUBLISH " + republish()[0])
        return 0

    if a.deadline:
        deadline = datetime.datetime.fromisoformat(a.deadline).timestamp()
    else:
        tomorrow = (datetime.datetime.now() + datetime.timedelta(days=1)).date()
        deadline = datetime.datetime.combine(tomorrow, datetime.time(9, 0)).timestamp()
    publish_start = datetime.datetime.fromisoformat(a.publish_start).timestamp() if a.publish_start else None

    log(f"===== recover watch start deadline={datetime.datetime.fromtimestamp(deadline)} =====")
    while True:
        if not check_loop(deadline, publish_start, auto_send=not a.no_auto_send, auto_interval=a.auto_interval):
            break
        log("LOGIN_RECOVERED 进入补发")
        # 2027-01-01（假恢复，3 次：12-25 23:01 / 12-31 23:00 / 01-01 10:57）：
        # 恢复判据 = 「本轮见失效/页面跳离」+「新 preflight 实测 OK」+「recovered_at 变化」；未确认不退看守、不写、不 alert。
        rc_c, out_c = preflight()
        if rc_c != 0:
            log(f"RECOVER_NOT_CONFIRMED rc={rc_c} {out_c[:80]} → 不写 recovered_at / 不报 / 不退，继续看守")
            continue
        try:
            prev = _load_json(RECOVERED_STATE).get("recovered_at")
            now_iso = datetime.datetime.now().isoformat(timespec="seconds")
            _save_json(RECOVERED_STATE, {"recovered_at": now_iso, "ts": time.time()})
            cur = _load_json(RECOVERED_STATE).get("recovered_at")
            if cur and cur != prev:
                log(f"RECOVER_CONFIRMED recovered_at {prev} → {cur}（+ preflight 实测 OK）")
            else:
                log(f"RECOVER_WARN recovered_at 未变化（{cur}）")
        except Exception:
            pass
        mark_keepalive_ok()  # 抢在下一轮 :40 保活前写回 OK，防心跳读旧 AUTH_FAIL 误报
        time.sleep(3)
        summary, done = republish(start=publish_start)
        expire_lock()
        alert("normal", "视频号登录已恢复", "扫码成功，补发结果：" + summary)
        return 0
    log("WATCH_RESULT=still_auth_fail（到点仍未扫码，未补发；登录页保持打开）")
    expire_lock()
    # 2026-12-17 修文案：旧文案硬编码「08:30/05:00 会失败」与事实不符（08:30 已降级发 dy+xhs，
    # 05:00 已失败）。改为按当前未补条目与下一批发布动态说明，避免告警误导。
    _pend = []
    try:
        _day = load_day()
        _pend = pending_slots(_day)
        _ptxt = "、".join(f"slot{s} {slug}" for s, slug in _pend) or "无 published_partial 待补"
        _dlt = datetime.datetime.fromtimestamp(deadline).strftime("%H:%M")
    except Exception:
        _ptxt, _dlt = "待补清单读取失败", "?"
    alert("urgent", "视频号仍未扫码登录",
          f"看守到点（{_dlt}）仍未恢复（300342）；待补 {len(_pend)} 条：{_ptxt}。"
          "后续发布（12:30/18:00）与当日视频号采集会受影响，需人工扫码：\n"
          "过期二维码不可用，回「重发」出新码；扫完回一句「已扫」。")
    return 3


if __name__ == "__main__":
    sys.exit(main())
