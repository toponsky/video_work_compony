#!/usr/bin/env python3
"""回归测试：ego space 清理隔离（2026-12-18 CC dy「Task space does not exist」事故）。

事故：`sph_api_precheck.py` 在 finally 里跑 `ego_spaces.py --close --keep sph-login-qr`，
全量关掉所有 agent space，把并发在飞的 `dy-pub-*` 发布空间一起关掉 → 发布 submit 时失败。
本测试锁住：
  ① 全局 --close 在发布/采集进程在跑时自动保护在飞前缀（`_active_prefixes`）；
  ② 等待/监控类 bash 命令行（`sleep 900; python3 scripts/publish_platform.py ...`）不误判为在发布；
  ③ 预核/发布调用方只按自己的前缀清理（源码不变量），API 会话读完 cookie 自关。
"""
import os, subprocess, sys, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import ego_spaces  # noqa: E402

# 真实 `ps -ax -o command` 输出只有 COMMAND 列（无 PID 前缀）
PS_SAMPLE = """COMMAND
/Library/Frameworks/Python.framework/Versions/3.11/Resources/Python.app/Contents/MacOS/Python scripts/daily_publish.py --slots 1,2
bash -c cd /Users/x/pkg && sleep 900; python3 scripts/preflight_sph.py
/usr/local/bin/python3 scripts/preflight_sph.py
/usr/local/bin/python3 scripts/sph_api_precheck.py
/bin/bash scripts/collect_video_stats.sh
/usr/local/bin/python3 scripts/sph_stats_api.py
"""


def _fake_ps(out):
    return subprocess.CompletedProcess(["ps"], 0, stdout=out, stderr="")


class GuardTest(unittest.TestCase):
    def test_active_prefixes_detected(self):
        with mock.patch.object(ego_spaces.subprocess, "run", return_value=_fake_ps(PS_SAMPLE)):
            got = ego_spaces._active_prefixes()
        for p in ("dy-pub-", "xhs-publish", "sph-publish-", "sph-api-",
                  "sph-apipre-", "sph-check-", "videostats-"):
            self.assertIn(p, got, got)

    def test_sleep_wrapper_not_matched(self):
        out = "bash -c cd /Users/pkg && sleep 900; python3 scripts/publish_platform.py --file a.mp4\n"
        with mock.patch.object(ego_spaces.subprocess, "run", return_value=_fake_ps(out)):
            self.assertEqual(ego_spaces._active_prefixes(), [])

    def test_global_close_js_has_active_guard(self):
        js = ego_spaces.CLOSE_JS
        self.assertIn("KEPT_ACTIVE", js)
        self.assertIn("__ACTIVE__", js)
        self.assertIn("keptByActive", js)

    def test_force_bypasses_global_guard(self):
        with open(os.path.join(ROOT, "scripts", "ego_spaces.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertIn('force = "--force" in sys.argv', src)
        self.assertIn("active = [] if (force or prefix) else _active_prefixes()", src)

    def test_callers_scope_cleanup(self):
        def rd(name):
            with open(os.path.join(ROOT, "scripts", name), encoding="utf-8") as f:
                return f.read()
        self.assertIn('"--prefix", "sph-apipre-"', rd("sph_api_precheck.py"))
        self.assertIn('"dy": "dy-pub-"', rd("publish_platform.py"))
        self.assertIn('"dy": "dy-pub-", "xhs": "xhs-publish"', rd("daily_publish.py"))
        self.assertIn("completeTaskSpace", rd("publish_sph_api.py"))

    def test_rd_protect_in_global_close(self):
        """R&D 手读 space（youtube-/yt-/yt_）全局 --close 一律跳过；仅 --include-rd 才清。"""
        self.assertEqual(ego_spaces.RD_PROTECT, ["youtube-", "yt-", "yt_"])
        self.assertIn("__PROTECT__", ego_spaces.CLOSE_JS)
        self.assertIn("keptByProtect", ego_spaces.CLOSE_JS)
        captured = []

        def fake_run(js, timeout=120):
            captured.append(js)
            return "CLOSED:[]\n"

        with mock.patch.object(ego_spaces, "run", side_effect=fake_run), \
             mock.patch.object(ego_spaces, "_active_prefixes", return_value=[]):
            with mock.patch.object(sys, "argv", ["ego_spaces.py", "--close"]):
                with self.assertRaises(SystemExit) as cm:
                    ego_spaces.main()
                self.assertEqual(cm.exception.code, 0)
            with mock.patch.object(sys, "argv", ["ego_spaces.py", "--close", "--include-rd"]):
                with self.assertRaises(SystemExit) as cm:
                    ego_spaces.main()
                self.assertEqual(cm.exception.code, 0)
        self.assertIn('const PROTECT = ["youtube-", "yt-", "yt_"];', captured[0])
        self.assertIn("keptByProtect", captured[0])
        self.assertIn("const PROTECT = [];", captured[1])


if __name__ == "__main__":
    unittest.main()
