#!/usr/bin/env python3
"""单条视频的成本明细（电费 3 元/度口径）。
用法：python3 scripts/log_cost.py --slug SLUG --day YYYY-MM-DD [--ts ISO]
"""
import argparse, json, urllib.request, datetime

API = "http://192.168.178.132:8080/api/cost"
ELEC = 3.0          # 元/度
GPU_W = 550         # 5090 整机满载约 550W
CPU_W = 60
PI_W = 10

def cost_by_watts(w, seconds):
    return round(w / 1000 * seconds / 3600 * ELEC, 4)

ITEMS = [
    # category, 说明, 金额, 明细
    ("power",  "ComfyUI 出图 6 张", cost_by_watts(GPU_W, 60),  f"{GPU_W}W×60s，3 元/度"),
    ("power",  "ACE-Step 生成 BGM/歌曲", cost_by_watts(GPU_W, 30), f"{GPU_W}W×30s，3 元/度"),
    ("power",  "逐帧渲染与编码", cost_by_watts(CPU_W, 120), f"{CPU_W}W×120s，3 元/度"),
    ("power",  "Pi 上 TTS 配音", cost_by_watts(PI_W, 60), f"{PI_W}W×60s，3 元/度"),
    ("tikhub","tikhub 采集分摊", 0.15, "12 次/天 × $0.007 ≈ 0.6 元/天 ÷ 4 条"),
    ("storage","NAS 存储与电费分摊", 0.02, "成片约 300MB/条"),
]

def post(body):
    req = urllib.request.Request(API, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    return json.load(urllib.request.urlopen(req, timeout=10))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", required=True)
    ap.add_argument("--day", default=datetime.date.today().isoformat())
    ap.add_argument("--ts", default=None)
    a = ap.parse_args()
    total = 0.0
    for cat, desc, amount, detail in ITEMS:
        post({"ts": a.ts or datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "day": a.day, "category": cat, "item": f"{a.slug} · {desc}",
              "amount_cny": amount, "detail": detail, "source": "estimate"})
        total += amount
    print(f"{a.slug} 现金成本 {total:.3f} 元")

if __name__ == "__main__":
    main()
