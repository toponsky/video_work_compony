#!/usr/bin/env python3
"""字幕断行机检（审查部 2026-12-16 提请 a；长口播/YouTube 专项 QC 必跑）。

用法：python3 scripts/ass_lint.py <file.ass> [--json]
检查（FAIL）：
 1. 单屏 >3 行
 2. 行首是标点（，。；：？！、）
 3. 整行只有标点
 4. 上屏含 `<d>`（TTS 锚点泄漏）
 5. 拆 ASCII token（行尾 ASCII/数字 且 下一行行首 ASCII/数字）
 6. 行 > 19 字（1080 宽 50px 容不下 → 溢框风险）
WARN：非标点处断行（可能拆词：中文无空格，只能提示人工看）
追加（2026-12-17 审查部 subs_lint 提案）：拆数字+单位 / 拆日期 / 孤立短行 / `[N]` 脚注上屏 / 音符 / >6s 多句
退出码：0 无 FAIL / 1 有 FAIL
"""
import argparse
import json
import re
import sys

PUNCT = "，。；：？！、"
ASCII_END = re.compile(r"[A-Za-z0-9_\.%]$")
ASCII_START = re.compile(r"^[A-Za-z0-9_\.%]")
MAXLEN = 19
MAXLINES = 3


_opts = None


def check(path):
    fails, warns = [], []
    n = 0
    for raw in open(path, encoding="utf-8", errors="ignore"):
        if not raw.startswith("Dialogue:"):
            continue
        n += 1
        body = raw.rstrip("\n")
        # Text 字段是最后一个逗号段（可能本身含逗号）→ 取 ",,0,0,0,," 之后
        # 2026-12-16 执行会话：原正则少算一个空字段（Effect），把 Text 前面的逗号吃进文本 → 行宽多算 1 字（lf2 「AI写作…[1]，」被误判 20 字）。改 5 个字段。
        # 2026-12-16 执行会话：原正则写死 "Default"（Style 名）→ wrapfilm 用 Style=S 时匹配失败，把整行当文本（假 FAIL）。
        # 改：按 Dialogue 格式取第 10 段（Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text）。
        parts = body[len("Dialogue:"):].split(",", 9)
        txt = parts[9] if len(parts) == 10 else body
        if "<d>" in txt:
            fails.append((n, "TTS_ANCHOR_LEAK", txt[:60]))
        lines = [x for x in txt.split("\\N")]
        if len(lines) > MAXLINES:
            fails.append((n, f"{len(lines)}LINES", txt[:80]))
        # 2026-12-17 审查部 subs_lint 追加
        if re.search(r"\[[0-9]+\]", txt):
            # 脚注口径按线不同：新闻字幕/图表允许 [N]；**长口播/pilot 审查部明确「[N] 不上屏」**
            # → 默认 warn；长口播/pilot 送审时以 --no-cite 视为 FAIL
            (fails if getattr(_opts, "no_cite", False) else warns).append((n, "FOOTNOTE_ON_SCREEN", txt[:60]))
        if re.search(r"[♪♫♬]", txt):
            fails.append((n, "MUSIC_NOTE_ON_SCREEN", txt[:40]))
        for i, ln in enumerate(lines):
            if ln.strip() and len(ln.strip()) <= 3 and not any(c in PUNCT for c in ln):
                fails.append((n, "ISOLATED_SHORT_LINE", ln[:20]))
            if i + 1 < len(lines):
                _a = ln.strip(); _b = (lines[i + 1] or "").strip()
                # 拆数字+单位 / 拆日期（行尾数字，下一行开头单位/日期词）
                if _a and _a[-1].isdigit() and _b and re.match(r"^(万|亿|美元|欧元|秒|分钟|年|月|日|%|％|元|欧|个|条|倍)", _b):
                    fails.append((n, "SPLIT_NUMBER_UNIT", f"{_a[-8:]} | {_b[:8]}"))
                if _a and _b and (_a[-1] in "年月日" and re.match(r"^[0-9]", _b)):
                    fails.append((n, "SPLIT_DATE", f"{_a[-8:]} | {_b[:8]}"))
        # >6s 且 多句（含 ≥2 个句末标点）
        try:
            _m = re.match(r"Dialogue:\s*\d+,(\d+):(\d+):(\d+\.\d+),(\d+):(\d+):(\d+\.\d+),", body)
            if _m:
                _st = int(_m.group(1))*3600 + int(_m.group(2))*60 + float(_m.group(3))
                _en = int(_m.group(4))*3600 + int(_m.group(5))*60 + float(_m.group(6))
                if (_en - _st) > 6.0 and len(re.findall(r"[。！？]", txt)) >= 2:
                    (fails if getattr(_opts, "strict", False) else warns).append(
                        (n, "LONG_EVENT_MULTISENTENCE", f"{_en-_st:.1f}s 多句"))
        except Exception:
            pass
        for i, ln in enumerate(lines):
            if ln and ln[0] in PUNCT:
                fails.append((n, "PUNCT_START", ln[:40]))
            if ln.strip() and all(c in PUNCT for c in ln.strip()):
                fails.append((n, "PUNCT_ONLY", txt[:40]))
            if len(ln) > MAXLEN:
                fails.append((n, f"LINE_{len(ln)}CHARS", ln[:40]))
            if i + 1 < len(lines):
                if ASCII_END.search(ln) and ASCII_START.search(lines[i + 1] or " "):
                    fails.append((n, "SPLIT_ASCII_OR_NUMBER", f"{ln[-12:]} | {lines[i+1][:12]}"))
                if ln and ln[-1] not in PUNCT and lines[i + 1] and lines[i + 1][0] not in PUNCT:
                    warns.append((n, "BREAK_NOT_AT_PUNCT", f"{ln[-8:]} | {lines[i+1][:8]}"))
    return n, fails, warns


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ass")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="长口播/pilot 严口径：>6s 多句也 FAIL")
    ap.add_argument("--no-cite", action="store_true", dest="no_cite",
                    help="长口播/pilot 口径：字幕里出现 [N] 脚注 → FAIL（新闻线不要用）")
    a = ap.parse_args()
    global _opts
    _opts = a
    n, fails, warns = check(a.ass)
    if a.json:
        print(json.dumps({"file": a.ass, "events": n, "fails": fails, "warns": warns}, ensure_ascii=False))
    else:
        print(f"ASS_LINT {a.ass}｜events={n}｜fails={len(fails)}｜warns={len(warns)}")
        for e in fails[:20]:
            print("  FAIL", e)
        for e in warns[:8]:
            print("  warn", e)
        print("ASS_LINT_OK" if not fails else "ASS_LINT_FAIL")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
