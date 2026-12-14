#!/usr/bin/env python3
"""采集（带重试 + 登录失效邮件告警）。
登录问题：重试 2 次（间隔 90s），仍失败则发邮件（前缀【视频翻拍公司】）并退出码 2。
用法：python3 scripts/collect_retry.py [--days 7] [--no-email]
"""
import argparse, json, os, subprocess, sys, time

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from login_expected import in_expected_down as _in_login_expected_down  # D-20261214-43 计划内登录失效窗口
PREFIX="【视频翻拍公司】"

def run(cmd, timeout=1800):
    r=subprocess.run(cmd, shell=isinstance(cmd,str), capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "")+(r.stderr or "")

def send_mail(subject, body):
    try:
        subprocess.run([sys.executable, os.path.join(ROOT,"scripts","alert.py"),
                        "--subject", PREFIX+subject, "--body", body], timeout=120)
        print("邮件已发")
    except Exception as e:
        print("邮件失败:", str(e)[:100])

def cleanup_ego():
    try:
        r=subprocess.run([sys.executable, os.path.join(ROOT,"scripts","ego_cleanup.py")],
                         capture_output=True, text=True, timeout=180)
        print("ego 清理:", (r.stdout or r.stderr).strip()[:120])
    except Exception as e:
        print("ego 清理失败:", str(e)[:80])

def classify(rc, out):
    """把失败分成三类，别让「登录失效」这顶帽子盖住所有错误。
    login=真登录失效；prompt=ego 权限弹窗接管了空间；error=其它脚本/网络/页面错误。"""
    if "NO_SESSION" in out or "AUTH_FAIL" in out: return "login"
    if "EGO_PROMPT" in out or "permission prompt" in out: return "prompt"
    if rc != 0: return "error"
    return "ok"

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--days",type=int,default=7)
    ap.add_argument("--no-email",action="store_true"); a=ap.parse_args()
    attempts=3
    last=""; kind="error"
    for i in range(1,attempts+1):
        print(f"=== 第 {i}/{attempts} 次采集", flush=True)
        rc,out=run([sys.executable, os.path.join(ROOT,"scripts","sph_stats_api.py"),
                    "--days",str(a.days),"--curves"])
        print(out[-400:], flush=True)
        kind = classify(rc, out)
        if kind == "ok":
            for cmd in ([sys.executable, os.path.join(ROOT,"scripts","import_sph_api.py")],
                        [sys.executable, os.path.join(ROOT,"scripts","sync_company.py")],
                        [sys.executable, os.path.join(ROOT,"scripts","daily_cost.py")]):
                r2,o2=run(cmd); print(o2[-200:], flush=True)
            # 2026-12-14 复查修正：平台条数 vs 中台条数 对账（只告警，不改数）
            # 旧版拿「近 N 天平台条数」减「中台全量 published」，每天必然差出窗口外老片
            # （12-14 05:10「平台 28 / 中台 64 / 差 -36」即此，见 state/audit/2026-12-14-sph-gap-36.md）。
            # 现改为同窗口逐条（scripts/sph_gap_check.py）：只在 重复发布 / 中台漏登 / 平台多出未登记 时告警。
            try:
                _gap = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sph_gap_check.py"),
                                       "--stats", "/tmp/sph_stats.json"],
                                      capture_output=True, text=True, timeout=180)
                _gout = ((_gap.stdout or "") + (_gap.stderr or "")).strip()
                print(_gout[-1200:], flush=True)
                if _gap.returncode == 2:
                    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                                    "--level", "normal", "--title", "视频号与中台条数不一致",
                                    "--body", _gout + "\n\n说明：两侧已按同一窗口逐条对账。DUP=平台重复发布（中台无登记）；"
                                              "MISSING=中台有、平台无（真漏登/被删）；UNKNOWN=平台多出且非重复（先确认是否本账号内容）。\n"
                                              "明细可重跑：python3 scripts/sph_gap_check.py --stats /tmp/sph_stats.json"],
                                   capture_output=True, text=True, timeout=120)
                elif _gap.returncode != 0:
                    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "alert.py"),
                                    "--level", "normal", "--title", "视频号与中台条数对账失败（未核）",
                                    "--body", _gout[-1000:] + "\n对账脚本没跑通 = 今天条数口径「未核」，不等于一致。"],
                                   capture_output=True, text=True, timeout=120)
            except Exception as e:
                print(f"SPH_GAP_CHECK_FAIL {str(e)[:80]}", flush=True)
            print("OK")
            cleanup_ego()
            return 0
        last=out[-300:]
        if i<attempts: time.sleep(90)
    cleanup_ego()
    # 三次都失败 → 按真实原因发邮件（登录 / 权限弹窗 / 其它错误）
    print(f"COLLECT_FAILED kind={kind} after retries")
    if not a.no_email:
        if kind=="login":
            # D-20261214-43：计划内登录失效窗口内不重复告警（页面已关、无码可扫；07:00 再出码+飞书）
            _quiet, _why = _in_login_expected_down("sph")
            if _quiet:
                print("QUIET_WINDOW 计划内登录失效窗口 → 不发告警：" + _why)
            else:
                send_mail("视频号登录失效，采集停止",
                          "自动采集重试 3 次均失败（原因：登录态失效）。\n\n最后一次输出：\n"+last+
                          "\n\n处理：打开 ego lite（Profile 2 视频翻拍公司）扫码登录，然后重跑：\n"
                          "python3 scripts/collect_retry.py")
        elif kind=="prompt":
            send_mail("视频号采集被权限弹窗挡住，采集停止",
                      "自动采集重试 3 次均失败（原因：ego lite 里有浏览器权限弹窗，不是登录失效，不用扫码）。\n\n"
                      "最后一次输出：\n"+last+
                      "\n\n处理：在 ego lite 窗口里点掉那个权限弹窗（允许/拒绝都行，点掉就释放控制权），然后重跑：\n"
                      "python3 scripts/collect_retry.py")
        else:
            send_mail("视频号采集脚本报错（非登录问题），采集停止",
                      "自动采集重试 3 次均失败（原因不是登录失效，不要扫码）。\n\n"
                      "最后一次输出：\n"+last+
                      "\n\n处理：先看日志定位报错，再重跑：\n"
                      "python3 scripts/collect_retry.py")
    return 2 if kind=="login" else 1

if __name__=="__main__": sys.exit(main())
