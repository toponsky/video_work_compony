#!/usr/bin/env python3
"""alert.py 并发发送/兜底回归测试（2026-12-18 飞书 404 误报修复）。

不真发飞书/邮件：monkeypatch send_im/send_mail/log。
验证：
  - IM 失败时，主邮件与 IM 重试并发（主邮件不被 IM 重试拖慢），且补发「!! 飞书通道失效」
  - IM 成功时只发一封邮件，返回 0
  - info 级别只留档，不发任何通道
运行：python3 scripts/tests/test_alert_parallel.py
"""
import contextlib
import importlib.util
import io
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AL = str(REPO / "scripts" / "alert.py")
spec = importlib.util.spec_from_file_location("alert_mod", AL)
a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(a)

a.log = lambda *args, **k: None
calls = []


def make_fakes(im_ok):
    calls.clear()

    def fake_im(title, body):
        calls.append(("im_start", time.time(), title))
        time.sleep(0.5)
        calls.append(("im_end", time.time()))
        return (True, '{"sent": true}') if im_ok else (False, "IM tgt_a 失败: HTTP 404 unknown-bot")

    def fake_mail(title, body):
        calls.append(("mail", time.time(), title))
        time.sleep(0.05)
        return True, ""

    a.send_im = fake_im
    a.send_mail = fake_mail


# 1) IM 失败：主邮件必须与重试并发（不延迟），且补发「!! 飞书通道失效」
make_fakes(False)
sys.argv = ["alert.py", "--level", "urgent", "--title", "DSH web 重启了", "--body", "x"]
buf = io.StringIO()
t0 = time.time()
with contextlib.redirect_stdout(buf):
    rc = a.main()
dt = time.time() - t0
mails = [c for c in calls if c[0] == "mail"]
assert rc == 2, rc
assert len(mails) == 2, mails
assert "!! 飞书通道失效" in mails[1][2], mails[1]
assert mails[0][1] - t0 < 0.4, ("main mail delayed", mails[0][1] - t0)
assert 0.45 <= dt <= 1.0, dt
assert "IM=fail MAIL=ok" in buf.getvalue()
print("PASS A: concurrent mail + fallback; main mail at +%.2fs, total %.2fs" % (mails[0][1] - t0, dt))

# 2) IM 成功：只发一封邮件，返回 0
make_fakes(True)
sys.argv = ["alert.py", "--level", "normal", "--title", "测试", "--body", "x"]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = a.main()
mails = [c for c in calls if c[0] == "mail"]
assert rc == 0 and len(mails) == 1, (rc, mails)
assert "IM=ok MAIL=ok" in buf.getvalue()
print("PASS B: ok path, one mail")

# 3) info 级别：不发任何通道
make_fakes(True)
sys.argv = ["alert.py", "--level", "info", "--title", "测试", "--body", "x"]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = a.main()
assert rc == 0 and len(calls) == 0, (rc, calls)
print("PASS C: info only")
print("ALL ALERT TESTS PASSED")
