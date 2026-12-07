#!/usr/bin/env python3
"""从 Pi 的 /api/pulse 生成「市场对标基线」，供审查员与市场部使用。"""
import json, urllib.request, os, datetime, sys

PI = "http://192.168.178.132:8080"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "reviews")

def get(path):
    with urllib.request.urlopen(PI + path, timeout=20) as r:
        return json.load(r)

def main():
    d = get("/api/pulse")
    today = d.get("date") or datetime.date.today().isoformat()
    an = d.get("analysis") or {}
    br = d.get("brief") or {}
    sm = d.get("summary") or {}
    hl = d.get("health") or {}

    L = [f"# 市场对标基线 {today}", "",
         f"> 来源 pulse（扫描 {sm.get('scanned_at','-')}，{sm.get('totals',{}).get('items','-')} 条 / {sm.get('totals',{}).get('platforms','-')} 平台）", ""]

    L.append("## 1. 时长档位（按赞粉比中位排序）")
    L.append("| 档位 | 样本 n | 赞粉比中位 | 点赞中位 | 我们该学什么 |")
    L.append("|---|---|---|---|---|")
    dur = an.get("duration") or []
    for x in dur:
        n = x.get("n", 0)
        tip = "优先" if x.get("median_ratio", 0) >= 5 and n >= 5 else ("可试" if n >= 5 else "样本不足")
        L.append(f"| {x.get('name')} | {n} | {x.get('median_ratio')} | {x.get('median_likes')} | {tip} |")

    L += ["", "## 2. 粉丝量级（决定我们的期望值）"]
    L.append("| 档位 | 样本 n | 赞粉比中位 |")
    L.append("|---|---|---|")
    for x in an.get("fans") or []:
        L.append(f"| {x.get('name')} | {x.get('n')} | {x.get('median_ratio')} |")

    L += ["", "## 3. 平台差异"]
    L.append("| 平台 | n | 平均赞粉比 | 平均点赞 |")
    L.append("|---|---|---|---|")
    for x in sm.get("per_platform") or []:
        L.append(f"| {x.get('label')} | {x.get('n')} | {x.get('avg_ratio')} | {x.get('avg_likes')} |")

    L += ["", "## 4. 标题规则（来自 brief）"]
    tr = br.get("title_rules") or {}
    L.append(f"- 带话题的爆款占比：{tr.get('hashtag_pct')}%")
    L.append(f"- 标题含数字：{tr.get('digit_pct')}%")
    L.append(f"- 标题是问句：{tr.get('question_pct')}%")
    L.append(f"- 标题平均长度：{tr.get('avg_len')} 字")
    L.append(f"- **建议时长**：{br.get('target_seconds')}（{br.get('target_source','-')}）")

    L += ["", "## 5. 审查时怎么用"]
    L.append("1. 成片时长必须落在建议档位内（超出要写理由）")
    L.append("2. 标题对照第 4 节：话题数、问句/数字习惯、长度")
    L.append("3. 期望值按第 2 节我们所在粉丝档位定，不拿 10 万粉账号的中位数要求自己")
    L.append("4. 引用的数字必须能在本次 pulse 快照里找到（第 1、3 节）")

    L += ["", "## 6. 采集健康度"]
    L.append(f"- 状态：{hl.get('status')} ｜ 成功 {hl.get('ok_cells')}/{hl.get('cells')} ｜ 花费 ${hl.get('cost_usd')} ｜ 配额 {hl.get('budget')}")

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"benchmark-{today}.md")
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(path)

if __name__ == "__main__":
    main()
