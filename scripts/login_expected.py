#!/usr/bin/env python3
"""计划内「登录失效等待窗口」判据（心跳 / 平台保活 / 采集共用）。

背景（2026-12-14 23:00）：22:40 视频号 300342，22:58 仍未扫码 → 值班口径收页、
转 07:00 再出码（state/runbook-2026-12-15-morning.md）。窗口内登录页已关、无码可扫，
但心跳/保活/05:10 采集仍会每小时发飞书「需扫码」——对度假中的鸣总是无意义重复打扰
（假期模式 D-20261211-03b-b：「只在异常时发」）。

规则（沿用 D-20261214-25 GPU 豁免文件口径）：
  - 文件：state/login-expected-down.yaml；必须带 platform / until（具体日期时刻）/ owner；
  - 到 until 自动失效（过期即不豁免 → 告警恢复正常）；
  - 有效期 >24h 不豁免；缺字段/格式错不豁免（宁可不静默，也不能把告警关死）；
  - 只抑制「登录失效（AUTH_FAIL/300342）」这一类告警，其它告警（发布失败/EGO_ERR/对账等）不受影响；
  - 重开登录页时由 sph_login_recover.reopen_login() 删文件（页面开了 = 可扫码，告警应立即恢复正常）。

文件示例：
  platform: sph
  since: 2026-12-14T22:58:09+00:00
  until: 2026-12-15T07:00:00+00:00
  owner: session-a0fd5e39-...
  reason: 22:58 未扫码 → 收页转 07:00 再出码
"""
import datetime
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "state", "login-expected-down.yaml")
MAX_HOURS = 24


def _parse(txt):
    d = {}
    for line in txt.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or ":" not in s:
            continue
        k, v = s.split(":", 1)
        d[k.strip()] = v.strip().strip("\"'")
    return d


def in_expected_down(platform, now_dt=None):
    """platform 是否处于计划内登录失效窗口。返回 (bool, 说明)。"""
    now_dt = now_dt or datetime.datetime.now(datetime.timezone.utc)
    if now_dt.tzinfo is None:
        now_dt = now_dt.replace(tzinfo=datetime.timezone.utc)
    try:
        if not os.path.exists(PATH):
            return False, ""
        d = _parse(open(PATH, encoding="utf-8").read())
        plats = [p.strip() for p in d.get("platform", "").split(",") if p.strip()]
        if platform not in plats:
            return False, ""
        until, owner = d.get("until", ""), d.get("owner", "")
        if not until or not owner:
            return False, ""
        if len(until) < 10 or not until[:4].isdigit():
            return False, ""
        until_dt = datetime.datetime.fromisoformat(
            until.replace(" ", "T").replace("Z", "+00:00"))
        if until_dt.tzinfo is None:
            until_dt = until_dt.replace(tzinfo=datetime.timezone.utc)
        if now_dt >= until_dt:
            return False, ""
        if (until_dt - now_dt).total_seconds() > MAX_HOURS * 3600:
            return False, ""
        reason = d.get("reason", "")[:100]
        return True, f"planned login-down until={until} owner={owner} reason={reason}"
    except Exception:
        return False, ""


def split_bad(platforms, now_dt=None):
    """把失效平台分成 (计划内静默, 仍需告警, 说明 map)。"""
    quiet, real, notes = [], [], {}
    for p in platforms:
        ok, why = in_expected_down(p, now_dt)
        if ok:
            quiet.append(p)
            notes[p] = why
        else:
            real.append(p)
    return quiet, real, notes
