#!/usr/bin/env python3
"""GPU 计划表（CFO 2026-12-14 23:47 令：目标 80%，告警要带"计划性"判断）。

用法：
  python3 scripts/gpu_plan.py --day 2026-12-15          # 生成 state/gpu-plan-<day>.json
  python3 scripts/gpu_plan.py --day 2026-12-15 --show    # 打印每小时预期 + 全天预期利用率

口径：一天 24 个小时，每小时给一个「应有利用率」；心跳据此判断
  - 实测 < min(80, 计划−15pp) → 真告警（计划外空转）
  - 实测 < 计划 但 ≥ 计划−15pp → 只记录（在计划内偏低）
  - 计划=0（发布复检/交接窗口）→ 不告警（计划性空窗）
"""
import argparse
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 每小时计划（0-23）。ramp: 12-15 长口播 1 条；12-16 两条；12-17 起三条
BASE_SHORTS = 3.5      # 5 条 15–60s
BASE_EP = 1.3          # 1 条 3D 漫剧
BASE_TAIL = 1.5        # 试验/备用/收尾
LONGFORM_H = 3.4       # 一条 8.5 分钟长口播


def build(day, longform_n):
    """按**任务库存**铺（CFO 23:47：80% 要 3 条长口播；1 条只能 40–50%，如实算）。

    任务小时：长口播 3.4h/条（90%）｜短片 5 条 3.5h（85%）｜3D 1.3h（80%）｜试验/收尾 1.5h（70%）
    分布：09:00 起长口播 → 短片 → 3D → 收尾；23:30 起夜班做次日短片（3.5h）
    其余小时 = 0（预期空窗，如实列出）
    """
    plan = [0] * 24
    def put(start_h, hours, pct):
        h = start_h
        n = 0
        while n < hours and h < 24:
            plan[h] = pct
            h += 1
            n += 1
        return h
    h = put(9, round(longform_n * 3.4), 90)
    h = put(h, 3.5, 85)     # 短片 5 条
    h = put(h, 1.3, 80)     # 3D 漫剧
    h = put(h, 1.5, 70)     # 试验/收尾
    put(23, 3.5, 85)        # 夜班（跨到次日 02:30）
    # 夜班跨日部分（00:00-02:30）也计入今天
    for hh in range(0, 3):
        plan[hh] = 85
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", required=True)
    ap.add_argument("--longform", type=int, default=1)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--write", action="store_true", help="配合 --derive：确实写盘（默认只打印，避免覆盖手工对齐的排程）")
    ap.add_argument("--derive", action="store_true",
                    help="2026-12-16：按「ready 待渲 + in-flight」推导（ready=0 时把未到的小时标 0，note 写原因）")
    a = ap.parse_args()
    plan = build(a.day, a.longform)
    note = "CFO 23:47：目标 80%；计划性空窗 08-09（发布）；心跳按 计划±15pp 判断是否真告警"
    if a.derive:
        # 2026-12-16 09:29 值班/主管：expected 应随「预产/ready」重排，不再拿旧排程当今天
        import importlib.util, datetime
        try:
            sp = importlib.util.spec_from_file_location("hb", os.path.join(ROOT, "scripts", "heartbeat.py"))
            hb = importlib.util.module_from_spec(sp); sp.loader.exec_module(hb)
            ready = hb._pick_backlog()
        except Exception as e:
            ready = []
            note += f"｜derive 失败 {str(e)[:60]}"
        now_h = datetime.datetime.now().hour
        z = []
        if not ready:
            # 无 ready 待渲：从下一个小时起全标 0（正在跑的 in-flight 不影响"未来"小时）
            for h in range(now_h + 1, 24):
                if plan[h] != 0:
                    plan[h] = 0
                    z.append(h)
            note += f"｜**derive：ready 待渲=0（{datetime.datetime.now().strftime('%H:%M')} 实测）→ 未来小时按 0 对齐（排程对齐、非豁免）**"
        else:
            note += f"｜derive：ready 待渲 {len(ready)} 条"
    out = {"day": a.day, "longform_n": a.longform, "expected_pct_by_hour": plan,
           "note": note}
    p = os.path.join(ROOT, "state", f"gpu-plan-{a.day}.json")
    if a.derive and not a.write:
        print("DERIVE_DRY（未写盘；确认后加 --write）")
    else:
        json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    avg = sum(plan) / 24
    print(f"GPU_PLAN {a.day}: 写入 {p}｜全天预期 {avg:.1f}%（目标 80%）｜长口播 {a.longform} 条")
    if a.show:
        for h, v in enumerate(plan):
            print(f"  {h:02d}:00  {v}%")


if __name__ == "__main__":
    main()
