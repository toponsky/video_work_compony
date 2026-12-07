#!/bin/bash
# 中台部署：本地提交推送 → Pi 拉取构建重启 → 本地健康检查
# 用法：bash scripts/deploy_pi.sh ["提交说明"]
set -e
REPO="$HOME/video_data_overview"
MSG="${1:-更新中台}"
cd "$REPO"
if [ -n "$(git status --porcelain)" ]; then
  git add -A
  git -c user.name=toponsky -c user.email=yimingliu0216@gmail.com commit -q -m "$MSG"
fi
git push -q origin main || { echo "PUSH FAILED"; exit 1; }
echo "pushed: $(git log --oneline -1)"

ssh -o BatchMode=yes pi5@192.168.178.132 'bash -s' <<'REMOTE'
set -e
cd /opt/videostats
# 用真正的 pull：如果 Pi 上有本地改动，pull 会失败，正好暴露"有人直接改了 Pi"
git checkout -q main 2>/dev/null || true
git pull --ff-only -q origin main || { echo "PULL FAILED：Pi 上可能有本地改动，请检查"; exit 1; }
npm run build >/tmp/build.log 2>&1 || { echo "BUILD FAILED"; tail -20 /tmp/build.log; exit 1; }
sudo systemctl restart videostats
echo "restarted"
REMOTE

# 本地健康检查（最多等 40 秒）
for i in $(seq 1 20); do
  ok=0
  for p in health-custom fans channel-stats daily-reviews cost; do
    body=$(curl -s -m 5 "http://192.168.178.132:8080/api/$p" | head -c 1)
    [ "$body" = "{" ] && ok=$((ok+1))
  done
  [ "$ok" = "5" ] && { echo "health 5/5"; exit 0; }
  sleep 2
done
echo "health $ok/5 —— 有接口未恢复"
exit 1
