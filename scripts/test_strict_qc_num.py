#!/usr/bin/env python3
"""strict_qc 数字归一（测量层修复 A）单测 — 2026-12-22 值班/审查部裁；同 D-20261212-08 先例。
只验「数字形态归一」：中文数字↔阿拉伯 + 千分位；不改阈值、不改语义。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strict_qc as sq

CASES = [
    # (line, heard, expect_sim_min)
    ("到账 4,800。", "到账四千八。", 1.0),
    ("房租 2,200。", "房租2200。", 1.0),
    ("信用卡 1,180。", "信用卡1180", 1.0),
    ("会员 48。", "会员四 十八", 1.0),
    ("通勤三百二、话费八十八。", "通勤三百二,化费八十八。", 0.85),
    ("吃饭 660、杂项 304，剩 0。", "吃饭660 杂项304 胜零", 0.85),
    ("月薪四千八，税后。", "月薪四千 八 税后", 1.0),
    # 非数字不许被放宽（归一后仍对不上）
    ("我不贪心，每天给我一百块就行。", "我一点不贪心", 0.0),  # 归一只动数字，语义错依旧 0.40 <0.45
]
NORM = [("4,800", "4800"), ("四千八", "4800"), ("两千二", "2200"), ("一千一百八", "1180"),
        ("三百二", "320"), ("八十八", "88"), ("四十八", "48"), ("六百六", "660"),
        ("三百零四", "304"), ("剩零", "剩0"), ("四 十八", "48")]

if __name__ == "__main__":
    fails = 0
    for line, heard, mn in CASES:
        r = sq.sim(line, heard)
        ok = r >= mn
        print(("OK  " if ok else "FAIL"), round(r, 3), ">=", mn, "|", line, "|", heard)
        fails += 0 if ok else 1
    for a, b in NORM:
        r = sq.normalize_numerals(a)
        ok = r == b
        print(("OK  " if ok else "FAIL"), a, "->", r, "(want", b + ")")
        fails += 0 if ok else 1
    # digits_ok：中文数字 / 千分位都认
    d1 = sq.digits_ok("到账 4,800。", "到账四千八。")
    d2 = sq.digits_ok("会员 48。", "会员四 十八")
    d3 = sq.digits_ok("吃饭 660、杂项 304，剩 0。", "吃饭660 杂项304 胜零")
    d4 = sq.digits_ok("到账 4,800。", "到账四八百。")  # 仍应 False（数字错）
    for name, (ok, miss), want in [("d1", d1, True), ("d2", d2, True), ("d3", d3, True), ("d4", d4, False)]:
        good = (ok == want)
        print(("OK  " if good else "FAIL"), name, ok, miss)
        fails += 0 if good else 1
    print("NUM_TEST", "PASS" if not fails else f"FAIL({fails})")
    sys.exit(1 if fails else 0)
