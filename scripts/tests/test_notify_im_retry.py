#!/usr/bin/env python3
"""notify_im.py 启动窗口重试回归测试（2026-12-18 飞书 404 误报修复）。

不起真实 DSH，用本机 mock HTTP 服务器模拟 dsh-im 投递接口：
  - DSH 启动窗口内（进程 age<300s）404 → 重试到成功
  - 一直 404 → 到 --wait 截止后失败
  - 非启动窗口（老进程）→ 只做快速重试，不拖 120s
  - 422 target-rejected 永久错误 → 不重试
  - 一个目标成功、一个永久失败 → 返回 False（alert.py 会兜底）
  - 老进程 503 bot-not-connected（飞书长连接重连窗口）→ 延长重试并成功 / 到延长上限才失败
    （2026-12-18 10:19 事故：8s 快速重试没等到重连，误报「飞书通道失效」）
运行：python3 scripts/tests/test_notify_im_retry.py
"""
import contextlib
import importlib.util
import io
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IM = str(REPO / "scripts" / "notify_im.py")

spec = importlib.util.spec_from_file_location("notify_im", IM)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

S = {"n": 0, "fail_first": 2, "permanent": None, "by_target": None,
     "reconnect_first": 0, "reconnect_forever": False, "always_502": None}


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        S["n"] += 1
        n = S["n"]
        length = int(self.headers.get("Content-Length") or 0)
        req = json.loads(self.rfile.read(length) or b"{}")
        tgt = req.get("targetId")
        if S["reconnect_forever"] or n <= S["reconnect_first"]:
            body = json.dumps({"error": {"code": "bot-not-connected",
                                         "message": "bot-not-connected", "details": {}}}).encode()
            self.send_response(503)
        elif S["always_502"] and tgt in S["always_502"]:
            body = json.dumps({"error": {"code": "delivery-failed",
                                         "message": "delivery-failed", "details": {}}}).encode()
            self.send_response(502)
        elif S["by_target"] and tgt in S["by_target"]:
            body = json.dumps({"error": {"code": S["by_target"][tgt],
                                         "message": S["by_target"][tgt], "details": {}}}).encode()
            self.send_response(422)
        elif S["permanent"]:
            body = json.dumps({"error": {"code": S["permanent"],
                                         "message": S["permanent"], "details": {}}}).encode()
            self.send_response(422)
        elif n <= S["fail_first"]:
            body = json.dumps({"error": {"code": "unknown-bot",
                                         "message": "unknown-bot", "details": {}}}).encode()
            self.send_response(404)
        else:
            body = b'{"sent":true}'
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


srv = HTTPServer(("127.0.0.1", 0), H)
port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
m.load = lambda: (f"http://127.0.0.1:{port}", [("bot_x", "tgt_a"), ("bot_x", "tgt_b")], "test")

# 1) 启动窗口内：先 404 后成功 → 重试成功，两个目标都送达
m.dsh_age_sec = lambda: 25
S.update(n=0, fail_first=2, permanent=None, by_target=None)
tt = time.time()
ok = m.send("test1", "body", wait=10, interval=0.15)
assert ok is True, "expected retry success"
assert S["n"] == 4, f"expected 4 posts, got {S['n']}"
print("PASS 1: warm retry success posts=%d dt=%.2fs" % (S["n"], time.time() - tt))

# 2) 启动窗口内一直 404 → 到 wait 截止，返回 False
S.update(n=0, fail_first=10**6, permanent=None, by_target=None)
tt = time.time()
ok = m.send("test2", "body", wait=0.7, interval=0.2)
dt = time.time() - tt
assert ok is False
assert 0.5 <= dt <= 2.0, dt
print("PASS 2: warm deadline fail dt=%.2fs posts=%d" % (dt, S["n"]))

# 3) 非启动窗口（老进程）→ 快速失败，不按 120s 重试
m.dsh_age_sec = lambda: 5000
m.QUICK_RETRY_SEC = 0.5
S.update(n=0, fail_first=10**6, permanent=None, by_target=None)
tt = time.time()
ok = m.send("test3", "body", wait=120, interval=0.2)
dt = time.time() - tt
assert ok is False and dt < 2.0, (ok, dt)
print("PASS 3: old process quick fail dt=%.2fs posts=%d" % (dt, S["n"]))

# 4) 永久错误（422 target-rejected）不重试
m.dsh_age_sec = lambda: 25
S.update(n=0, fail_first=0, permanent="target-rejected", by_target=None)
tt = time.time()
ok = m.send("test4", "body", wait=10, interval=0.2)
dt = time.time() - tt
assert ok is False and dt < 1.0 and S["n"] == 2, (ok, dt, S["n"])
print("PASS 4: permanent error no retry posts=%d" % S["n"])

# 5) 一个目标成功、一个永久失败 → 返回 False（alert.py 应兜底）
S.update(n=0, fail_first=0, permanent=None, by_target={"tgt_b": "target-rejected"})
ok = m.send("test5", "body", wait=1, interval=0.1)
assert ok is False, "all targets must succeed for ok=True"
print("PASS 5: partial failure -> False posts=%d" % S["n"])

# 6) 老进程 503 bot-not-connected：飞书长连接重连窗口内延长重试 → 第 3 轮连上，成功
#    QUICK_RETRY_SEC=0.05 远小于第 2 轮到达时间（~0.15s），只有延长到 RECONNECT_RETRY_SEC 才能成功。
m.dsh_age_sec = lambda: 5000
m.QUICK_RETRY_SEC = 0.05
m.BOT_RECONNECT_RETRY_SEC = 3.0
S.update(n=0, fail_first=0, permanent=None, by_target=None,
         reconnect_first=4, reconnect_forever=False)
tt = time.time()
ok = m.send("test6", "body", wait=120, interval=0.15)
dt = time.time() - tt
assert ok is True, "expected bot-not-connected retry success"
assert S["n"] == 6, f"expected 6 posts (3 rounds x 2 targets), got {S['n']}"
assert dt < 2.0, dt
print("PASS 6: bot-not-connected reconnect retry success posts=%d dt=%.2fs" % (S["n"], dt))

# 7) 老进程 503 bot-not-connected 一直不恢复 → 到延长上限才失败（不能 8s 就误报）
m.QUICK_RETRY_SEC = 0.1
m.BOT_RECONNECT_RETRY_SEC = 0.6
S.update(n=0, fail_first=0, permanent=None, by_target=None,
         reconnect_first=0, reconnect_forever=True)
tt = time.time()
ok = m.send("test7", "body", wait=120, interval=0.15)
dt = time.time() - tt
assert ok is False
assert 0.5 <= dt <= 2.5, dt
assert S["n"] >= 4, S["n"]
print("PASS 7: bot-not-connected extended deadline fail dt=%.2fs posts=%d" % (dt, S["n"]))

# 8) 老进程 404（非 bot-not-connected）→ 仍只做 8s 快速重试，不被 bot 扩展拖慢
m.QUICK_RETRY_SEC = 0.4
m.BOT_RECONNECT_RETRY_SEC = 5.0
S.update(n=0, fail_first=10**6, permanent=None, by_target=None,
         reconnect_first=0, reconnect_forever=False)
tt = time.time()
ok = m.send("test8", "body", wait=120, interval=0.15)
dt = time.time() - tt
assert ok is False and dt < 1.5, (ok, dt)
print("PASS 8: old-process 404 still quick-fails dt=%.2fs posts=%d" % (dt, S["n"]))

# 9) 飞书主通道成功、2 个邮箱目标 502（Gmail 日限额）→ 仍返回 True（邮箱次通道失败不拖累告警）
m.dsh_age_sec = lambda: 5000
m.QUICK_RETRY_SEC = 0.3
S.update(n=0, fail_first=0, permanent=None, by_target=None,
         reconnect_first=0, reconnect_forever=False,
         always_502={"tgt_e1", "tgt_e2"})
m.load = lambda: (f"http://127.0.0.1:{port}",
                  [("bot_f", "tgt_f"), ("email_e", "tgt_e1"), ("email_e", "tgt_e2")], "test")
tt = time.time()
ok = m.send("test9-default", "body", wait=0.5, interval=0.1)
dt = time.time() - tt
assert ok is False, "without --feishu-ok-suffices, legacy all-targets semantics must hold"
print("PASS 9a: default all-targets -> False dt=%.2fs posts=%d" % (dt, S["n"]))
tt = time.time()
ok = m.send("test9", "body", wait=0.5, interval=0.1, feishu_ok_suffices=True)
dt = time.time() - tt
assert ok is True, "feishu delivered; email target failures must not fail the notification"
assert dt < 2.0, dt
print("PASS 9b: feishu ok + email targets 502 + flag -> True dt=%.2fs posts=%d" % (dt, S["n"]))

# 10) 飞书主通道失败、邮箱次通道成功 → 仍返回 False（真飞书故障不能被邮箱成功掩盖）
S.update(n=0, fail_first=0, permanent=None, by_target={"tgt_f": "target-rejected"},
         reconnect_first=0, reconnect_forever=False, always_502=None)
ok = m.send("test10", "body", wait=0.5, interval=0.1)
assert ok is False, "primary (feishu) failure must return False even if email targets succeed"
print("PASS 10: feishu fail + email ok -> False posts=%d" % S["n"])

srv.shutdown()
print("ALL NOTIFY_IM TESTS PASSED")
