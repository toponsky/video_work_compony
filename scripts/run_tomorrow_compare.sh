#!/bin/bash
cd /Users/yimingliu/视频翻拍公司 || exit 1
# 火山 key 由脚本自动从 ~/.agents/skills/volc-seedance/.env 读取
ts(){ date '+%H:%M:%S'; }
log(){ echo "[$(ts)] $*"; }

# 1) 等夜间批处理结束
while pgrep -f "run_night_b14_b15.sh" >/dev/null; do sleep 60; done
log "夜间批处理结束，开始明日对照"

# 2) 缺的职场素材先补
if [ ! -f assets/scenes/office-v1.png ]; then
  log "生成 office-v1"
  python3 scripts/tide_still.py --w 1344 --h 768 --out assets/scenes/office-v1.png \
    --prompt "cinematic film still, modern open-plan Chinese office, white desks, monitors, green plants, glass partition wall, warm daylight from windows, empty room no people, photorealistic, 35mm"
fi
if [ ! -f assets/characters/work-woman.png ]; then
  log "生成 work-woman"
  python3 scripts/tide_still.py --w 768 --h 1024 --out assets/characters/work-woman.png \
    --prompt "full body character reference photo, Chinese woman age 28, short black bob hair, plain white shirt and dark grey trousers, standing straight facing camera, neutral studio background, even lighting, photorealistic"
fi
if [ ! -f assets/characters/boss.png ]; then
  log "生成 boss"
  python3 scripts/tide_still.py --w 768 --h 1024 --out assets/characters/boss.png \
    --prompt "full body character reference photo, Chinese man age 45, short hair, navy polo shirt, dark trousers, slightly heavy build, standing straight facing camera, neutral studio background, even lighting, photorealistic"
fi

# 3) 两条线：各出 3 个本地版 + 1 个火山版
for spec in content/day17-b1-drama.json content/day18-w1-work.json; do
  log "=== $spec 本地三版"
  for v in 1 2 3; do
    log "  local v$v start"
    python3 scripts/h3_drama4.py "$spec" --preview --variant $v --seed-offset $(( (v-1)*777 )) 2>&1 | tail -3
    log "  local v$v exit=$?"
  done
  out=$(python3 -c "import json;print(json.load(open('$spec'))['slug'])")
  vout="content/output/${out}-volc.mp4"
  if [ -f "$vout" ] && [ "$vout" -nt "$spec" ]; then
    log "=== $out 火山版已存在且比 spec 新，跳过（省 15 元）"
  else
    log "=== $out 火山版"
    python3 scripts/volc_from_spec.py --spec "$spec" --out "$vout" --duration 15 2>&1 | tail -3
    log "  volc exit=$?"
  fi
done

log "=== 打分对比"
python3 scripts/volc_compare.py day17-b1-drama day18-w1-work 2>&1 | tail -30
log "ALL DONE"
