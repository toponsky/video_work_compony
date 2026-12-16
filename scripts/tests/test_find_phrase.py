#!/usr/bin/env python3
"""回归：strict_qc._find_phrase 他/她/它 同音归一（B3 v3 / c27 2shot 丢首字）。

跑法：python3 scripts/tests/test_find_phrase.py
"""
import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location("sq", os.path.join(ROOT, "scripts", "strict_qc.py"))
sq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sq)

# B3 v3：台词「她说我知道」 / ASR 写「他说我知道」→ 开头必须是 25.82（不是「说」起 26.14）
w = [[25.82, 26.14, "他说"], [26.14, 26.9, "我知道"], [26.9, 27.5, "了"]]
s, e, r = sq._find_phrase(w, "她说我知道", end_ref=27.5)
assert abs(s - 25.82) < 1e-6, f"B3 丢首字未修：start={s}"

# c27 2shot 先例：台词「它年纪比你大」 / ASR 写「他年纪比你大」→ 23.3
w2 = [[23.3, 23.52, "他"], [23.52, 24.0, "年纪"], [24.0, 24.4, "比你大"]]
s2, e2, r2 = sq._find_phrase(w2, "它年纪比你大", end_ref=24.4)
assert abs(s2 - 23.3) < 1e-6, f"c27 先例失败：start={s2}"

# 代词不同但语义相同时：不动其他判据（阈值 0.60 不变）
w3 = [[1.0, 1.5, "我"], [1.5, 2.0, "说"], [2.0, 2.5, "了"]]
s3, e3, r3 = sq._find_phrase(w3, "我说了", end_ref=2.5)
assert abs(s3 - 1.0) < 1e-6 and abs(e3 - 2.5) < 1e-6

print("TEST_FIND_PHRASE OK (3 cases)")
