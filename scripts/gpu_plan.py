#!/usr/bin/env python3
"""GPU 计划表（CFO 2026-12-14 23:47 令：目标 80%，告警要带"计划性"判断）。

**写盘必须显式 --write**（2026-12-16 11:22 裸跑误盖值班对齐排程后定：裸跑 / --show / --derive 一律只读）：
  python3 scripts/gpu_plan.py --day 2026-12-15 --show        # 只读：打印每小时预期 + 全天预期利用率
  python3 scripts/gpu_plan.py --day 2026-12-15               # 只读：打印 DRY_RUN 摘要（未写盘）
  python3 scripts/gpu_plan.py --day 2026-12-15 --write       # 写 state/gpu-plan-<day>.json
  python3 scripts/gpu_plan.py --day 2026-12-15 --derive      # 只读：按 ready 待渲推导（dry-run）
  python3 scripts/gpu_plan.py --day 2026-12-15 --derive --write  # 推导后写盘

状态目录默认 <repo>/state；可用环境变量 GPU_PLAN_STATE_DIR 覆盖（测试隔离用）。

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


def state_dir():
    """state 目录：默认 <repo>/state；GPU_PLAN_STATE_DIR 可覆盖（测试/隔离用，不写 repo）。"""
    return os.path.abspath(os.environ.get("GPU_PLAN_STATE_DIR") or os.path.join(ROOT, "state"))


def state_path(day):
    """某天的计划文件路径（写盘目标）。"""
    return os.path.join(state_dir(), f"gpu-plan-{day}.json")


def expected_summary(plan):
    """把 24 小时 expected 压成区间摘要：00-02=85%, 03-08=0%, ..."""
    parts = []
    start = 0
    for h in range(1, len(plan) + 1):
        if h == len(plan) or plan[h] != plan[start]:
            rng = f"{start:02d}" if h - 1 == start else f"{start:02d}-{h - 1:02d}"
            parts.append(f"{rng}={plan[start]}%")
            start = h
    return ", ".join(parts)


def _read_existing_plan(path):
    """读已有 state/gpu-plan-<day>.json 的 expected（只读；不存在/损坏返回 None）。"""
    try:
        with open(path, encoding="utf-8") as f:
            plan = json.load(f).get("expected_pct_by_hour")
        return plan if isinstance(plan, list) and len(plan) == 24 else None
    except Exception:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="GPU 计划表：裸跑/--show/--derive 只读；写盘必须显式 --write。")
    ap.add_argument("--day", required=True, help="计划日期，如 2026-12-16")
    ap.add_argument("--longform", type=int, default=1, help="长口播条数（默认 1）")
    ap.add_argument("--show", action="store_true",
                    help="打印 24 小时 expected 清单（只读；旧版会顺带写盘，现不会）")
    ap.add_argument("--write", action="store_true",
                    help="确实写盘 state/gpu-plan-<day>.json（不带此参数一律只读，不碰 state）")
    ap.add_argument("--derive", action="store_true",
                    help="2026-12-16：按「ready 待渲 + in-flight」推导（ready=0 时把未到的小时标 0，note 写原因）；写盘仍需 --write")
    a = ap.parse_args(argv)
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
    p = state_path(a.day)
    avg = sum(plan) / 24
    derive_tag = "｜derive=on" if a.derive else ""
    if a.write:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)
        print(f"GPU_PLAN {a.day}: 写入 {p}｜全天预期 {avg:.1f}%（目标 80%）｜长口播 {a.longform} 条{derive_tag}")
    else:
        tag = ("DERIVE_DRY（未写盘；确认后加 --write）" if a.derive
               else "DRY_RUN（未写盘；确认写盘请加 --write）")
        print(f"GPU_PLAN {a.day}: {tag}｜目标 {p}｜全天预期 {avg:.1f}%（目标 80%）｜长口播 {a.longform} 条{derive_tag}")
    print(f"EXPECTED {a.day}: {expected_summary(plan)}")
    if not a.write:
        existing = _read_existing_plan(p)
        if existing is not None:
            if existing == plan:
                print(f"NOTE {a.day}: 现有 state 文件 expected 与本次计算一致（未写盘，文件未动）")
            else:
                print(f"NOTE {a.day}: 现有 state 文件 expected 与本次计算不同（现有：{expected_summary(existing)}）；"
                      f"未写盘，文件未动；--write 才会覆盖")
    if a.show:
        for h, v in enumerate(plan):
            print(f"  {h:02d}:00  {v}%")


if __name__ == "__main__":
    main()
