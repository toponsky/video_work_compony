#!/usr/bin/env python3
"""回归：verify_platforms 发布中保护（2026-12-16，12-14/12-16 两次 08:33/08:35 误报）。

背景：三平台 fanout 是串行（sph→抖音→小红书）；发布中途调 verify_platforms 会把
「正在发」报成「缺平台」并发邮件。带邮件模式现在遇到发布进程会先等本批发完。

跑法：python3 scripts/tests/test_verify_platforms.py
（纯本地：mock API / 进程表 / 发信，不联网、不发信、不发布）
"""
import importlib.util
import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location(
    "vp", os.path.join(ROOT, "scripts", "verify_platforms.py"))
vp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vp)

GAP_ROWS = [{"slug": "20261216-news-sppi", "status": "published", "platforms": ["sph"]}]
OK_ROWS = [{"slug": "20261216-news-sppi", "status": "published",
            "platforms": ["sph", "douyin", "xhs"]}]
INFLIGHT = [(123, "python3 scripts/daily_publish.py --slots 1,2")]


class RunMixin:
    def run_verify(self, argv, snapshots, inflight_seq, env=None):
        """跑 main()；返回 (exit_code, stdout, email_calls)。"""
        email_calls = []

        def fake_subprocess_run(cmd, *a, **kw):
            # notify_email.py 调用；其它调用不应发生（进程表由 _publish_in_flight mock）
            if any("notify_email.py" in str(x) for x in cmd):
                email_calls.append(cmd)
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch.object(vp, "_fetch_rows", side_effect=list(snapshots)), \
             mock.patch.object(vp, "_publish_in_flight", side_effect=list(inflight_seq)), \
             mock.patch.object(vp, "subprocess") as m_sub, \
             mock.patch.object(vp.time, "sleep") as m_sleep, \
             mock.patch.object(sys, "argv", ["verify_platforms.py"] + argv), \
             mock.patch.dict(os.environ, env or {}):
            m_sub.run.side_effect = fake_subprocess_run
            buf = io.StringIO()
            code = 0
            with redirect_stdout(buf):
                try:
                    vp.main()
                except SystemExit as e:
                    code = e.code
            return code, buf.getvalue(), email_calls, m_sleep


class TestPublishInFlightGuard(RunMixin, unittest.TestCase):
    def test_waits_for_inflight_then_all_ok(self):
        """批次中段：先缺口+发布中 → 等；发完变齐 → ALL_OK，不发信。"""
        code, out, emails, sleep = self.run_verify(
            ["--day", "2026-12-16"], [GAP_ROWS, OK_ROWS], [INFLIGHT])
        self.assertEqual(code, 0, out)
        self.assertIn("PUBLISH_IN_FLIGHT", out)
        self.assertIn("ALL_OK", out)
        self.assertEqual(emails, [])
        self.assertEqual(sleep.call_count, 1)

    def test_gap_after_batch_emails(self):
        """批次已结束仍缺平台：照常发信、exit 2。"""
        code, out, emails, sleep = self.run_verify(
            ["--day", "2026-12-16"], [GAP_ROWS], [[], []])
        self.assertEqual(code, 2, out)
        self.assertEqual(len(emails), 1)
        self.assertEqual(sleep.call_count, 0)
        self.assertIn("三平台未齐", " ".join(emails[0]))

    def test_gap_while_inflight_then_ends_still_gap_emails(self):
        """等完后发布进程已退、仍缺平台 → 发信（真实失败，如 12-15 的 300342）。"""
        code, out, emails, sleep = self.run_verify(
            ["--day", "2026-12-16"], [GAP_ROWS, GAP_ROWS], [INFLIGHT, [], []])
        self.assertEqual(code, 2, out)
        self.assertEqual(len(emails), 1)
        self.assertEqual(sleep.call_count, 1)

    def test_no_email_skips_wait_and_email(self):
        """中途轮询 --no-email：不等待、不发信。"""
        code, out, emails, sleep = self.run_verify(
            ["--day", "2026-12-16", "--no-email"], [GAP_ROWS], [])
        self.assertEqual(code, 2, out)
        self.assertEqual(emails, [])
        self.assertEqual(sleep.call_count, 0)

    def test_no_wait_disables_guard(self):
        code, out, emails, sleep = self.run_verify(
            ["--day", "2026-12-16", "--no-wait"], [GAP_ROWS], [INFLIGHT, INFLIGHT])
        self.assertEqual(code, 2, out)
        self.assertEqual(len(emails), 1)
        self.assertEqual(sleep.call_count, 0)
        self.assertIn("在跑", " ".join(emails[0]) if emails else out)

    def test_timeout_still_emails_with_caveat(self):
        """发布超时（默认 420s）仍在跑：发信但正文带「可能尚未发完」提示。"""
        code, out, emails, sleep = self.run_verify(
            ["--day", "2026-12-16"], [GAP_ROWS],
            [INFLIGHT, INFLIGHT], env={"VERIFY_PUBLISH_WAIT": "0"})
        self.assertEqual(code, 2, out)
        self.assertEqual(len(emails), 1)
        self.assertEqual(sleep.call_count, 0)
        self.assertIn("可能尚未发完", " ".join(emails[0]))


class TestInFlightDetection(unittest.TestCase):
    PS_OUT = """\
  100 /Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python scripts/daily_publish.py --slots 1,2
  101 grep -n scripts/daily_publish.py /Users/yimingliu/视频翻拍公司/scripts/*.py
  102 bash -c cd /Users/yimingliu/视频翻拍公司 && python3 scripts/daily_publish.py --slots 1,2 > logs/x.log 2>&1
  103 python3 scripts/verify_platforms.py --day 2026-12-16
  104 /Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python /Users/yimingliu/视频翻拍公司/scripts/publish_platform.py dy --file x.mp4
  105 sed -n 1,50p scripts/publish_platform.py
  106 bash -c sleep 540; python3 scripts/verify_platforms.py --day 2026-12-16 --no-email
"""
    def test_only_real_publishers_detected(self):
        with mock.patch.object(vp.subprocess, "run",
                               return_value=mock.Mock(stdout=self.PS_OUT)):
            hits = vp._publish_in_flight()
        pids = sorted(p for p, _ in hits)
        self.assertEqual(pids, [100, 102, 104], hits)


if __name__ == "__main__":
    unittest.main(verbosity=2)
