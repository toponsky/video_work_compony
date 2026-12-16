#!/usr/bin/env python3
"""字幕断行（2026-12-16 审查部 P0）：不拆词/数字/英文/脚注、不拆 <d>、不孤立标点、单屏 ≤3 行、断在标点/语义。
用法：from subs_wrap import wrap_events; wrap_events(text, start, end, maxlen=17, maxlines=3) -> [(start,end,[lines])]
"""
import re
PUNCT = "，。；：？！、…—"
def atoms_of(text):
    text = text.replace("<d>", "").strip()
    toks = re.findall(r"\[\d+\]|[0-9]+(?:\.[0-9]+)?%?[0-9,\.]*|\d+(?:,\d{3})+|[A-Za-z][A-Za-z0-9_\.]*|.", text)
    return toks
def chunks_of(text):
    """按标点切块；标点并入前块；脚注 [n] 并入前块。"""
    toks = atoms_of(text)
    out, cur = [], ""
    for t in toks:
        if re.fullmatch(r"\[\d+\]", t):
            cur += t; continue
        if t in PUNCT or t in "”」』）)":
            cur += t; out.append(cur); cur = ""; continue
        if t in "“「『（(":
            cur += t; continue
        cur += t
    if cur: out.append(cur)
    # 去掉空/纯标点块（并入前块）
    res = []
    for c in out:
        if not c.strip(): continue
        if re.fullmatch(r"[\s%s]+" % re.escape(PUNCT), c) and res:
            res[-1] += c
        else:
            res.append(c)
    return res
def split_long(chunk, maxlen):
    """chunk 超过 maxlen 时，仅在「字符/数字/英文词」边界切（不在数字/英文词内部）。"""
    parts = []
    toks = atoms_of(chunk)
    cur = ""
    for t in toks:
        if len(cur) + len(t) > maxlen and cur:
            parts.append(cur); cur = t
        else:
            cur += t
    if cur: parts.append(cur)
    # 纯标点/纯脚注块并入前块（禁止孤立标点行 / 行首 [n]）
    merged = []
    for x in parts:
        if merged and re.fullmatch(r"[\s\[0-9\]]*[%s]?[\s]*" % re.escape(PUNCT), x):
            merged[-1] += x
        else:
            merged.append(x)
    return merged
def wrap_lines(text, maxlen=17, maxlines=3):
    chunks = chunks_of(text)
    units = []
    for c in chunks:
        if len(c) <= maxlen: units.append(c)
        else: units.extend(split_long(c, maxlen))
    lines, cur = [], ""
    for u in units:
        if (u[:1] in PUNCT or u[:1] in ")]」』）" or u.startswith("[")) and cur:
            cur += u; continue
        if len(cur) + len(u) <= maxlen: cur += u
        else:
            if cur: lines.append(cur)
            cur = u
    if cur: lines.append(cur)
    if len(lines) <= maxlines: return [lines]
    # 超过 maxlines：按行拆成多个事件（每组 ≤maxlines 行）
    return [lines[i:i+maxlines] for i in range(0, len(lines), maxlines)]
def wrap_events(text, start, end, maxlen=17, maxlines=3):
    groups = wrap_lines(text, maxlen, maxlines)
    if len(groups) == 1: return [(start, end, groups[0])]
    total = sum(len("".join(g)) for g in groups) or 1
    out, t = [], start
    for g in groups:
        n = sum(len(x) for x in g)
        e = t + (end - start) * n / total
        out.append((t, e, g)); t = e
    out[-1] = (out[-1][0], end, out[-1][2])
    return out
if __name__ == "__main__":
    for tx in ["我们给生成系统加装check_spec硬闸做强制拦截。它能拦住参数遗漏和锚点缺失等问题。",
               "我们的坑库已经记下52条真实事故[1]，全是从这种地方踩出来的。",
               "这个实验里唯一变量就是加锚点，其他条件都没动。"]:
        print(wrap_events(tx, 0, 5))

def _units(s):
    u = 0.0
    for t in atoms_of(s):
        if re.fullmatch(r"[A-Za-z][A-Za-z0-9_\.]*", t): u += 0.55 * len(t)
        elif re.fullmatch(r"\[\d+\]", t): u += 0.55 * len(t)
        elif re.fullmatch(r"[0-9]+(?:\.[0-9]+)?%?.*", t): u += 0.55 * len(t)
        else: u += 1.0
    return u

def wrap_events_semantic(text, start, end, maxlines=3, base_fs=50, avail_px=960):
    """整块（按标点）成行，不拆词/数字/英文/[n]；超过 maxlines 行 → 拆事件；长行自动缩字号。"""
    lines = chunks_of(text)
    groups = [lines[i:i+maxlines] for i in range(0, len(lines), maxlines)]
    total = sum(len("".join(g)) for g in groups) or 1
    out, t = [], start
    for g in groups:
        n = sum(len(x) for x in g)
        e = t + (end - start) * n / total
        mu = max(_units(x) for x in g) or 1.0
        fs = int(min(base_fs, max(34, int(avail_px / mu) - 2)))
        out.append((t, e, g, fs)); t = e
    out[-1] = (out[-1][0], end, out[-1][2], out[-1][3])
    return out
