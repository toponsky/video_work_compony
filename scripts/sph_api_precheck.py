#!/usr/bin/env python3
"""视频号 API 预核（只读，不上传、不发）：复用 publish_sph_api 的会话 + helper_upload_params，
确认 authKey/uin 可取 → 证明 API 直发路径可用（与浏览器 preflight 组成「双路预核」）。

用法：python3 scripts/sph_api_precheck.py [--profile "Profile 2"]
退出码：0=OK｜2=登录类（300342/LOGIN_REQUIRED/NO_SESSION）｜1=其他/ego 抖动（SESSION_FAIL 等）
注意：会临时开一个 ego space（`sph-apipre-*`），结束**只清自己的前缀**（2026-12-18 事故：
旧版 `--close --keep sph-login-qr` 会全量关 agent space，把并发在飞的 `dy-pub-*` 发布空间一起关掉
→ CC dy 08:33:05「Task space does not exist」；precheck 绝不能动别人的 space）。
"""
import argparse, importlib.util, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="Profile 2")
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("psa", os.path.join(ROOT, "scripts", "publish_sph_api.py"))
    psa = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(psa)
    rc = 1
    try:
        cookies, finder = psa.get_session("sph-apipre-" + a.profile.replace(" ", ""), profile=a.profile)
        authkey, uin, ft, pft = psa.get_upload_auth(cookies, finder)
        print(f"API_OK authKey=yes uin={uin} videoFileType={ft} pictureFileType={pft} finder={finder[:28]}")
        rc = 0
    except Exception as e:
        msg = str(e)[:300].replace("\n", " ")
        print("API_FAIL " + msg)
        if any(k in msg for k in ("300342", "LOGIN_REQUIRED", "NO_SESSION", "AUTH_FAIL 300333", "AUTH_FAIL 300334")):
            rc = 2
        else:
            rc = 1
    finally:
        try:
            # 2026-12-18：只清本脚本开的前缀；全量 --close 曾把在飞的 dy-pub-* 发布空间关掉
            subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "ego_spaces.py"),
                            "--close", "--prefix", "sph-apipre-",
                            "--keep", "sph-login-qr"], capture_output=True, text=True, timeout=180)
        except Exception:
            pass
    sys.exit(rc)


if __name__ == "__main__":
    main()
