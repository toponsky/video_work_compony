#!/usr/bin/env python3
"""alert.py 并发发送/兜底/去重回归测试（2026-12-18 飞书 404 误报 + 告警风暴修复）。

不真发飞书/邮件：monkeypatch send_im/send_mail/log。
验证：
  A IM 失败（飞书侧原因）时，主邮件与 IM 重试并发（主邮件不被 IM 重试拖慢），且补发「!! 飞书通道失效」
  B IM 成功时只发一封邮件，返回 0
  C info 级别只留档，不发任何通道
  D DSH 不可达（Connection refused）导致 IM 失败时：不补发「飞书通道失效」（非飞书故障）
  E 同标题告警在去重窗口内只发一次（防邮件→会话风暴）
  F 「飞书通道失效」兜底邮件本身 10 分钟最多一封
运行：python3 scripts/tests/test_alert_parallel.py
"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AL = str(REPO / "scripts" / "alert.py")
spec = importlib.util.spec_from_file_location("alert_mod", AL)
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)

a.log = lambda *args, **k: None
_TMP = tempfile.mkdtemp(prefix="alert-test-")
a.STATE = os.path.join(_TMP, "alert-dedupe.json")
calls = []


def reset_state():
    for p in (a.STATE, a.STATE + ".lock", a.STATE + ".tmp"):
        try:
            os.remove(p)
        except FileNotFoundError:
            pass


def make_fakes(im_res):
    calls.clear()

    def fake_im(title, body):
        calls.append(("im_start", time.time(), title))
        time.sleep(0.5)
        calls.append(("im_end", time.time()))
        if im_res is True:
            return True, '{"sent": true}'
        if im_res is False:
            return False, "IM tgt_a 失败: HTTP 404 unknown-bot"
        return False, im_res

    def fake_mail(title, body):
        calls.append(("mail", time.time(), title))
        time.sleep(0.05)
        return True, ""

    a.send_im = fake_im
    a.send_mail = fake_mail


def run(argv):
    sys.argv = ["alert.py"] + argv
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = a.main()
    return rc, buf.getvalue()


DSH_DOWN_MSG = ("IM 投递 3 个目标；DSH age=17s，启动窗口内重试上限 120s；bot-not-connected 可延至 60s\n"
                "IM tgt_a 第1次失败: 连接失败: [Errno 61] Connection refused（可重试）")

# A) IM 失败（飞书侧原因）：主邮件必须与重试并发（不延迟），且补发「!! 飞书通道失效」
reset_state()
make_fakes(False)
t0 = time.time()
rc, out = run(["--level", "urgent", "--title", "DSH web 重启了", "--body", "x"])
dt = time.time() - t0
mails = [c for c in calls if c[0] == "mail"]
assert rc == 2, rc
assert len(mails) == 2, mails
assert "!! 飞书通道失效" in mails[1][2], mails[1]
assert mails[0][1] - t0 < 0.4, ("main mail delayed", mails[0][1] - t0)
assert 0.45 <= dt <= 1.0, dt
assert "IM=fail MAIL=ok" in out
print("PASS A: concurrent mail + fallback; main mail at +%.2fs, total %.2fs" % (mails[0][1] - t0, dt))

# B) IM 成功：只发一封邮件，返回 0
reset_state()
make_fakes(True)
rc, out = run(["--level", "normal", "--title", "测试", "--body", "x"])
mails = [c for c in calls if c[0] == "mail"]
assert rc == 0 and len(mails) == 1, (rc, mails)
assert "IM=ok MAIL=ok" in out
print("PASS B: ok path, one mail")

# C) info 级别：不发任何通道
reset_state()
make_fakes(True)
rc, out = run(["--level", "info", "--title", "测试", "--body", "x"])
assert rc == 0 and len(calls) == 0, (rc, calls)
print("PASS C: info only")

# D) DSH 不可达：主邮件照发，但不补发「飞书通道失效」
reset_state()
make_fakes(DSH_DOWN_MSG)
rc, out = run(["--level", "urgent", "--title", "10:45 重启后核对异常", "--body", "x"])
mails = [c for c in calls if c[0] == "mail"]
assert rc == 2, rc
assert len(mails) == 1, mails
assert "DSH 不可达" in out and "不补发" in out, out
print("PASS D: DSH-down IM failure -> main mail only, no fallback")

# E) 同标题去重：窗口内第二次不再发 IM/邮件
reset_state()
make_fakes(True)
rc1, out1 = run(["--level", "urgent", "--title", "重复告警", "--body", "x"])
n1 = len(calls)
rc2, out2 = run(["--level", "urgent", "--title", "重复告警", "--body", "x"])
assert rc1 == 0 and rc2 == 0, (rc1, rc2)
assert len(calls) == n1, calls
assert "DEDUPE" in out2, out2
print("PASS E: duplicate title suppressed within window")

# F) 兜底邮件冷却：不同标题的两次飞书失败，兜底邮件只发一次
reset_state()
make_fakes(False)
rc1, _ = run(["--level", "urgent", "--title", "告警甲", "--body", "x"])
m1 = [c for c in calls if c[0] == "mail"]
rc2, out2 = run(["--level", "urgent", "--title", "告警乙", "--body", "x"])
m2 = [c for c in calls if c[0] == "mail"]
assert rc1 == 2 and rc2 == 2, (rc1, rc2)
assert len(m1) == 2, m1                  # 主邮件 + 兜底
assert len(m2) == 3, m2                  # 只再多一封主邮件（兜底被冷却）
assert "兜底邮件" in out2, out2
print("PASS F: fallback email cooled down")

print("ALL ALERT TESTS PASSED")
