#!/usr/bin/env python3
import subprocess, datetime, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
r=subprocess.run(["python3",os.path.join(ROOT,"scripts","preflight_sph.py")],capture_output=True,text=True,timeout=200)
state = "OK" if r.returncode==0 else ("LOGIN_REQUIRED" if r.returncode==2 else "ERROR")
line=f"{datetime.datetime.now(datetime.timezone.utc).isoformat()} {state} {r.stdout.strip()[:60]}\n"
open(os.path.join(ROOT,"state","login-health.log"),"a",encoding="utf-8").write(line)
print(state)
