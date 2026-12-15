#!/usr/bin/env python3
"""小红书标题 20 字口径 + 自动适配（2026-12-15 实测，D-20261215-xx）。

实测口径（creator.rednote.com 发布页，2026-12-15 08:39–08:46）：
- 计数按 UTF-16 码元：中文/全角标点/emoji(2) 记 1；ASCII（英文/数字/空格/半角标点）记 0.5；向上取整。
  「abcde」→3；「🐰」→2；「你家一年烧多少气？中位数 7,438 度，十年最低」→22。
- 上限 20（含）：20/20 计数为灰色可发；21/20 起变红。
- 超限时点「发布」只弹 toast「标题最多输入20字哦~」，不提交；旧发布器误报 PUBLISH_CLICK_FAILED
  （2026-12-15 08:31 / 08:36 两次失败，08:37:58 用 16/20 的短题发出）。

用法：
  from xhs_title import units, fit_title
  print(units("..."), fit_title("..."))
  直接运行：python3 scripts/xhs_title.py  # 跑内置自测
"""
from __future__ import annotations

import math
import re

LIMIT = 20
# 可安全去掉的尾部标点（缩短后不改变句意）
_TRAIL = "，,；;。.！!？?：:、 "
# 分句标点（保留在句尾）
_PUNCT_RE = re.compile(r"[^，,；;。.！!？?：:]+[，,；;。.！!？?：:]?")


def units(title: str) -> int:
    """小红书标题计数：ASCII 0.5、其余 1（emoji 按 UTF-16 两个码元 = 2），向上取整。"""
    total = 0.0
    for ch in str(title or ""):
        total += 0.5 if ord(ch) < 128 else (2.0 if ord(ch) > 0xFFFF else 1.0)
    return math.ceil(total)


def fits(title: str, limit: int = LIMIT) -> bool:
    return units(title) <= limit


def _strip_trailing(s: str) -> str:
    return s.strip().rstrip(_TRAIL).strip()


def _compact(s: str) -> str:
    """去空格 + 去数字千分位逗号（信息零损失）。"""
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    return re.sub(r"\s+", "", s)


def _clauses(s: str) -> list[str]:
    """按句读标点分句（标点留在句尾）；数字里的 . 与 , 不当作分句点。"""
    protected = re.sub(r"(?<=\d)\.(?=\d)", "\u0001", s)
    protected = re.sub(r"(?<=\d),(?=\d)", "\u0002", protected)
    parts = [p.replace("\u0001", ".").replace("\u0002", ",")
             for p in _PUNCT_RE.findall(protected) if p.strip()]
    return parts


def fit_title(title: str, limit: int = LIMIT) -> str:
    """返回计数 ≤limit 的标题；已合规原样返回（仅去首尾空白）。

    顺序（信息损失从小到大）：
      1) 去空格/千分位逗号；
      2) 按标点从尾部丢整句，保留语义完整的前缀（含丢句后去空格）；
      3) 逐字截断，不把数字串（如 7,438）切成两半，去掉尾部悬空标点。
    """
    t = (title or "").strip()
    if units(t) <= limit:
        return t

    # 1) 只去排版字符（空格、千分位逗号）
    cand = _strip_trailing(_compact(t))
    if cand and units(cand) <= limit:
        return cand

    # 2) 按标点丢尾部整句（在去空格的紧凑题上做，能多留内容）
    compact = _compact(t)
    parts = _clauses(compact)
    for n in range(len(parts) - 1, 0, -1):
        cand = _strip_trailing("".join(parts[:n]))
        if cand and units(cand) <= limit:
            return cand

    # 3) 逐字截断（从原题开始，尽量保留可读性）
    out = ""
    for ch in t:
        if units(out + ch) > limit:
            break
        out += ch
    # 截断点落在数字串中间 → 退回到数字串开头（不产生「7,4」这类残数；
    # 若数字在截断点前已完整，如「7438 度」的 7438，则保留）
    if out and len(out) < len(t) and re.search(r"[\d.,]$", out) and re.match(r"[\d.,]", t[len(out)]):
        out = re.sub(r"[\d.,]+$", "", out)
    out = _strip_trailing(out)
    if out:
        return out
    # 极端兜底：全 ASCII 标题按字符数截断
    return _strip_trailing(t[:limit]) or t[:limit]


def _selftest() -> None:
    # 口径（全部来自 2026-12-15 实测读数）
    assert units("abcde") == 3
    assert units("abcdefghij") == 5
    assert units("中文字") == 3
    assert units("一二三四五六七八九十一二三四五六七八九十") == 20
    assert units("一二三四五六七八九十一二三四五六七八九十一") == 21
    assert units("🐰") == 2
    assert units("🐰🐰🐰🐰🐰") == 10
    assert units("你家一年烧多少气？中位数 7,438 度，十年最低") == 22
    assert units("你家一年烧多少气？中位数7,438度") == 16
    assert units("你家一年烧多少气？中位数7438度，十年最低") == 20

    # 适配
    long_title = "你家一年烧多少气？中位数 7,438 度，十年最低"
    fit = fit_title(long_title)
    assert units(fit) <= LIMIT, (fit, units(fit))
    assert fit == "你家一年烧多少气？中位数7438度，十年最低", fit  # 零信息损失（仅去排版字符）

    short = "白鞋洗完别暴晒"
    assert fit_title(short) == short

    # 超长带标点：丢尾部整句
    t2 = "爱尔兰中央统计局公布最新数据，家庭用气量创十年新低，中位数七千四百三十八度"
    f2 = fit_title(t2)
    assert units(f2) <= LIMIT, (f2, units(f2))
    assert f2.startswith("爱尔兰中央统计局公布最新数据"), f2

    # 无标点超长：截断
    t3 = "一二三四五六七八九十一二三四五六七八九十一二三四五"
    f3 = fit_title(t3)
    assert units(f3) <= LIMIT and len(f3) == 20, (f3, units(f3))

    # 不拆数字：截断点落在 7,438 中间时退回
    t4 = "一二三四五六七八九十一二三四五六七八九 7,438 度"
    f4 = fit_title(t4)
    assert units(f4) <= LIMIT and not re.search(r"\d[\d,]*$", f4), (f4, units(f4))
    assert "7,438" not in f4 or f4.endswith("7,438"), f4

    # 已合规标题不得改动（只去首尾空白）
    for t in ("你家一年烧多少气？中位数7,438度", "入籍 5 改 8：什么时候算、你在不在里面", "我一蹦就够妖娆吧"):
        assert fit_title(t) == t.strip(), t
    print("xhs_title selftest: ALL PASS")


if __name__ == "__main__":
    _selftest()
