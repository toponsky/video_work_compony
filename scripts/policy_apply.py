#!/usr/bin/env python3
"""把 state/policy.yaml 同步成实际硬闸（幂等）。
做的事：
  1. 停用的产线 → 写/删 state/<line>-stop.flag
  2. 禁用 provider → 写 state/<provider>-stop.flag
  3. 生成 state/gates.json（给其他脚本读）
用法：python3 scripts/policy_apply.py [--dry]
"""
import argparse, json, os, sys, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY = os.path.join(ROOT, "state", "policy.yaml")

FLAG_MAP = {"MV": "mv-stop.flag", "60秒连载": "serial-stop.flag", "婆媳": "popo-stop.flag", "搞笑": "comedy-stop.flag"}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    p = yaml.safe_load(open(POLICY, encoding="utf-8"))
    changed = []
    # 1) 产线 flag
    for line, spec in (p.get("lines") or {}).items():
        flag = FLAG_MAP.get(line)
        if not flag: continue
        path = os.path.join(ROOT, "state", flag)
        want = spec.get("status") == "disabled"
        have = os.path.exists(path)
        if want and not have:
            if not a.dry:
                open(path, "w", encoding="utf-8").write(f"{line} 停线中（policy.yaml {p.get('version')}）\n{spec.get('note','')}\n")
            changed.append(f"+ {flag}")
        elif not want and have:
            if not a.dry: os.remove(path)
            changed.append(f"- {flag}")
    # 2) provider flag
    for prov, spec in (p.get("providers") or {}).items():
        if prov == "local_h3": continue
        path = os.path.join(ROOT, "state", f"{prov}-stop.flag")
        want = not spec.get("enabled", True)
        have = os.path.exists(path)
        if want and not have:
            if not a.dry: open(path, "w", encoding="utf-8").write(f"{prov} 停用（policy.yaml {p.get('version')}）\n")
            changed.append(f"+ {prov}-stop.flag")
        elif not want and have:
            if not a.dry: os.remove(path)
            changed.append(f"- {prov}-stop.flag")
    # 3) gates.json
    gates = {
        "version": p.get("version"),
        "disabled_lines": [k for k, v in (p.get("lines") or {}).items() if v.get("status") == "disabled"],
        "active_lines": [k for k, v in (p.get("lines") or {}).items() if v.get("status") == "active"],
        "forbidden_subjects": (p.get("forbidden") or {}).get("subjects", []),
        "forbidden_people": (p.get("forbidden") or {}).get("real_people", []),
        "providers": {k: v.get("enabled", True) for k, v in (p.get("providers") or {}).items()},
        "budget": p.get("budget", {}),
        "production": p.get("production", {}),
        "publish": p.get("publish", {}),
    }
    if not a.dry:
        json.dump(gates, open(os.path.join(ROOT, "state", "gates.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("已同步" if changed else "无需变更", changed or "")
    print("gates.json:", os.path.join("state", "gates.json"), "| 启用产线:", gates["active_lines"])

if __name__ == "__main__":
    main()
