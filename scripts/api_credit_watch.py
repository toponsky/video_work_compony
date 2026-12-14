#!/usr/bin/env python3
"""API 余额看门狗：rnote / tikhub / DeepSeek / 火山方舟 / RunningHub CN 没钱了发邮件。

为什么这么写（三次踩坑换来的）：
  - **一律走 curl，不用 urllib**。这台机器上 Python 的 TLS 指纹会被 Cloudflare 拦成
    403 / 1010（11-30 那次 rnote、tikhub 同时「失效」就是误报），同一把 key 换 curl 就 200。
  - rnote 有正经余额接口 `/api/v1/account/balance`，直接读，设阈值。
  - DeepSeek 有 `/user/balance`（返回 USD/CNY 两笔，取 CNY）。
  - RunningHub 有 `/uc/openapi/accountStatus`，只有 `remainPoint`（点数）才是真产能；
    `remainMoney` / `remainCoins` 有数字也花不出去。
  - **`.ai` 个人号已停止监控（2026-12-04 Owner 决定）**：它 remainPoint 常年 0，
    而 `defaultAccount=cn`、skill 脚本默认打 `.cn`，`.ai` 没有任何调用方，
    每天报「点数 0」只会让人对告警免疫。需要时用 `--with-ai` 手动查一次。
  - 火山方舟**没有推理 key 可读的余额接口**（要 AK/SK 走签名 OpenAPI），只能探针：
    发一个缺 `model` 的请求 → 400 = 账号正常（欠费时会先被 403 AccountOverdueError 拦）。
    这个探针不建任务、不计费。
  - tikhub 的 user_info 对这把 key 是 403，同样用探针：200/400 正常、402 没钱、401/403 key 失效。

用法：
  python3 scripts/api_credit_watch.py            # 检查 + 发邮件（真的会发）
  python3 scripts/api_credit_watch.py --dry      # 只打印，不发邮件
  python3 scripts/api_credit_watch.py --with-ai  # 额外查一次 .ai 个人号（默认不查、不告警）
  python3 scripts/api_credit_watch.py --rnote-min 1.0 --deepseek-min 10 --runninghub-min 50

凭据（只读，不打印、不落盘）：
  rnote       ~/.agents/skills/rnote-api/.env            RN_KEY
  DeepSeek    ~/.agents/skills/deepseek-pro/.env         DS_PRO_KEY
  火山         ~/.agents/skills/volc-seedance/.env       ARK_API_KEY
  RunningHub  ~/.openclaw/openclaw.json → skills.entries.runninghub.accounts.cn.apiKey（企业级，
              也是顶层 apiKey；出片默认走这家）；.ai 那把在 accounts.ai.apiKey，仅 --with-ai 用
  tikhub      Pi 上 /home/pi5/.config/tikhub.env（ssh 读，本机不落盘）
"""
import argparse, os, json, os, subprocess, sys, time, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TZ = ZoneInfo("Europe/Dublin")
PI = "pi5@192.168.178.132"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"

API = os.environ.get("VSI_API", "http://192.168.178.132:8080")
USD_CNY = float(os.environ.get("RNOTE_USD_CNY", "7.2"))
ARK_URL = "https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks"
RNOTE_HOST = os.environ.get("RNOTE_HOST", "https://rnote.dev")
DEEPSEEK_HOST = "https://api.deepseek.com"
RUNNINGHUB_HOST = os.environ.get("RUNNINGHUB_HOST", "https://www.runninghub.ai")
RUNNINGHUB_CN_HOST = os.environ.get("RUNNINGHUB_CN_HOST", "https://www.runninghub.cn")  # 下面按 openclaw 的 accounts.cn.baseUrl 覆盖


def log(msg):
    line = f"{datetime.now(TZ).isoformat()} credit-watch {msg}"
    print(msg)
    try:
        with open(os.path.join(ROOT, "state", "alerts.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def curl_json(url, headers=None, data=None, method="GET", retries=4, timeout=45):
    """返回 (status, body)。5xx 退避重试；网络错误返回 (0, 错误)。"""
    for i in range(retries):
        cmd = ["curl", "-sS", "--max-time", str(timeout), "-X", method, "-A", UA,
               "-H", "Accept: application/json", "-w", "\n%{http_code}"]
        for k, v in (headers or {}).items():
            cmd += ["-H", f"{k}: {v}"]
        if data is not None:
            cmd += ["--data-binary", json.dumps(data, ensure_ascii=False),
                    "-H", "Content-Type: application/json"]
        cmd.append(url)
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 20)
        except Exception as e:
            if i == retries - 1:
                return 0, str(e)
            time.sleep(3)
            continue
        out = r.stdout or ""
        body, _, code = out.rpartition("\n")
        try:
            code_i = int(code.strip())
        except Exception:
            code_i = 0
        if code_i in (502, 503, 504):
            time.sleep(4 + i * 2)
            continue
        if code_i == 0:
            if i == retries - 1:
                return 0, (r.stderr or out)[:200]
            time.sleep(3)
            continue
        return code_i, body
    return 0, "retry exhausted"


def env_key(path, names):
    for line in open(os.path.expanduser(path), encoding="utf-8"):
        s = line.strip()
        if "=" in s and s.split("=", 1)[0] in names:
            return s.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def is_cloudflare_block(body):
    b = (body or "").lower()
    return "cloudflare" in b or "1010" in b or "just a moment" in b


# ---------------- 各家检查 ----------------

def check_rnote():
    k = os.environ.get("RN_KEY") or env_key("~/.agents/skills/rnote-api/.env", {"RN_KEY", "RNOTE_KEY"})
    if not k:
        return {"name": "rnote", "state": "no_key", "detail": "找不到 RN_KEY"}
    code, body = curl_json(RNOTE_HOST + "/api/v1/account/balance",
                           {"X-API-Key": k, "Accept": "application/json"})
    if code == 200:
        try:
            bal = float(json.loads(body)["balance"])
            return {"name": "rnote", "state": "ok", "balance": bal, "currency": "USD", "detail": f"${bal:.2f}"}
        except Exception:
            return {"name": "rnote", "state": "error", "detail": body[:120]}
    if code in (401, 403) and not is_cloudflare_block(body):
        return {"name": "rnote", "state": "bad_key", "detail": f"HTTP {code} {body[:100]}"}
    return {"name": "rnote", "state": "error", "detail": f"HTTP {code} {body[:120]}"}


def check_deepseek():
    k = os.environ.get("DS_PRO_KEY") or env_key("~/.agents/skills/deepseek-pro/.env", {"DS_PRO_KEY"})
    if not k:
        return {"name": "deepseek", "state": "no_key", "detail": "找不到 DS_PRO_KEY"}
    code, body = curl_json(DEEPSEEK_HOST + "/user/balance", {"Authorization": "Bearer " + k})
    if code == 200:
        try:
            d = json.loads(body)
            infos = d.get("balance_infos") or []
            cny = next((x for x in infos if x.get("currency") == "CNY"), None) or (infos[0] if infos else {})
            bal = float(cny.get("total_balance") or 0)
            return {"name": "deepseek", "state": "ok" if d.get("is_available", True) else "no_credit",
                    "balance": bal, "currency": cny.get("currency", "CNY"),
                    "detail": f"¥{bal:.2f}" + ("" if d.get("is_available", True) else "（is_available=false）")}
        except Exception:
            return {"name": "deepseek", "state": "error", "detail": body[:120]}
    if code == 402 or (code == 403 and "insufficient" in (body or "").lower()):
        return {"name": "deepseek", "state": "no_credit", "detail": f"HTTP {code} 余额不足"}
    if code in (401, 403):
        return {"name": "deepseek", "state": "bad_key", "detail": f"HTTP {code} {body[:100]}"}
    return {"name": "deepseek", "state": "error", "detail": f"HTTP {code} {body[:120]}"}


def _rh_entry():
    """~/.openclaw/openclaw.json 里的 runninghub 配置（accounts.ai / accounts.cn 两套 key）。"""
    try:
        cfg = json.loads(open(os.path.expanduser("~/.openclaw/openclaw.json"), encoding="utf-8").read())
        return cfg.get("skills", {}).get("entries", {}).get("runninghub", {}) or {}
    except Exception:
        return {}


def rh_cn_key():
    """CN 走**企业级 key**：优先 openclaw 的 accounts.cn.apiKey，其次环境变量 / 独立 env 文件。"""
    k = os.environ.get("RUNNINGHUB_CN_KEY", "").strip()
    if k:
        return k
    k = ((_rh_entry().get("accounts") or {}).get("cn") or {}).get("apiKey", "").strip()
    if k:
        return k
    path = os.path.expanduser("~/.config/runninghub-cn.env")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            s2 = line.strip()
            if s2.startswith("RUNNINGHUB_CN_KEY="):
                return s2.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def check_runninghub():
    """`.ai` 个人号：**默认不查了**（2026-12-04 起退出日常监控），只给 `--with-ai` 手动看。
    它 remainPoint 常年 0，但公司出片全走 `.cn`，这条每天报 0 只会稀释告警。"""
    k = os.environ.get("RUNNINGHUB_API_KEY", "").strip()
    if not k:
        try:
            # 顶层 apiKey 是 .cn 那把；.ai 必须取 accounts.ai.apiKey，
            # 否则两格会显示同一个余额（2026-12-02 实测都显示 CN 的 ¥1.16，误判成 .ai 没钱）
            cfg = json.loads(open(os.path.expanduser("~/.openclaw/openclaw.json"), encoding="utf-8").read())
            entry = ((cfg.get("skills") or {}).get("entries") or {}).get("runninghub") or {}
            k = ((entry.get("accounts") or {}).get("ai") or {}).get("apiKey") or ""
            if not k:
                k = entry.get("apiKey", "") or ""
        except Exception:
            k = ""
    if not k:
        return {"name": "runninghub", "state": "no_key", "detail": "找不到 RUNNINGHUB_API_KEY"}
    code, body = curl_json(RUNNINGHUB_HOST + "/uc/openapi/accountStatus",
                           {"Authorization": "Bearer " + k}, {"apikey": k}, method="POST", timeout=20)
    if code == 200:
        try:
            d = json.loads(body)
        except Exception:
            return {"name": "runninghub", "state": "error", "detail": body[:120]}
        if d.get("code") != 0:
            return {"name": "runninghub", "state": "bad_key", "detail": str(d.get("msg"))[:100]}
        data = d.get("data") or {}
        # RunningHub 计费走「点数」remainPoint，不是账户余额 remainMoney、
        # 也不是 remainCoins（那是活动赠币）。看点数才判得出还能不能干活。
        pts = float(data.get("remainPoint") or 0)
        bal = float(data.get("remainMoney") or 0)
        return {"name": "runninghub", "state": "ok", "points": pts, "balance": bal,
                "currency": data.get("currency", "USD"), "api_type": data.get("apiType"),
                "detail": f"{pts:.0f} 点 / ${bal:.2f}（{data.get('apiType')}）"}
    if code in (401, 403):
        return {"name": "runninghub", "state": "bad_key", "detail": f"HTTP {code} {body[:100]}"}
    return {"name": "runninghub", "state": "error", "detail": f"HTTP {code} {body[:120]}"}


def check_volc():
    """火山方舟余额没有可读接口，用「缺 model 的无效请求」当探针：400 = 账号可用，403 = 欠费/停服。"""
    k = os.environ.get("ARK_API_KEY") or env_key("~/.agents/skills/volc-seedance/.env", {"ARK_API_KEY"})
    if not k:
        return {"name": "volc", "state": "no_key", "detail": "找不到 ARK_API_KEY"}
    code, body = curl_json(ARK_URL, {"Authorization": "Bearer " + k},
                           {"model": "", "content": []}, method="POST", timeout=25)
    low = (body or "").lower()
    if code in (200, 400):
        return {"name": "volc", "state": "ok", "detail": "探针 400（账号可用，欠费会返回 403）"}
    if code == 401:
        return {"name": "volc", "state": "bad_key", "detail": "探针 401 key 失效"}
    if code == 403:
        if "overdue" in low or "欠费" in low or "arrear" in low:
            return {"name": "volc", "state": "no_credit", "detail": "403 AccountOverdueError（欠费）"}
        if "notopen" in low or "service" in low and "open" in low:
            return {"name": "volc", "state": "no_credit", "detail": "403 服务未开通/停用"}
        return {"name": "volc", "state": "error", "detail": f"403 {body[:100]}"}
    if code == 429:
        return {"name": "volc", "state": "ok", "detail": "探针 429 限流（账号/余额正常）"}
    return {"name": "volc", "state": "error", "detail": f"HTTP {code} {body[:120]}"}


def tikhub_token():
    try:
        b64 = subprocess.check_output(
            ["ssh", "-o", "ConnectTimeout=8", "-o", "BatchMode=yes", "-o", "IPQoS=none",
             PI, "base64 -w0 /home/pi5/.config/tikhub.env"], text=True, timeout=40).strip()
        import base64
        for line in base64.b64decode(b64).decode().splitlines():
            if line.startswith("TIKHUB_TOKEN="):
                v = line.split("=", 1)[1].strip().strip('"').strip("'").strip()
                return (v[7:].strip() if v.lower().startswith("bearer ") else v), None
    except Exception as e:
        return None, str(e)
    return None, "env 里没有 TIKHUB_TOKEN"


def check_tikhub():
    tok, err = tikhub_token()
    if not tok:
        return {"name": "tikhub", "state": "error", "detail": f"取不到 token: {err}"}
    q = urllib.parse.urlencode({"keyword": "测试", "page": 1, "search_id": "", "search_session_id": ""})
    code, body = curl_json("https://api.tikhub.io/api/v1/xiaohongshu/app_v2/search_notes?" + q,
                           {"Authorization": "Bearer " + tok})
    if code == 200:
        return {"name": "tikhub", "state": "ok", "detail": "探针 200（约 $0.007）"}
    if code == 402:
        return {"name": "tikhub", "state": "no_credit", "detail": "探针 402 余额不足"}
    if code in (401, 403) and not is_cloudflare_block(body):
        return {"name": "tikhub", "state": "bad_key", "detail": f"探针 {code}"}
    if code == 400:
        return {"name": "tikhub", "state": "ok", "detail": "探针 400（上游抓取失败，鉴权/余额正常）"}
    return {"name": "tikhub", "state": "error", "detail": f"HTTP {code} {body[:120]}"}


def check_runninghub_cn():
    """.cn 是**另一个账号**（与 .ai 同域名不同 key），单独一格、单独记账。没配 key 就不出现。"""
    k = rh_cn_key()
    if not k:
        return None
    host = ((_rh_entry().get("accounts") or {}).get("cn") or {}).get("baseUrl") or RUNNINGHUB_CN_HOST
    code, body = curl_json(host.rstrip("/") + "/uc/openapi/accountStatus",
                          {"Authorization": "Bearer " + k}, {"apikey": k}, method="POST", timeout=20)
    if code == 200:
        try:
            d = json.loads(body)
        except Exception:
            return {"name": "runninghub_cn", "state": "error", "detail": body[:120]}
        if d.get("code") != 0:
            return {"name": "runninghub_cn", "state": "bad_key", "detail": str(d.get("msg"))[:100]}
        data = d.get("data") or {}
        pts = float(data.get("remainPoint") or 0)
        bal = float(data.get("remainMoney") or 0)
        return {"name": "runninghub_cn", "state": "ok", "points": pts, "balance": bal,
                "currency": data.get("currency", "CNY"), "api_type": data.get("apiType"),
                "detail": f"{pts:.0f} 点 / ¥{bal:.2f}（{data.get('apiType')}）"}
    if code in (401, 403):
        return {"name": "runninghub_cn", "state": "bad_key", "detail": f"HTTP {code} {body[:100]}"}
    return {"name": "runninghub_cn", "state": "error", "detail": f"HTTP {code} {body[:120]}"}


# 2026-12-04 Owner 决定：`.ai` 个人号退出日常监控（0 点且无调用方），只保留 .cn 企业号。
# 要临时看 .ai 就 `--with-ai`，它只出现在输出里，不进默认告警路径。
def check_linseek():
    """LinSeek 出图钱包（2026-12-14 财务要求接入 /api/balances）。读本地快照，不打 API。"""
    try:
        d = json.load(open(os.path.join(ROOT, "state", "linseek-wallet.json"), encoding="utf-8"))
        w = float(d.get("wallet"))
    except Exception as e:
        return {"name": "linseek", "state": "error", "detail": f"无钱包快照：{str(e)[:80]}"}
    low = 3.0
    state = "alarm" if w < low else "ok"
    return {"name": "linseek", "balance": round(w, 2), "currency": "USD", "state": state,
            "detail": f"阈值 ${low:.1f}；出图钱包（GPT Image 2.6）"}


CHECKS = [check_rnote, check_tikhub, check_deepseek, check_volc, check_runninghub_cn, check_linseek]


def push_balances(res):
    """把这一轮余额快照推到中台 /api/balances（页面「平台余额」卡读它）。"""
    items = [{"service": r["name"], "balance": r.get("balance"), "currency": r.get("currency"),
              "state": r["state"], "detail": r.get("detail")} for r in res]
    code, body = curl_json(API + "/api/balances", {}, {"items": items}, method="POST", timeout=20)
    if code != 200:
        print(f"⚠️ 余额快照未推上中台：HTTP {code} {(body or '')[:120]}")
        return False
    return True


def record_balance_spend():
    """用「昨日余额 − 今日余额」给能读余额的平台记当天实测开销（deepseek / runninghub）。
    rnote 已按次记账，火山/tikhub 拿不到余额，都不在这里重复记。"""
    code, body = curl_json(API + "/api/balances", {}, method="GET", timeout=20)
    if code != 200:
        print(f"⚠️ 取不到余额差，跳过开销记账：HTTP {code}")
        return
    try:
        data = json.loads(body)
    except Exception:
        return
    day = datetime.now(TZ).date().isoformat()
    for it in data.get("items", []):
        svc = it.get("service")
        spend = it.get("spend_today")
        if svc not in ("deepseek", "runninghub", "runninghub_cn") or not spend or spend < 0.01:
            continue
        cur = it.get("currency") or "CNY"
        cny = round(spend if cur == "CNY" else spend * USD_CNY, 3)
        row = {"day": day, "category": svc, "item": f"{day} {svc} 实测消耗（余额差）",
               "amount_cny": cny, "detail": f"余额差 {cur} {spend:.2f}" + ("" if cur == "CNY" else f" × {USD_CNY:g}"),
               "source": "measured", "upsert": True}
        c2, b2 = curl_json(API + "/api/cost", {}, row, method="POST", timeout=20)
        if c2 in (200, 201):
            print(f"已记 {svc} 今日开销 ¥{cny:.2f}")
        else:
            print(f"⚠️ {svc} 开销未记账：HTTP {c2} {(b2 or '')[:100]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--no-push", action="store_true", help="只检查，不把快照/开销推到中台")
    ap.add_argument("--rnote-min", type=float, default=1.0, help="rnote 余额低于此值告警（美元）")
    ap.add_argument("--deepseek-min", type=float, default=10.0, help="DeepSeek 余额低于此值告警（人民币）")
    ap.add_argument("--runninghub-min", type=float, default=50.0,
                    help="RunningHub CN 点数低于此值告警（Owner 2026-12-04：总共只买 2000 点，阈值定 50）")
    ap.add_argument("--with-ai", action="store_true", help="顺带查一次 runninghub.ai 个人号（只打印，不参与告警）")
    a = ap.parse_args()

    fns = list(CHECKS) + ([check_runninghub] if a.with_ai else [])
    res = [r for r in (fn() for fn in fns) if r]
    if a.with_ai:  # 手动查的 .ai 只打印，不参与告警判断
        for r in res:
            if r["name"] == "runninghub":
                r["no_alert"] = True
    if not a.no_push:
        push_balances(res)
        record_balance_spend()
    for r in res:
        bal = f" {r['detail']}" if r.get("detail") else ""
        print(f"  {r['name']:<11} {r['state']:<10}{bal}")

    mins = {"rnote": (a.rnote_min, "$"), "deepseek": (a.deepseek_min, "¥"),
            "runninghub": (a.runninghub_min, "$"), "runninghub_cn": (a.runninghub_min, "")}
    alerts = []
    for r in res:
        if r.get("no_alert"):
            continue
        if r["state"] == "no_credit":
            alerts.append(f"【{r['name']}】余额不足，已无法调用（{r['detail']}）")
        elif r["state"] == "bad_key":
            alerts.append(f"【{r['name']}】API key 失效（{r['detail']}）")
        elif r["state"] == "no_key":
            alerts.append(f"【{r['name']}】找不到 key（{r['detail']}）")
        elif r["state"] == "error":
            alerts.append(f"【{r['name']}】检查失败：{r['detail']}")
        elif r["state"] == "ok" and r["name"].startswith("runninghub") and r.get("points") is not None:
            # RunningHub 只认点数：账户里还有现金不代表能出片（.cn 就是 ¥1.16 但有 2030 点）
            if r["points"] < a.runninghub_min:
                alerts.append(f"【{r['name']}】点数 {r['points']:.0f}（≈{r['points'] / 30:.0f} 秒 480p），"
                              f"低于阈值 {a.runninghub_min:.0f}（≈{a.runninghub_min / 30:.0f} 秒），建议充值")
        elif r["state"] == "ok" and r["name"] in mins and r.get("balance") is not None:
            lim, sym = mins[r["name"]]
            if r["balance"] < lim:
                alerts.append(f"【{r['name']}】余额 {sym}{r['balance']:.2f}，低于阈值 {sym}{lim:.2f}，建议提前充值")

    if not alerts:
        print("全部正常，不发邮件")
        return

    body = "API 余额看门狗 · " + datetime.now(TZ).strftime("%Y-%m-%d %H:%M %Z") + "\n\n" + "\n".join(alerts)
    body += ("\n\n明细：\n" + "\n".join(f"- {r['name']}: {r['state']} {r.get('detail', '')}" for r in res)
             + "\n\n充值：rnote https://rnote.dev ｜ tikhub https://tikhub.io ｜ DeepSeek https://platform.deepseek.com/top_up"
             + " ｜ 火山方舟 https://console.volcengine.com/finance/overview ｜ RunningHub https://www.runninghub.ai/vip-rights/4 ｜ RunningHub CN https://www.runninghub.cn/vip-rights/4")
    log("ALERT " + " | ".join(alerts))
    if a.dry:
        print("\n[dry] 邮件内容：\n" + body)
        return
    rc = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                         "--subject", "【视频翻拍公司】API 余额告警", "--body", body],
                        capture_output=True, text=True, timeout=180)
    print("邮件:", "已发送" if rc.returncode == 0 else f"失败 {rc.returncode} {(rc.stdout + rc.stderr)[-200:]}")


if __name__ == "__main__":
    main()
