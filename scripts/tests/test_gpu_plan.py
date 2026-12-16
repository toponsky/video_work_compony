#!/usr/bin/env python3
"""回归：gpu_plan 默认只读 / 写盘必须 --write（2026-12-16）。

背景：11:58 裸跑误盖值班对齐排程 + 12:04 值班验证时又踩一次（裸跑写盘 29.4%→52.1%）。
规则（CFO 20:07）：裸跑 / --show / --derive 一律只读；写盘必须显式 --write。
用例（真阳性 + 假阳性 + 边界）：
  1. 裸跑 --day → DRY_RUN、不写盘（真阳性：防再误写）
  2. --day --write → 写盘（假阳性：--write 仍要能写）
  3. --day --show → 只读、不写盘
  4. 边界：state 已有不同 expected → 不写盘、文件保持原样、打印 NOTE
  5. --derive 无 --write → DERIVE_DRY、不写盘
  6. GPU_PLAN_STATE_DIR 隔离：默认 repo/state、设环境变量后写盘只落临时目录
  7. --derive --write → 推导结果写盘（note 带 derive 标记）

跑法：python3 scripts/tests/test_gpu_plan.py
（纯本地：mock state_path/build 或 GPU_PLAN_STATE_DIR 指向临时目录，不联网、不碰真实 state/gpu-plan-*.json）
"""
import importlib.util
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location(
    "gp", os.path.join(ROOT, "scripts", "gpu_plan.py"))
gp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gp)

PLAN = [85, 85, 85, 0, 0, 0, 0, 0, 0, 0, 0, 0, 90, 90, 90, 0, 0, 0, 30, 30, 30, 30, 30, 30]
OTHER = [85] * 24


class GpuPlanDryRunTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gp_test_")
        self.plan_path = os.path.join(self.tmp, "gpu-plan-2099-01-01.json")

    def _run(self, argv, **patches):
        buf = io.StringIO()
        with mock.patch.object(gp, "state_path", return_value=self.plan_path), \
                mock.patch.object(gp, "build", return_value=list(PLAN)), \
                redirect_stdout(buf):
            gp.main(argv)
        return buf.getvalue()

    def test_bare_run_is_dry(self):
        """裸跑 --day：打印 DRY_RUN，不创建文件。"""
        out = self._run(["--day", "2099-01-01"])
        self.assertIn("DRY_RUN", out)
        self.assertNotIn("写入", out)
        self.assertFalse(os.path.exists(self.plan_path))

    def test_write_creates_file(self):
        """--write：写盘且 expected 落盘。"""
        out = self._run(["--day", "2099-01-01", "--write"])
        self.assertIn("写入", out)
        self.assertTrue(os.path.exists(self.plan_path))
        import json
        with open(self.plan_path, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["expected_pct_by_hour"], PLAN)

    def test_show_is_readonly(self):
        """--show：只读，不写盘。"""
        out = self._run(["--day", "2099-01-01", "--show"])
        self.assertIn("DRY_RUN", out)
        self.assertIn("00:00", out)
        self.assertFalse(os.path.exists(self.plan_path))

    def test_existing_plan_not_overwritten_without_write(self):
        """边界：已有不同 plan → 裸跑不写盘、文件保持原样、打印 NOTE。"""
        import json
        with open(self.plan_path, "w", encoding="utf-8") as f:
            json.dump({"day": "2099-01-01", "expected_pct_by_hour": OTHER}, f)
        before = open(self.plan_path, encoding="utf-8").read()
        out = self._run(["--day", "2099-01-01"])
        after = open(self.plan_path, encoding="utf-8").read()
        self.assertEqual(before, after)
        self.assertIn("未写盘，文件未动", out)

    def test_derive_without_write_is_dry(self):
        """--derive 无 --write：DERIVE_DRY，不写盘。"""
        # 避免依赖真实 heartbeat/_pick_backlog：mock 掉 importlib 的 spec 装载
        class _FakeHB:
            @staticmethod
            def _pick_backlog():
                return []
        with mock.patch.object(gp, "state_path", return_value=self.plan_path), \
                mock.patch.object(gp, "build", return_value=list(PLAN)), \
                mock.patch("importlib.util.spec_from_file_location",
                           return_value=mock.Mock(loader=mock.Mock(
                               exec_module=lambda m: setattr(m, "_pick_backlog", _FakeHB._pick_backlog))) ), \
                mock.patch("importlib.util.module_from_spec", return_value=_FakeHB()):
            buf = io.StringIO()
            with redirect_stdout(buf):
                gp.main(["--day", "2099-01-01", "--derive"])
            out = buf.getvalue()
        self.assertIn("DERIVE_DRY", out)
        self.assertFalse(os.path.exists(self.plan_path))

    def test_env_var_isolates_state_path(self):
        """GPU_PLAN_STATE_DIR：默认 repo/state；设后裸跑不写、--write 只落临时目录。"""
        import json
        env_key = "GPU_PLAN_STATE_DIR"
        saved = os.environ.pop(env_key, None)
        tmp_abs = os.path.abspath(self.tmp)
        try:
            self.assertEqual(gp.state_dir(), os.path.join(ROOT, "state"))
            os.environ[env_key] = self.tmp
            self.assertEqual(gp.state_dir(), tmp_abs)
            self.assertEqual(gp.state_path("2099-01-01"),
                             os.path.join(tmp_abs, "gpu-plan-2099-01-01.json"))
            buf = io.StringIO()
            with redirect_stdout(buf):
                gp.main(["--day", "2099-01-01"])
            self.assertIn("DRY_RUN", buf.getvalue())
            self.assertFalse(os.path.exists(self.plan_path))
            buf = io.StringIO()
            with redirect_stdout(buf):
                gp.main(["--day", "2099-01-01", "--write"])
            self.assertIn("写入", buf.getvalue())
            self.assertTrue(os.path.exists(self.plan_path))
            with open(self.plan_path, encoding="utf-8") as f:
                d = json.load(f)
            self.assertEqual(d["day"], "2099-01-01")
            self.assertEqual(len(d["expected_pct_by_hour"]), 24)
        finally:
            os.environ.pop(env_key, None)
            if saved is not None:
                os.environ[env_key] = saved

    def test_derive_with_write_writes(self):
        """--derive + --write：确实写盘，note 带 derive 标记。"""
        import json

        class _FakeHB:
            @staticmethod
            def _pick_backlog():
                return []

        with mock.patch.object(gp, "state_path", return_value=self.plan_path), \
                mock.patch.object(gp, "build", return_value=list(PLAN)), \
                mock.patch("importlib.util.spec_from_file_location",
                           return_value=mock.Mock(loader=mock.Mock(
                               exec_module=lambda m: setattr(m, "_pick_backlog", _FakeHB._pick_backlog))) ), \
                mock.patch("importlib.util.module_from_spec", return_value=_FakeHB()):
            buf = io.StringIO()
            with redirect_stdout(buf):
                gp.main(["--day", "2099-01-01", "--derive", "--write"])
            out = buf.getvalue()
        self.assertIn("写入", out)
        self.assertTrue(os.path.exists(self.plan_path))
        with open(self.plan_path, encoding="utf-8") as f:
            d = json.load(f)
        self.assertIn("derive", d["note"])
        self.assertEqual(d["day"], "2099-01-01")


if __name__ == "__main__":
    unittest.main(verbosity=2)
