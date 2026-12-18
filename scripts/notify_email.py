#!/usr/bin/env python3
"""发邮件通知（用 DSH 已配置的 Gmail 集成）。
用法：python3 scripts/notify_email.py --subject "..." --body "..." [--to addr]
密码来源：环境变量 DSH_EMAIL_PASSWORD_... → macOS keychain
"""
import argparse, json, os, smtplib, ssl, subprocess
from email.mime.text import MIMEText

CFG=os.path.expanduser("~/.dsh/integrations/dsh-email/config.json")

def _from_credentials(ref):
    """从 ~/.dsh/.credentials.yaml 的 refs 里取密钥。"""
    p=os.path.expanduser("~/.dsh/.credentials.yaml")
    if not os.path.exists(p): return None
    try:
        import yaml
        d=yaml.safe_load(open(p)) or {}
        return (d.get("refs") or {}).get(ref)
    except Exception:
        # 没有 pyyaml 就手写解析（文件是简单 YAML）
        cur=None
        for line in open(p,encoding="utf-8"):
            st=line.strip()
            if st.startswith("refs:"): cur="refs"; continue
            if cur=="refs" and st.startswith(ref+":"):
                return st.split(":",1)[1].strip().strip("'\"")
            if st and not line.startswith(" "): cur=None
        return None

def _secret_pw(ref):
    """credentials.yaml 里的值可能是 {"address","password"} 的 JSON 串。"""
    v=_from_credentials(ref)
    if not v: return None
    if isinstance(v,str) and v.startswith("{"):
        try: return json.loads(v).get("password")
        except Exception: return None
    return v

def creds():
    d=json.load(open(CFG)); b=d["bots"][0]
    user=b["username"]; ref=b.get("tokenRef")
    pw=os.environ.get(ref) or _secret_pw(ref)
    if not pw:
        try:
            pw=subprocess.check_output(["security","find-generic-password","-s",ref,"-w"],text=True).strip()
        except Exception:
            pw=None
    return b["smtpHost"], int(b.get("smtpPort") or 465), user, pw

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--subject",required=True)
    ap.add_argument("--body",required=True); ap.add_argument("--to",default="yimingliu0216@gmail.com")
    a=ap.parse_args()
    host,port,user,pw=creds()
    if not pw: raise SystemExit("找不到邮箱密码（env/keychain）")
    msg=MIMEText(a.body,"plain","utf-8"); msg["Subject"]=a.subject
    msg["From"]=user; msg["To"]=a.to
    # 2026-12-18 告警回路修复：系统通知邮件加 Auto-Submitted，dsh-im 邮件通道会忽略
    # 这类邮件，不再把每封告警当成用户来信新建 DSH 会话（10:45 重启风暴期间 66 条告警
    # → 66 封兜底邮件 → 132 个重复会话，放大内存/负载）。人仍照常收到；人手动回复
    # 的邮件不带此头，不受影响。见 state/audit/2026-12-18-email-alert-session-storm.md
    msg["Auto-Submitted"]="auto-generated"
    msg["X-Auto-Response-Suppress"]="All"
    ctx=ssl._create_unverified_context()
    errs=[]
    for mode,(h,p) in (("ssl465",(host,465)),("starttls587",(host,587))):
        try:
            if mode=="ssl465":
                s=smtplib.SMTP_SSL(h,p,context=ctx,timeout=30)
            else:
                s=smtplib.SMTP(h,p,timeout=30); s.starttls(context=ctx)
            s.login(user,pw); s.sendmail(user,[a.to],msg.as_string()); s.quit()
            print("sent ->",a.to,"via",mode); return
        except Exception as e:
            errs.append(f"{mode}: {str(e)[:80]}")
    raise SystemExit("发送失败 " + " | ".join(errs))

if __name__=="__main__": main()
