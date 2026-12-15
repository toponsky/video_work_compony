#!/usr/bin/env python3
"""纯本地单元测试：scripts/sph_delete_post.py 的护栏与审计逻辑。

不启动 ego、不访问网络、不删除任何线上内容；所有审计日志写入临时目录。
运行：python3 scripts/test_sph_delete_post.py -v
"""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sph_delete_post as mod  # noqa: E402

NOW = datetime(2026, 12, 15, 22, 0, 0, tzinfo=timezone.utc)
PREFIX = "水壶底结了白垢"
TARGET_ID = "export/UzFfBgAAxMeTbD85Sgv-kszT4DCaRVfv23ufNThsw3snfZde1A"
CANON_ID = "export/UzFfBgAAxMeTZFsmSQv-kszT4DCaSu9X9up8Ok1qIBosC1zNuw"


def fake_dry_result(**over):
    base = {
        "finder": "finder-x",
        "list": {"pages": 2, "totalCount": 88, "fetched": 88, "truncated": False, "err": None},
        "beforeCount": 88,
        "beforeTop": [{"objectId": CANON_ID, "createTime": 1797150889, "short": "水壶底那层白"}],
        "targetCreateTimeMatches": 1,
        "samePrefixCount": 2,
        "samePrefixObjectIds": [CANON_ID, TARGET_ID],
        "target": {"objectId": TARGET_ID, "createTime": 1797150893,
                   "short": "水壶底那层白", "descHead": "水壶底结了白垢，不是脏"},
        "samePrefixWindowCount": 2,
        "samePrefixWindowObjectIds": [CANON_ID, TARGET_ID],
        "dry": True,
        "planned": {"objectId": TARGET_ID, "createTime": 1797150893, "short": "水壶底那层白"},
    }
    base.update(over)
    return base


def fake_live_success(**over):
    base = fake_dry_result(
        dry=False,
        delete={"http": 201, "errCode": 0, "errMsg": "request successful"},
        afterCount=87,
        afterHasTarget=False,
        afterTargetCount=0,
        afterSamePrefixWindowCount=1,
        afterList={"pages": 2, "totalCount": 87, "fetched": 87,
                   "truncated": False, "err": None},
        afterTop=[{"objectId": CANON_ID, "createTime": 1797150889, "short": "水壶底那层白"}],
    )
    base.pop("planned", None)
    base.update(over)
    return base


def fake_proc(result):
    return subprocess.CompletedProcess(
        ["ego-browser", "nodejs"], 0,
        stdout="DEL:" + json.dumps(result, ensure_ascii=False) + "\n", stderr="")


def base_argv(audit_dir, *extra):
    return ["--create-time", "1797150893", "--desc-prefix", PREFIX,
            "--reason", "12-13 水壶重复条测试", "--operator", "tester",
            "--audit-dir", str(audit_dir), *extra]


def audit_lines(audit_dir):
    lines = []
    for p in sorted(Path(audit_dir).glob("sph-delete-*.log")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                lines.append(json.loads(line))
    return lines


class ArgGuardTests(unittest.TestCase):
    def test_missing_reason_rejected_without_audit(self):
        with tempfile.TemporaryDirectory() as td:
            argv = ["--create-time", "1797150893", "--desc-prefix", PREFIX,
                    "--audit-dir", td]
            err = redirect_stderr(io.StringIO())
            out = redirect_stdout(io.StringIO())
            with err, out:
                rc = mod.main(argv)
            self.assertEqual(rc, 2)
            self.assertEqual(audit_lines(td), [])

    def test_blank_reason_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            argv = ["--create-time", "1797150893", "--desc-prefix", PREFIX,
                    "--reason", "   ", "--audit-dir", td]
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                rc = mod.main(argv)
            self.assertEqual(rc, 2)
            self.assertEqual(audit_lines(td), [])

    def test_missing_desc_prefix_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            argv = ["--create-time", "1797150893", "--reason", "test", "--audit-dir", td]
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                rc = mod.main(argv)
            self.assertEqual(rc, 2)
            self.assertEqual(audit_lines(td), [])

    def test_validate_invocation(self):
        ap = mod.build_parser()
        self.assertEqual(mod.validate_invocation(ap.parse_args(
            ["--create-time", "1", "--reason", "r", "--desc-prefix", "p"])), None)
        self.assertEqual(mod.validate_invocation(ap.parse_args(
            ["--create-time", "1", "--desc-prefix", "p"])), "REASON_REQUIRED")
        self.assertEqual(mod.validate_invocation(ap.parse_args(
            ["--create-time", "1", "--reason", "r"])), "DESC_PREFIX_REQUIRED")


class ConfirmGateTests(unittest.TestCase):
    def test_yes_without_confirm_id_aborts_before_ego(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(mod.subprocess, "run",
                                   side_effect=AssertionError("ego must not launch")) as run:
                with redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td, "--yes"))
            self.assertEqual(rc, 2)
            self.assertEqual(run.call_count, 0)
            lines = audit_lines(td)
            self.assertEqual(len(lines), 1)
            self.assertEqual(lines[0]["aborted"], "CONFIRM_OBJECT_ID_REQUIRED")
            self.assertFalse(lines[0]["dry"])
            self.assertEqual(lines[0]["result"], "aborted")

    def test_confirm_matches(self):
        self.assertTrue(mod.confirm_matches(TARGET_ID, TARGET_ID))
        self.assertFalse(mod.confirm_matches("export/wrong", TARGET_ID))
        self.assertFalse(mod.confirm_matches("", TARGET_ID))
        self.assertFalse(mod.confirm_matches(None, None))

    def test_wrong_confirm_id_aborts_without_delete(self):
        """mock ego 返回：JS 没拦截时 Python 兜底也必须 CONFIRM_MISMATCH、不认可删除。"""
        with tempfile.TemporaryDirectory() as td:
            fake = fake_dry_result(dry=False)
            fake.pop("planned", None)
            with mock.patch.object(mod.subprocess, "run", return_value=fake_proc(fake)):
                with redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td, "--yes", "--confirm-object-id", "export/WRONG"))
            self.assertEqual(rc, 2)
            lines = audit_lines(td)
            self.assertEqual(len(lines), 1)
            self.assertEqual(lines[0]["aborted"], "CONFIRM_MISMATCH")
            self.assertEqual(lines[0]["result"], "aborted")
            self.assertIsNone(lines[0]["delete"])


class RateLimitTests(unittest.TestCase):
    def _success(self, prefix, minutes_ago, **over):
        ev = {
            "ts_utc": mod.iso_utc(NOW - timedelta(minutes=minutes_ago)),
            "ts_epoch": int((NOW - timedelta(minutes=minutes_ago)).timestamp()),
            "desc_prefix": prefix, "dry": False, "aborted": None,
            "delete": {"errCode": 0},
        }
        ev.update(over)
        return ev

    def test_only_recent_live_successes_count(self):
        events = [
            self._success(PREFIX, 10),
            self._success(PREFIX, 60),
            self._success(PREFIX, 10, dry=True),                      # dry 不计
            self._success(PREFIX, 10, aborted="CONFIRM_MISMATCH"),    # 中止不计
            self._success(PREFIX, 10, delete={"errCode": -1}),        # 失败不计
            self._success("其他前缀", 10),                             # 前缀不同不计
            self._success(PREFIX, 60 * 25),                           # 超 24h 不计
        ]
        n = mod.count_recent_live_deletes(events, PREFIX, NOW.timestamp())
        self.assertEqual(n, 2)

    def test_rate_limit_blocks_before_ego(self):
        with tempfile.TemporaryDirectory() as td:
            path = mod.audit_log_path(td, NOW)
            with open(path, "w", encoding="utf-8") as f:
                for m in (10, 70):
                    f.write(json.dumps(self._success(PREFIX, m), ensure_ascii=False) + "\n")
            before = len(audit_lines(td))
            with mock.patch.object(mod.subprocess, "run",
                                   side_effect=AssertionError("ego must not launch")) as run:
                with redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td))
            self.assertEqual(rc, 2)
            self.assertEqual(run.call_count, 0)
            lines = audit_lines(td)
            self.assertEqual(len(lines), before + 1)
            self.assertEqual(lines[-1]["aborted"], "RATE_LIMITED")
            self.assertTrue(lines[-1]["dry"])
            self.assertEqual(lines[-1]["prior_live_deletes_24h"], 2)

    def test_two_live_deletes_then_third_blocked(self):
        """审计日志驱动的 24h 频率闸：成功删 2 条后第 3 次不启动 ego。"""
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(mod.subprocess, "run", return_value=fake_proc(fake_live_success())):
                for _ in range(2):
                    with redirect_stdout(io.StringIO()), \
                            redirect_stderr(io.StringIO()):
                        rc = mod.main(base_argv(td, "--yes", "--confirm-object-id", TARGET_ID))
                    self.assertEqual(rc, 0)
            self.assertEqual(len(audit_lines(td)), 2)
            with mock.patch.object(mod.subprocess, "run",
                                   side_effect=AssertionError("ego must not launch")) as run:
                with redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td, "--yes", "--confirm-object-id", TARGET_ID))
            self.assertEqual(rc, 2)
            self.assertEqual(run.call_count, 0)
            self.assertEqual(audit_lines(td)[-1]["aborted"], "RATE_LIMITED")


class AuditAndResultTests(unittest.TestCase):
    def test_audit_log_path_uses_utc_date(self):
        p = mod.audit_log_path("/tmp/x", datetime(2026, 12, 15, 23, 59, tzinfo=timezone.utc))
        self.assertEqual(p.name, "sph-delete-20261215.log")

    def test_dry_run_writes_one_complete_line(self):
        with tempfile.TemporaryDirectory() as td:
            out_buf = io.StringIO()
            with mock.patch.object(mod.subprocess, "run",
                                   return_value=fake_proc(fake_dry_result())):
                with redirect_stdout(out_buf), redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td))
                out_text = out_buf.getvalue()
            self.assertEqual(rc, 0)
            lines = audit_lines(td)
            self.assertEqual(len(lines), 1)
            ev = lines[0]
            for key in ("ts_utc", "operator", "session", "reason", "create_time",
                        "object_id", "dry", "result", "aborted", "desc_prefix",
                        "before_count", "same_prefix_count", "same_prefix_window_count"):
                self.assertIn(key, ev)
            self.assertTrue(ev["dry"])
            self.assertEqual(ev["result"], "dry_run")
            self.assertIsNone(ev["aborted"])
            self.assertEqual(ev["object_id"], TARGET_ID)
            self.assertEqual(ev["same_prefix_count"], 2)
            self.assertEqual(ev["same_prefix_window_count"], 2)
            self.assertEqual(ev["before_count"], 88)
            self.assertEqual(ev["operator"], "tester")
            self.assertTrue(ev["ts_utc"].endswith("Z"))
            self.assertIn(TARGET_ID, out_text)

    def test_aborted_result_logged_once(self):
        with tempfile.TemporaryDirectory() as td:
            fake = fake_dry_result(aborted="NOT_A_DUPLICATE",
                                   targetCreateTimeMatches=1,
                                   samePrefixWindowCount=1)
            fake.pop("dry", None)
            fake.pop("planned", None)
            with mock.patch.object(mod.subprocess, "run", return_value=fake_proc(fake)):
                with redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td))
            self.assertEqual(rc, 2)
            lines = audit_lines(td)
            self.assertEqual(len(lines), 1)
            self.assertEqual(lines[0]["aborted"], "NOT_A_DUPLICATE")
            self.assertEqual(lines[0]["result"], "aborted")

    def test_live_success_result_logged(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(mod.subprocess, "run",
                                   return_value=fake_proc(fake_live_success())):
                with redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td, "--yes", "--confirm-object-id", TARGET_ID))
            self.assertEqual(rc, 0)
            ev = audit_lines(td)[0]
            self.assertFalse(ev["dry"])
            self.assertEqual(ev["result"], "deleted")
            self.assertIsNone(ev["aborted"])
            self.assertEqual(ev["after_count"], 87)
            self.assertFalse(ev["after_has_target"])
            self.assertEqual(ev["delete"]["errCode"], 0)

    def test_live_delete_after_list_error_is_not_success(self):
        with tempfile.TemporaryDirectory() as td:
            fake = fake_live_success(
                afterCount=None, afterHasTarget=None, afterTargetCount=None,
                afterSamePrefixWindowCount=None,
                afterList={"pages": 1, "totalCount": None, "fetched": 0,
                           "truncated": False, "err": {"errCode": -1, "errMsg": "boom"}})
            with mock.patch.object(mod.subprocess, "run", return_value=fake_proc(fake)):
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td, "--yes", "--confirm-object-id", TARGET_ID))
            self.assertEqual(rc, 2)
            ev = audit_lines(td)[0]
            self.assertEqual(ev["result"], "delete_unverified")
            self.assertEqual(ev["aborted"], "AFTER_VERIFY_FAILED")

    def test_live_delete_verify_failure_aborts(self):
        with tempfile.TemporaryDirectory() as td:
            fake = fake_live_success(afterHasTarget=True, afterTargetCount=1)
            with mock.patch.object(mod.subprocess, "run", return_value=fake_proc(fake)):
                with redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()):
                    rc = mod.main(base_argv(td, "--yes", "--confirm-object-id", TARGET_ID))
            self.assertEqual(rc, 2)
            ev = audit_lines(td)[0]
            self.assertEqual(ev["result"], "delete_unverified")
            self.assertEqual(ev["aborted"], "AFTER_VERIFY_FAILED")


class JsStaticGuardTests(unittest.TestCase):
    def test_pagination_not_limited_to_latest_10(self):
        js = mod.JS_TMPL
        self.assertIn("pageSize: cfg.pageSize", js)
        self.assertIn("currentPage: pg", js)
        self.assertNotIn("pageSize: 10", js)
        self.assertIn("dupWindowSeconds", js)
        self.assertIn("continueFlag", js)
        self.assertIn("totalCount", js)

    def test_confirm_and_duplicate_guards_precede_delete(self):
        js = mod.JS_TMPL
        idx_confirm = js.index("CONFIRM_MISMATCH")
        idx_dup = js.index("NOT_A_DUPLICATE")
        idx_dry = js.index("if (cfg.dry)")
        idx_delete = js.index('call("post_delete"')
        self.assertLess(idx_confirm, idx_delete)
        self.assertLess(idx_dup, idx_delete)
        self.assertLess(idx_dry, idx_delete)
        # post_delete payload 保持 {objectId: target.objectId}，且只调用一次
        self.assertEqual(js.count('call("post_delete"'), 1)
        self.assertIn('call("post_delete", { objectId: target.objectId })', js)

    def test_guard_codes_and_space_cleanup(self):
        js = mod.JS_TMPL
        for code in ("TARGET_CREATE_TIME_NOT_FOUND", "AMBIGUOUS_TARGET",
                     "DESC_PREFIX_MISMATCH", "NOT_A_DUPLICATE", "CONFIRM_MISMATCH"):
            self.assertIn(code, js)
        self.assertIn("completeTaskSpace(task.id ?? task.taskId ?? SPACE, { keep: false })", js)
        # 接口路径不变
        self.assertIn('/micro/content/cgi-bin/mmfinderassistant-bin/post/', js)
        self.assertIn('call("post_list"', js)


if __name__ == "__main__":
    unittest.main()
