#!/usr/bin/env python3
"""安全同步 qc.json：目标已有 human_checked（已签）→ 拒绝覆盖（防 2026-12-22 17:07 签后 cp 覆盖事故）。

用法：python3 scripts/qc_safe_cp.py <src_qc.json> <dst_qc.json> [--force]
退出码：0 已复制 / 2 拒绝（dst 已签）/ 3 参数/读失败
"""
import json, os, shutil, sys


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    if len(args) != 2:
        print("usage: qc_safe_cp.py <src> <dst> [--force]"); return 3
    src, dst = args
    if not os.path.exists(src):
        print("SRC_MISSING", src); return 3
    if os.path.exists(dst):
        try:
            d = json.load(open(dst, encoding="utf-8"))
        except Exception as e:
            print("DST_UNREADABLE", str(e)[:100]); return 3
        h = d.get("human_checked")
        if h and not force:
            print("REFUSE: dst 已签（human_checked by=%s at=%s）→ 签后禁止覆盖/同步；如确实要改请审查部重签。--force 才能压。"
                  % (h.get("by"), h.get("at")))
            return 2
    shutil.copy2(src, dst)
    print("COPIED", src, "->", dst)
    return 0


if __name__ == "__main__":
    sys.exit(main())
