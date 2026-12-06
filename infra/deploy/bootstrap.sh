#!/usr/bin/env bash
# 云上一键部署（ADR-0035）：Docker 安装 → 镜像构建 → 起栈（自动迁移）→ 冒烟。
# 前提：Ubuntu 22.04+/Debian 12，仓库已 clone，安全组已放行 TCP 8080。
#
# 可选配置（仓库根目录 .env，不入 Git）：
#   GBT_API_TOKEN=<随机值>            # 与 iOS APIClient.defaultApiToken 一致
#   GBT_API_BIND=127.0.0.1            # 走反代/隧道时只绑本机
#   GBT_FIELD_ENCRYPTION_KEY_FILE=/app/secrets/field_encryption.key
#   GBT_LLM_PROVIDER=openai_compatible / GBT_LLM_API_KEY / GBT_LLM_BASE_URL / GBT_LLM_MODEL
#   GBT_PUSH_PROVIDER=apns / GBT_APNS_*（推送出 Apple 生态时）
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
COMPOSE="docker compose -f infra/deploy/docker-compose.prod.yml"

echo "== 1. Docker（如缺）=="
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
fi
docker --version

echo "== 2. 构建镜像 + 起栈（API 启动时自动迁移到 head）=="
$COMPOSE up -d --build

echo "== 3. 等健康 =="
for i in $(seq 1 60); do
  if $COMPOSE ps api | grep -q healthy; then
    break
  fi
  if [[ "$i" == "60" ]]; then
    echo "API 60×5s 内未 healthy，看日志："
    $COMPOSE logs --tail 50 api
    exit 1
  fi
  sleep 5
done
$COMPOSE ps

echo "== 4. 种子数据（幂等：dev 身份 + 演示数据；真实使用可在设置页另建）=="
docker exec gbt-os-prod-api-1 python /app/scripts/seed_dev.py

echo "== 5. 冒烟 =="
sleep 3
HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080/v1/health)
echo "health（免 token）: $HEALTH"
NO_TOKEN=$(curl -s -o /dev/null -w "%{http_code}" \
  -H "X-Org-Id: 11111111-1111-1111-1111-111111111111" \
  -H "X-User-Id: 22222222-2222-2222-2222-222222222222" \
  "http://127.0.0.1:8080/v1/trips?limit=1")
echo "无 token 期望 401: $NO_TOKEN"
WITH_TOKEN=$(curl -s -o /dev/null -w "%{http_code}" \
  -H "X-API-Key: ${GBT_API_TOKEN:-gbt-os-demo-2026}" \
  -H "X-Org-Id: 11111111-1111-1111-1111-111111111111" \
  -H "X-User-Id: 22222222-2222-2222-2222-222222222222" \
  "http://127.0.0.1:8080/v1/trips?limit=1")
echo "带 token 期望 200: $WITH_TOKEN"

if [[ "$HEALTH" == "200" && "$NO_TOKEN" == "401" && "$WITH_TOKEN" == "200" ]]; then
  echo "== 部署成功 =="
  echo "iOS 默认地址改为：http://<本机公网IP>:8080（改 APIClient.swift 后重发包）"
  echo "种子/演示数据（可选）："
  echo "  docker exec gbt-os-prod-api-1 python /app/scripts/seed_dev.py"
  echo "  docker exec gbt-os-prod-api-1 python /app/scripts/seed_demo.py --api http://localhost:8080"
else
  echo "== 冒烟未通过，看日志：$COMPOSE logs api =="
  exit 1
fi
