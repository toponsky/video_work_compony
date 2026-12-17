#!/usr/bin/env python3
"""字幕断行统一模块（2026-12-17，审查部 subs FAIL 后；**所有片共用这一处**）。

规则（审查部/CFO 口径）：
 · 不拆 ASCII/英文名/数字/单位（`check_spec`、`0.939`、`2,000`）
 · 不拆词（按标点断句优先）；不出现孤立标点行；行首不出现标点
 · 单行 ≤ maxlen（默认 18 字，1080 宽 50px 安全）；**单屏 ≤ maxlines（默认 3）行**
 · 超过 maxlines → **拆成多个 event（按字数分时）**，不是硬压
 · `<d>`（TTS 锚点）不上屏；脚注 `[N]` 可选保留（由调用方决定 strip_cite）
用法：
  from subs_wrap import build_events
  for (a, b, lines) in build_events(line, start, end):  # (秒,秒,["行1","行2"])
      ...
"""
import re
PUNCT = "，。；：？！、"
PROT = re.compile(r"<d>|\[[0-9]+\]|[A-Za-z][A-Za-z0-9_\.\+\-/]*|[0-9]+(?:\.[0-9]+)?%?")


def _tokens(tx):
    out = []
    i = 0
    while i < len(tx):
        m = PROT.match(tx, i)
        if m:
            out.append(m.group(0)); i = m.end()
        else:
            out.append(tx[i]); i += 1
    return out


def _clauses(tx):
    res, cur = [], ""
    for tk in _tokens(tx):
        cur += tk
        if tk in PUNCT:
            res.append(cur); cur = ""
    if cur:
        res.append(cur)
    out = []
    for c in res:
        if out and all(ch in PUNCT for ch in c):
            out[-1] += c
        else:
            out.append(c)
    return out


def pack(text, maxlen=18, strip_d=True, strip_cite=False):
    """返回行列表（≤ maxlen 的 pack；调用方决定如何分 event）。"""
    tx = (text or "").strip()
    if strip_d:
        tx = tx.replace("<d>", "")
    if strip_cite:
        tx = re.sub(r"\[[0-9]+\]", "", tx)
    lines, cur = [], ""
    for c in _clauses(tx):
        pieces = [c]
        if len(c) > maxlen:
            pieces, cur2 = [], ""
            for tk in _tokens(c):
                if len(cur2) + len(tk) > maxlen:
                    pieces.append(cur2); cur2 = tk
                else:
                    cur2 += tk
            if cur2:
                pieces.append(cur2)
        for p in pieces:
            if len(cur) + len(p) <= maxlen:
                cur += p
            else:
                if cur:
                    lines.append(cur)
                cur = p
    if cur:
        lines.append(cur)
    clean = []
    for l in lines:
        l = l.strip()
        if not l:
            continue
        if all(ch in PUNCT for ch in l):
            if clean:
                clean[-1] += l
            continue
        clean.append(l)
    out = []
    for l in clean:
        if out and l[0] in PUNCT:
            out[-1] += l[0]; l = l[1:]
            if not l:
                continue
        out.append(l)
    return out


def build_events(text, start, end, maxlen=18, maxlines=3, strip_d=True, strip_cite=False):
    """把一句（shot 的 line）→ [(a, b, [lines...])]，超过 maxlines 就按字数分时拆多个 event。"""
    lines = pack(text, maxlen, strip_d=strip_d, strip_cite=strip_cite)
    if not lines:
        return []
    chunks = [lines[i:i + maxlines] for i in range(0, len(lines), maxlines)]
    total = sum(len("".join(c)) for c in chunks) or 1
    t = float(start); ev = []
    for c in chunks:
        w = len("".join(c)) / total
        ev.append((t, t + w * (float(end) - float(start)), c))
        t += w * (float(end) - float(start))
    return ev
