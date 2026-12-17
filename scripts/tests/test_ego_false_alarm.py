#!/usr/bin/env python3
"""2026-12-17 CFO 要求的口说无凭验证：
 ① ego 无判定 → preflight exit 3 + EGO_ERR，且**不出现 300342**
 ② 真 300342 → exit 2 + 扫码文案
 ③ API_OK 的 ego 误判告警文本**不含「扫码」**（且不含 300342）
 ④ 真登录失效告警文本含「请扫码」
用法：python3 scripts/tests/test_ego_false_alarm.py
"""
import importlib.util, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _fake_ego(out_line):
    d = tempfile.mkdtemp(prefix="fakeego_")
    p = os.path.join(d, "ego-browser")
    open(p, "w", encoding="utf-8").write(
        "#!/bin/sh\ncat >/dev/null\necho '" + out_line + "'\n")
    os.chmod(p, 0o755)
    return d


def run_preflight(fake_dir):
    env = dict(os.environ); env["PATH"] = fake_dir + ":" + env["PATH"]
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "preflight_sph.py")],
                       capture_output=True, text=True, env=env, timeout=120)
    return r


def main():
    fails = []
    # ① ego 无判定（SESSION_FAIL）
    d = _fake_ego("SESSION_FAIL :15) at async createTaskSpaceResolution")
    r = run_preflight(d)
    out = (r.stdout or "") + (r.stderr or "")
    if r.returncode != 3: fails.append(f"① expect exit3 got {r.returncode}")
    if "EGO_ERR" not in out: fails.append("① no EGO_ERR marker")
    if "300342" in out: fails.append("① 300342 leaked on ego failure")
    # ② 真 300342
    d2 = _fake_ego('PREFLIGHT:{"err":300342,"finder":"","hasList":false}')
    r2 = run_preflight(d2)
    out2 = (r2.stdout or "") + (r2.stderr or "")
    if r2.returncode != 2: fails.append(f"② expect exit2 got {r2.returncode}")
    if "扫码" not in out2 or "LOGIN_REQUIRED" not in out2: fails.append("② no login/scan text")
    # ③④ 告警文本
    spec = importlib.util.spec_from_file_location("dp", os.path.join(ROOT, "scripts", "daily_publish.py"))
    dp = importlib.util.module_from_spec(spec); spec.loader.exec_module(dp)
    s3, b3 = dp._degrade_alert_text(4, "20261216-c24-quilt-3shot", ["Profile 2"], True)
    if "扫码" in (s3 + b3) or "300342" in (s3 + b3): fails.append("③ ego alert text contains 扫码/300342")
    if "API_OK" not in b3: fails.append("③ ego alert lacks API_OK evidence")
    # ⑤⑥ API 直发重试（桩）：成功 → True（不降级）；失败 → False（才降级）
    fake_ok = os.path.join(tempfile.mkdtemp(prefix="fakeapi_ok_"), "api.py")
    open(fake_ok, "w", encoding="utf-8").write("import sys;print('{\"ok\": true}');sys.exit(0)\n")
    fake_bad = os.path.join(tempfile.mkdtemp(prefix="fakeapi_bad_"), "api.py")
    open(fake_bad, "w", encoding="utf-8").write("import sys;print('SESSION_FAIL');sys.exit(1)\n")
    _it = {"slug": "20261216-c24-quilt-3shot", "file": "x.mp4", "title": "t", "desc": "d", "short": "s"}
    _q = {"profile": "Profile 2", "day": "2026-12-17"}
    os.environ["EGO_RETRY_TRIES"] = "1"; os.environ["EGO_RETRY_WAIT"] = "0"
    os.environ["PUBLISH_SPH_API_BIN"] = fake_ok
    ok1, _ = dp._ego_api_retry(_it, _q, "q.json", ROOT)
    if not ok1: fails.append("⑤ API stub ok but retry returned False")
    os.environ["PUBLISH_SPH_API_BIN"] = fake_bad
    ok2, _ = dp._ego_api_retry(_it, _q, "q.json", ROOT)
    if ok2: fails.append("⑥ API stub fail but retry returned True")
    del os.environ["PUBLISH_SPH_API_BIN"]; del os.environ["EGO_RETRY_TRIES"]; del os.environ["EGO_RETRY_WAIT"]
    s4, b4 = dp._degrade_alert_text(4, "x", ["Profile 2"], False)
    if "请扫码" not in b4: fails.append("④ real-login alert lacks 请扫码")
    if "300342" in (s3 + b3): fails.append("⑤ ego alert leaks 300342")
    # ⑦ 代码路径顺序：API 重试恢复/失败日志 必须出现在降级打印之前（成功即 return → 不写 partial）
    src = open(os.path.join(ROOT, "scripts", "daily_publish.py"), encoding="utf-8").read()
    i_rec = src.find("EGO_FALSE_ALARM_RECOVERED"); i_deg = src.find("SPH_SKIPPED")
    i_fail = src.find("API_RETRY_FAIL_ALL")
    if not (0 < i_rec < i_deg and 0 < i_fail < i_deg): fails.append("⑦ retry/recover not before degrade in source")
    # ⑧ views_12h 三态（按 rc）
    import importlib.util as _iu
    _sp = _iu.spec_from_file_location("vs", os.path.join(ROOT, "scripts", "views_12h_snapshot.py"))
    vs = _iu.module_from_spec(_sp); _sp.loader.exec_module(vs)
    if vs.sph_state_from_rc(0)[0] is not True: fails.append("⑧ rc0 should be OK")
    if vs.sph_state_from_rc(2) != (False, "sph 300342"): fails.append("⑧ rc2 should be 未核 sph 300342")
    if vs.sph_state_from_rc(3) != (False, "ego 不可用"): fails.append("⑧ rc3 should be 未核 ego")
    if vs.sph_state_from_rc(1)[0] is not False: fails.append("⑧ rc1 should be 未核")
    # ⑨ heartbeat 三态 kind
    _sh = _iu.spec_from_file_location("hb", os.path.join(ROOT, "scripts", "heartbeat.py"))
    hb = _iu.module_from_spec(_sh); _sh.loader.exec_module(hb)
    if hb.sph_preflight_kind(0) != "ok": fails.append("⑨ rc0 should be ok")
    if hb.sph_preflight_kind(2) != "login": fails.append("⑨ rc2 should be login")
    if hb.sph_preflight_kind(3) != "ego": fails.append("⑨ rc3 should be ego")
    if hb.sph_preflight_kind(1) != "unknown": fails.append("⑨ rc1 should be unknown")
    if hb.sph_preflight_kind(99, "LOGIN_REQUIRED") != "login": fails.append("⑨ LOGIN_REQUIRED text should be login")
    if hb.sph_preflight_kind(99, "EGO_ERR") != "ego": fails.append("⑨ EGO_ERR text should be ego")
    # ⑩ 旧文本判据已清除 + 新判据在用
    vsrc = open(os.path.join(ROOT, "scripts", "views_12h_snapshot.py"), encoding="utf-8").read()
    hsrc = open(os.path.join(ROOT, "scripts", "heartbeat.py"), encoding="utf-8").read()
    if '"300342" in _o or "ERROR" in _o' in vsrc: fails.append("⑩ old text predicate still in views_12h")
    if "sph_state_from_rc" not in vsrc: fails.append("⑩ views_12h not using rc helper")
    if "sph_preflight_kind" not in hsrc: fails.append("⑩ heartbeat not using kind helper")
    if "login-ego-unknown" not in hsrc: fails.append("⑩ heartbeat lacks ego-unknown alert text")
    dsrc = open(os.path.join(ROOT, "scripts", "daily_publish.py"), encoding="utf-8").read()
    if "ego 重试仍败（API 复检曾 OK" not in dsrc: fails.append("⑩ daily_publish L855 lacks ego-specific text")
    # ⑪ views_12h preflight 抛异常 → 不写 jsonl（fail-closed）
    import tempfile as _tf, shutil as _sh
    _tmp = _tf.mkdtemp(prefix="vsroot_"); os.makedirs(os.path.join(_tmp, "state"), exist_ok=True)
    _old_root = vs.ROOT
    _real_run = subprocess.run
    vs.ROOT = _tmp
    class _Boom:
        returncode = 1
    def _boom(*a, **k): raise RuntimeError("preflight timeout")
    # 模块内 subprocess 是 top-level import；打桩 run
    subprocess.run = _boom
    _argv = sys.argv[:]; sys.argv = ["views_12h_snapshot.py"]
    try:
        vs.main()
    except SystemExit:
        pass
    finally:
        subprocess.run = _real_run; sys.argv = _argv; vs.ROOT = _old_root
    if os.path.exists(os.path.join(_tmp, "state", "views-12h.jsonl")): fails.append("⑪ exception path wrote jsonl (fail-open)")
    _lg = os.path.join(_tmp, "state", "views-12h.log")
    if not (os.path.exists(_lg) and "UNVERIFIED" in open(_lg, encoding="utf-8").read()): fails.append("⑪ no UNVERIFIED log on exception")
    _sh.rmtree(_tmp, ignore_errors=True)
    # ⑫ heartbeat preflight 抛异常 → 不发登录失效/扫码告警，落 ego-unknown
    _tmp2 = _tf.mkdtemp(prefix="hbroot_"); os.makedirs(os.path.join(_tmp2, "state"), exist_ok=True)
    open(os.path.join(_tmp2, "state", "platform-keepalive.log"), "w", encoding="utf-8").write(
        "2026-12-17T18:00:00+00:00 sph AUTH_FAIL exp" + chr(10) + "2026-12-17T18:00:00+00:00 douyin OK" + chr(10))
    _old_state = hb.STATE; hb.STATE = os.path.join(_tmp2, "state")
    alerts = []
    _old_alert = hb.alert; _old_say = hb.say
    hb.alert = lambda k, t, b, q: alerts.append((k, t, b)); hb.say = lambda *a, **k: None
    subprocess.run = _boom
    try:
        hb.check_login(True)
    finally:
        subprocess.run = _real_run; hb.alert = _old_alert; hb.say = _old_say; hb.STATE = _old_state
    _sh.rmtree(_tmp2, ignore_errors=True)
    if any("登录失效" in t or "需扫码" in b for k, t, b in alerts): fails.append("⑫ preflight exception caused login/scan alert")
    if not any(k == "login-ego-unknown" for k, t, b in alerts): fails.append("⑫ no login-ego-unknown alert")
    if fails:
        print("FAIL"); [print(" -", f) for f in fails]; return 1
    print("PASS ①-⑩ + ⑪views_12h异常→SKIP不写jsonl ⑫heartbeat异常→不叫扫码/落ego-unknown")
    return 0


if __name__ == "__main__":
    sys.exit(main())
