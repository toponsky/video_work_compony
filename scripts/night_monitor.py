#!/usr/bin/env python3
"""夜间健康检查：发现问题写告警文件，并能发邮件就发邮件。
用法：python3 scripts/night_monitor.py [--email]
"""
import argparse, datetime, glob, json, os, subprocess, urllib.request

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PI="http://192.168.178.132:8080"

def http_ok(url):
    try:
        urllib.request.urlopen(url,timeout=8); return True
    except Exception: return False

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--email",action="store_true"); a=ap.parse_args()
    issues=[]
    # 1) 中台
    try:
        body=urllib.request.urlopen(PI+"/api/health-custom",timeout=8).read().decode()
        if not body.startswith("{"): issues.append("中台自定义路由失效（返回非 JSON）")
    except Exception as e:
        issues.append(f"中台不可访问：{str(e)[:60]}")
    # 2) 夜间批处理
    log="/tmp/night_b14_b15.log"
    if os.path.exists(log):
        txt=open(log,encoding="utf-8",errors="ignore").read()
        if "ALL DONE" not in txt: issues.append("夜间批处理未完成（无 ALL DONE）")
        if "NO FINAL" in txt: issues.append("夜间批处理有 NO FINAL（某条没出片）")
        if "BUILD FAILED" in txt: issues.append("夜间批处理构建失败")
    # 3) b14/b15 成片
    for slug in ("day17-b14-drama","day17-b15-drama"):
        if not os.path.exists(os.path.join(ROOT,"content","output",slug,"final.mp4")):
            issues.append(f"{slug} 没有 final.mp4")
    # 4) 磁盘
    try:
        du=subprocess.run(["ssh","-o","BatchMode=yes","pi5@192.168.178.132","df -h / | tail -1"],capture_output=True,text=True,timeout=30).stdout
        pct=int(du.split()[4].rstrip("%"))
        if pct>=85: issues.append(f"Pi 磁盘使用 {pct}%")
    except Exception: pass
    # 5) 渲染进程
    try:
        n=len(subprocess.run(["bash","-c","ps aux | grep '[h]3_drama4' | wc -l"],capture_output=True,text=True).stdout.strip())
    except Exception: n=0

    ts=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    line=f"[{ts}] issues={len(issues)} " + ("; ".join(issues) if issues else "OK")
    print(line)
    open(os.path.join(ROOT,"state","alerts.log"),"a",encoding="utf-8").write(line+"\n")

    if issues and a.email:
        r=subprocess.run(["python3",os.path.join(ROOT,"scripts","notify_email.py"),
            "--subject","【视频翻拍公司】夜间异常","--body","\n".join(issues)],capture_output=True,text=True)
        print("email:", (r.stdout or r.stderr).strip()[:120])

if __name__=="__main__": main()
