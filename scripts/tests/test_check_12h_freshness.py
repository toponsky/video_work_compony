#!/usr/bin/env python3
"""P-16 回归测试：check_12h 数据过期门禁（2026-12-19）。

背景：修前 check_12h 的过期门禁用全局 `data_age_h()`（读已停更的本地
`video-stats/data/channels.json`，mtime 12-18 16:32），导致 12-19 01:48 判点把
已算出的「正常/异常」覆盖为「未核（采集数据过期 9.3h）」；而 Pi item.updated_at
是 fresh 的（01:47）。修法（开发部 0417a5d + 624eade）：
  ① 逐条用 item.updated_at 判新鲜，只有缺 updated_at 才回退全局 data_age_h；
  ② 无法核新鲜度（缺 updated_at 且 data_age 取不到）→ fail-closed 未核；
  ③ 异常按最终 verdict 记账（未核/不可判定不计异常）。
本测试锁住：fresh + 旧 legacy 文件 → 正常/异常；过期 → 未核；缺 updated_at 且
data_age 取不到 → 未核；真 0 播放 → 异常；未核不误计异常。
"""
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check_12h  # noqa: E402

NOW = datetime.datetime.now(datetime.timezone.utc)


def _iso(hours_ago):
    return (NOW - datetime.timedelta(hours=hours_ago)).isoformat()


def _item(slug, ptype, hours_ago, views, cr=0.25, av=12.0, updated_hours_ago=0.1, updated=True):
    it = {
        "slug": slug, "title": f"测试条目 {slug}", "type": ptype,
        "published_at": _iso(hours_ago), "views": views,
        "completion_rate": cr, "avg_view_s": av,
        "likes": 1, "comments": 0, "shares": 0,
    }
    if updated:
        it["updated_at"] = _iso(updated_hours_ago)
    return it


def _company(items, runs):
    """按路径路由 get()：/api/company → items；/api/runs* → runs。"""
    def fake_get(path):
        if path.startswith("/api/company"):
            return {"items": items}
        if path.startswith("/api/runs"):
            return {"items": runs}
        raise AssertionError("unexpected path " + path)
    return fake_get


def _runs(ages_hours):
    return [{"platform_id": "channels", "run_at": _iso(a)} for a in ages_hours]


BASE = [
    _item("base-a", "c19", 75, 300),
    _item("base-b", "c20", 51, 350),
    _item("base-c", "c21", 27, 400),
]


class Check12hFreshnessTest(unittest.TestCase):
    def setUp(self):
        # 旧 legacy channels.json（已停更）：mtime/updated_at 都很旧；新逻辑不应再拿它当门禁。
        fd, self.legacy = tempfile.mkstemp(suffix=".json", prefix="legacy-channels-")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"updated_at": _iso(9.3)}, f)
        self._old = check_12h.DATA_JSON
        check_12h.DATA_JSON = self.legacy
        os.utime(self.legacy, (NOW.timestamp() - 9.3 * 3600, NOW.timestamp() - 9.3 * 3600))

    def tearDown(self):
        check_12h.DATA_JSON = self._old
        try:
            os.remove(self.legacy)
        except OSError:
            pass

    def _run(self, items, runs, slugs="target"):
        buf = io.StringIO()
        argv = ["check_12h.py", "--slugs", slugs, "--dry"]
        with mock.patch.object(check_12h, "get", side_effect=_company(items, runs)), \
             mock.patch.object(check_12h, "snap_status", return_value=("OK", "snap=OK")), \
             mock.patch.object(sys, "argv", argv), \
             contextlib.redirect_stdout(buf):
            rc = check_12h.main()
        return rc, buf.getvalue()

    def test_fresh_item_with_old_legacy_file_is_judged_normal(self):
        """fresh item（updated 0.1h 前）+ 旧 legacy 文件 → 正常（不是未核）。"""
        target = _item("target", "c22", 13, 340, updated_hours_ago=0.1)
        rc, out = self._run(BASE + [target], _runs([0.1]))
        self.assertEqual(rc, 0)
        self.assertIn("→ 正常", out)
        self.assertNotIn("未核", out)
        self.assertIn("data_ok=true", out)
        self.assertIn("异常 0 条", out)

    def test_fresh_item_low_views_is_judged_abnormal(self):
        """fresh item + 旧 legacy 文件 → 异常（低播放）仍判异常，不被旧文件覆盖为未核。"""
        target = _item("target", "c22", 13, 100, updated_hours_ago=0.1)
        rc, out = self._run(BASE + [target], _runs([0.1]))
        self.assertEqual(rc, 0)
        self.assertIn("→ 异常: 低播放", out)
        self.assertNotIn("未核", out)
        self.assertIn("data_ok=true", out)
        self.assertIn("异常 1 条", out)

    def test_stale_item_is_unverified_and_not_counted_abnormal(self):
        """item.updated_at 5h 前（过期）→ 未核；即使播放低也不计入异常。"""
        target = _item("target", "c22", 13, 100, updated_hours_ago=5.0)
        rc, out = self._run(BASE + [target], _runs([5.0]))
        self.assertEqual(rc, 0)
        self.assertIn("未核（数据过期 5.0h", out)
        self.assertIn("data_ok=false", out)
        self.assertIn("异常 0 条", out)

    def test_missing_updated_at_and_no_data_age_fails_closed(self):
        """缺 item.updated_at 且 data_age 取不到 → 未核（无法核新鲜度），不放行。"""
        items = []
        for it in BASE:
            it = dict(it)
            it.pop("updated_at", None)
            items.append(it)
        target = _item("target", "c22", 13, 340, updated=False)
        rc, out = self._run(items + [target], [])
        self.assertEqual(rc, 0)
        self.assertIn("未核（无法核新鲜度", out)
        self.assertIn("data_ok=false", out)
        self.assertIn("异常 0 条", out)

    def test_fresh_item_missing_updated_at_falls_back_to_global_age(self):
        """缺 item.updated_at 但全局 data_age 是 fresh（Pi runs 0.1h）→ 回退全局 age，可判正常。"""
        items = []
        for it in BASE:
            it = dict(it)
            it.pop("updated_at", None)
            items.append(it)
        target = _item("target", "c22", 13, 340, updated=False)
        rc, out = self._run(items + [target], _runs([0.1]))
        self.assertEqual(rc, 0)
        self.assertIn("→ 正常", out)
        self.assertNotIn("未核", out)
        self.assertIn("data_ok=true", out)

    def test_true_zero_views_is_abnormal(self):
        """已采到且=0 的真 0 播放 → 异常（不是未核）。"""
        target = _item("target", "c22", 13, 0, cr=0.0, av=0.0, updated_hours_ago=0.1)
        rc, out = self._run(BASE + [target], _runs([0.1]))
        self.assertEqual(rc, 0)
        self.assertIn("异常: 真 0 播放", out)
        self.assertNotIn("未核", out)
        self.assertIn("异常 1 条", out)


if __name__ == "__main__":
    unittest.main()
