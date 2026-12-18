#!/usr/bin/env python3
"""发飞书（经 dsh-im 投递接口）。假期期间鸣总只看飞书不看邮件。

用法：
  python3 scripts/notify_im.py --subject "标题" --body "正文"
  python3 scripts/notify_im.py --subject "x" --body-file /tmp/a.md
配置来源（按顺序）：state/im-channel.json → xhs-flow/config.json 的 notify.dsh_im

2026-12-18（飞书 404 误报修复，见 state/audit/2026-12-18-0924-feishu-404-postmortem.md）：
DSH web 重启后约 1 分钟内，dsh-im 的 /api/dsh-im/delivery/messages 路由/bot 尚未就绪，
立刻发送会拿到 HTTP 404/401/503（或连接被拒）。旧版只试一次 → alert.py 误报
「!! 飞书通道失效」。现在：
  - 若 DSH web 进程刚起（etime<300s，启动窗口），对可重试错误在 --wait 秒内重试；
  - 若 DSH 已运行很久（或不在运行），只做约 8s 的快速重试，避免拖慢真正的故障告警；
  - 例外（2026-12-18 10:19 事故，见 state/audit/2026-12-18-1038-feishu-503-bot-not-connected.md）：
    老进程遇到 `HTTP 503 bot-not-connected`（飞书长连接正在重连，Lark SDK 重连退避最长 ~30s）
    时，把重试上限延到 BOT_RECONNECT_RETRY_SEC（60s），避免 8s 内没连回来就误报「飞书通道失效」；
    其他 404/5xx 仍只做 8s 快速重试；
  - 全部目标都 sent:true 才算成功；任一目标失败即返回非 0（alert.py 会发兜底邮件）。
  - 2026-12-18 15:48（11:57 告警后续）：IM 的 3 个目标 = 1 飞书 + 2 邮箱；Gmail 日发送额度被
    告警风暴打满后，邮箱目标返回 HTTP 502 delivery-failed，但飞书目标已 `{"sent":true}`。
    旧版「全部目标成功才返回 0」把「飞书已送达」误报成「IM 失败/飞书通道失效」，还会让
    alert.py 撤销去重记录 → 下轮重复告警。
    新增 `--feishu-ok-suffices`（alert.py 使用）：只要有飞书目标且**所有飞书目标**都 sent:true，
    就按成功返回；邮箱等非飞书目标失败只打印 `IM_PARTIAL` 提示，不拖累告警判定。
    不带该开关时保持原语义：全部目标成功才返回 0。
  - 2026-12-18 13:05 事故（本会话，session-508ce723）：DSH 刚过启动窗口（age=112s）时，
    一个邮箱目标 `tgt_ddbd78837e1e50b2` 的 POST 被对端直接关连接
    （`Remote end closed connection without response`），飞书与另一邮箱已 sent:true。
    urllib 在 getresponse() 阶段抛的是 http.client 原始异常（RemoteDisconnected /
    ConnectionResetError，不是 URLError），旧版落进 `except Exception` → 误判「不可重试」，
    第 1 次失败就放弃 → alert.py 误发「!! 飞书通道失效」兜底邮件。
    现在把「对端未发响应即关连接 / 连接被重置」统一判为可重试（启动窗口 120s、老进程 8s 内重试）；
    超时(45s) 仍不重试，避免重复消息。
"""
import argparse, http.client, json, os, socket, subprocess, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL = os.path.join(ROOT, "state", "im-channel.json")
XHS = os.path.expanduser("~/Documents/deepseek-harness/default-workspace/xhs-flow/config.json")

RETRYABLE_HTTP = {401, 404, 408, 500, 502, 503, 504}
PERMANENT_CODES = {"bad-request", "invalid-target", "target-rejected", "target-conflict"}
STARTUP_WINDOW_SEC = 300   # DSH 进程在这个年龄内视为「启动窗口」
QUICK_RETRY_SEC = 8        # 非启动窗口时的快速重试上限
BOT_RECONNECT_RETRY_SEC = 60  # 飞书长连接重连窗口（bot-not-connected）在老进程上的重试上限


def load():
    for p in (LOCAL, XHS):
        if not os.path.exists(p): continue
        try: d = json.load(open(p, encoding="utf-8"))
        except Exception: continue
        im = (d.get("notify", {}) or {}).get("dsh_im", d) if p != LOCAL else d
        ep = (im.get("endpoint") or "").rstrip("/")
        ch = im.get("channels") or ([{"bot_id": im["bot_id"], "targets": im.get("targets", [])}] if im.get("bot_id") else [])
        pairs = [(c["bot_id"], t) for c in ch for t in (c.get("targets") or []) if c.get("bot_id") and t]
        if ep and pairs: return ep, pairs, p
    return None, [], None


def _etime_sec(s):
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


def dsh_age_sec():
    """DSH web 进程年龄（秒）；找不到返回 None。只看 ps，不依赖 DSH 自身。"""
    try:
        out = subprocess.run(["ps", "-Ao", "pid=,etime=,command="], capture_output=True,
                             text=True, timeout=5).stdout or ""
    except Exception:
        return None
    for line in out.splitlines():
        if "dsh --profile web" in line and "/usr/local/bin/dsh" in line and "grep" not in line:
            p = line.split(None, 2)
            try:
                return _etime_sec(p[1])
            except Exception:
                continue
    return None


def _post(ep, bot, target, text):
    """单次投递。返回 (sent, detail, retryable)。"""
    payload = {"botId": bot, "targetId": target, "text": text, "format": "markdown"}
    req = urllib.request.Request(ep + "/api/dsh-im/delivery/messages",
                                 data=json.dumps(payload, ensure_ascii=False).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = r.read().decode() or "{}"
        try:
            j = json.loads(raw)
        except Exception:
            j = {"raw": raw[:120]}
        if j.get("sent") is True:
            return True, '{"sent": true}', False
        return False, json.dumps(j, ensure_ascii=False)[:160], True
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode()[:200]
        except Exception:
            body = ""
        code = None
        try:
            code = (json.loads(body).get("error") or {}).get("code")
        except Exception:
            pass
        detail = f"HTTP {e.code}" + (f" {code}" if code else "") + (f" {body[:80]}" if body and not code else "")
        retryable = e.code in RETRYABLE_HTTP and code not in PERMANENT_CODES
        return False, detail[:160], retryable
    except urllib.error.URLError as e:
        reason = getattr(e, "reason", e)
        retryable = not isinstance(reason, (socket.timeout, TimeoutError))
        return False, f"连接失败: {str(reason)[:100]}", retryable
    except (http.client.RemoteDisconnected, http.client.BadStatusLine,
            ConnectionResetError, ConnectionAbortedError, BrokenPipeError) as e:
        # 2026-12-18 13:05：对端在发状态码前关连接。urllib 不把它包成 URLError（getresponse()
        # 直接抛 http.client 原始异常），旧版落进 except Exception → 误判不可重试；按可重试处理。
        return False, f"连接中断: {str(e)[:100]}", True
    except (socket.timeout, TimeoutError):
        # 请求可能已送达，不重试，避免重复消息
        return False, "超时(45s)", False
    except Exception as e:
        return False, str(e)[:120], False


def _kind(bot):
    """目标所属通道类型：飞书 bot_* / 邮箱 email_* / 其他。"""
    if str(bot).startswith("bot_"):
        return "feishu"
    if str(bot).startswith("email_"):
        return "email"
    return "other"


def send(subject, body, wait=120.0, interval=3.0, verbose=True, feishu_ok_suffices=False):
    ep, pairs, src = load()
    if not ep:
        print("NO_IM_CONFIG 找不到 dsh-im 配置"); return False
    text = f"**【{subject}】**\n\n{body}"
    age = dsh_age_sec()
    warm = age is not None and age < STARTUP_WINDOW_SEC
    now = time.time()
    deadline = now + max(0.0, wait) if warm else now + QUICK_RETRY_SEC
    if verbose:
        print(f"IM 投递 {len(pairs)} 个目标；DSH age={('%.0fs' % age) if age is not None else '无进程'}"
              f"，{'启动窗口内重试上限 %.0fs' % wait if warm else '快速重试上限 %ss' % QUICK_RETRY_SEC}"
              f"；bot-not-connected 可延至 {BOT_RECONNECT_RETRY_SEC:.0f}s")
    done = {}
    pending = list(pairs)
    attempt = 0
    reconnect_extended = False
    while pending:
        attempt += 1
        still = []
        for bot, t in pending:
            sent, detail, retryable = _post(ep, bot, t, text)
            if sent:
                done[(bot, t)] = True
                if verbose: print(f"IM {t}: {detail}")
                continue
            if verbose:
                print(f"IM {t} 第{attempt}次失败: {detail}" + ("（可重试）" if retryable else ""))
            # 飞书长连接重连窗口：老进程原来 8s 就放弃，会把「重连中」误报成「飞书通道失效」。
            # 命中 bot-not-connected 时把总截止时间延到 now + BOT_RECONNECT_RETRY_SEC（只延一次）。
            if (retryable and not warm and not reconnect_extended
                    and "bot-not-connected" in detail):
                new_deadline = time.time() + BOT_RECONNECT_RETRY_SEC
                if new_deadline > deadline:
                    deadline = new_deadline
                    reconnect_extended = True
                    if verbose:
                        print(f"IM {t} 命中飞书长连接重连窗口，重试上限延至 {BOT_RECONNECT_RETRY_SEC:.0f}s")
            if retryable and time.time() < deadline:
                still.append((bot, t))
            else:
                done[(bot, t)] = False
        pending = still
        if not pending:
            break
        left = deadline - time.time()
        if left <= 0.2:
            break
        time.sleep(min(interval, left))
    for bot, t in pending:
        done[(bot, t)] = False
    failed_pairs = [(bot, t) for bot, t in pairs if not done.get((bot, t))]
    if not failed_pairs:
        return True
    # 2026-12-18 15:48 事故：Gmail 日限额耗尽后，dsh-im 的 2 个邮箱目标（bot_id 以 email_ 开头）
    # 全部 HTTP 502，只有飞书目标 sent:true；旧逻辑把「3 目标任一失败」判成 IM_FAIL，导致
    # dsh_watch 每次告警都记 IM=fail、alert.py 误以为飞书挂了。
    # `--feishu-ok-suffices`：所有飞书目标都 sent:true 时按成功返回；其余失败目标打印 IM_PARTIAL。
    feishu_pairs = [(b, t) for b, t in pairs if _kind(b) == "feishu"]
    if feishu_ok_suffices and feishu_pairs and all(done.get((b, t)) for b, t in feishu_pairs):
        print(f"IM_PARTIAL 飞书目标已送达 {len(feishu_pairs)}/{len(feishu_pairs)}；"
              f"失败 {len(failed_pairs)}/{len(pairs)}: {', '.join(t for _, t in failed_pairs)}")
        return True
    print(f"IM_FAIL 失败目标 {len(failed_pairs)}/{len(pairs)}: {', '.join(t for _, t in failed_pairs)}")
    return False


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--subject", required=True)
    ap.add_argument("--body"); ap.add_argument("--body-file")
    ap.add_argument("--wait", type=float, default=120.0,
                    help="DSH 启动窗口内可重试错误的重试上限（秒，默认 120）")
    ap.add_argument("--interval", type=float, default=3.0, help="重试间隔（秒，默认 3）")
    ap.add_argument("--feishu-ok-suffices", action="store_true",
                    help="所有飞书目标送达即算成功（邮箱等次目标失败只提示 IM_PARTIAL）")
    a = ap.parse_args()
    body = a.body or (open(a.body_file, encoding="utf-8").read() if a.body_file else "")
    sys.exit(0 if send(a.subject, body, wait=a.wait, interval=a.interval,
                       feishu_ok_suffices=a.feishu_ok_suffices) else 1)
