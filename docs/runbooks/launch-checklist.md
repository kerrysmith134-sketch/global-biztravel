# 上线清单（Launch Checklist）

> 目标读者：把这套系统部署到一台服务器并开始真实使用的人。
> 部署制品在 `infra/deploy/`（ADR-0035）；iOS 发版脚本在 `scripts/ios_release.sh`。
> 每次改动后以最新 HEAD 的 GitHub Actions Checks 为准；Checks 未全绿不得发版。

## 0. 选部署形态

| 形态 | 适用 | 需要服务器 |
|---|---|---|
| **iOS 纯本地模式**（默认） | 个人试用/演示；数据全在设备内，AI 走设置页里自填的 LLM key | ❌ 不需要 |
| **云端后端**（本文主体） | 多设备/多人共享数据、Worker 自动化（主动式、复盘、规划作业） | ✅ 一台 VPS |

iOS 包两种形态都支持（设置页「运行模式」切换），先本地用起来、再接云端是正常路径。

## 1. 云端部署（10 分钟）

前提：一台 VPS（Ubuntu 22.04+/Debian 12），安全组放行 TCP 8080。

```bash
git clone <仓库> && cd <仓库>
bash infra/deploy/bootstrap.sh
```

脚本自动完成：装 Docker → 构建镜像 → 起栈（API 启动时自动 `alembic upgrade head`）→
等健康 → 自动 `seed_dev.py`（幂等；全新库没有组织，不种则身份解析 403）→
冒烟（`/v1/health` 200、无 token 401、带 token 200）。三条全对才算成功。
部署完成后 `/v1/health/ready` 应返回 `status=ok, migrations=head`（深度就绪探针，
进程活着 + 库连得上 + schema 到代码 head 才算 ready；编排用它拦"迁移没跑"的假健康）。

栈组成（项目名 `gbt-os-prod`，与开发栈完全隔离）：

- `gbt-os-prod-db-1`：PostgreSQL 16 + PostGIS + pgvector（数据卷 `gbt_os_prod_pg_data`）
- `gbt-os-prod-api-1`：FastAPI，启动即迁移，绑 `${GBT_API_BIND:-0.0.0.0}:8080`
- `gbt-os-prod-worker-1`：后台 Worker（规划作业 / 主动式 / 复盘 / 留存清理）

## 2. 上线前配置（`.env`，仓库根目录，不入 Git）

### 必须

| 项 | 做法 |
|---|---|
| 部署 token | `GBT_API_TOKEN=<openssl rand -hex 24>`，同时改 iOS `APIClient.defaultApiToken` 重新发包 |
| PII 加密 | `python3 -c "import base64,os;print(base64.b64encode(os.urandom(32)).decode())"` 写入服务器文件，`GBT_FIELD_ENCRYPTION_KEY_FILE` 指向它（容器内路径需挂载）；**密钥丢失 = 加密字段不可恢复，务必异地备份** |

### 推荐（用到对应功能时）

| 项 | 说明 |
|---|---|
| LLM | `GBT_LLM_PROVIDER=openai_compatible` + `GBT_LLM_BASE_URL/MODEL/API_KEY`。不配则 agent 走 stub（确定性降级，功能可用但无真实智能） |
| 推送 | `GBT_PUSH_PROVIDER=apns` + APNs 凭证（需 App Store Connect 的 .p8，Key ID、Team ID、Bundle ID）；不配则 `inapp`（App 内通知中心）兜底 |
| 研究搜索 | `GBT_RESEARCH_SEARCH_PROVIDER=searxng` + 自建 SearXNG 内网地址；不配则研究 API 显式 503 |
| SMTP | 报销/审批邮件通道（MailPit 仅测试用） |

### 免钥公开源（默认全开，无动作）

Frankfurter（汇率）/ Open-Meteo（天气）/ OpenSky（航班）/ OSRM（路网）。

## 3. 种子与演示数据

bootstrap 已自动跑 `seed_dev.py`（幂等）。想要更丰富的演示数据再补：

```bash
docker exec gbt-os-prod-api-1 python /app/scripts/seed_demo.py --api http://localhost:8080
```

真实使用则什么都不做：直接在 App 里录客户（Excel 导入入口在 App 内）。

## 4. 验收走查（发版前手动过一遍）

后端：bootstrap 冒烟三条 ✅ → `docker logs gbt-os-prod-worker-1` 无循环报错。

iOS（TestFlight 包装上真机）：

1. 设置页切云端模式，填服务器地址 + token → 今日页出数据
2. 建行程 → 加客户/拜访 → 生成计划 → 激活 → 地图/日历可见
3. 记一笔费用 → 报销单提交；行程详情五个分区（概览/日程/计划/费用/签证）正常
4. 飞行模式再进 App：本地缓存可读，恢复网络后同步
5. 切回本地模式：数据仍在设备内，互不串

## 5. 运维

```bash
# 备份（建议 cron 每日；含加密字段密钥分开备份）——脚本化入口，参数可测：
GBT_DB_CONTAINER=gbt-os-prod-db-1 bash scripts/db_backup.sh backup
#   → backups/gbt_os-<时间戳>.sql.gz

# 恢复（整库替换到新库，拒绝误覆盖源库）：
GBT_DB_CONTAINER=gbt-os-prod-db-1 bash scripts/db_backup.sh restore \
  --input backups/gbt_os-<时间戳>.sql.gz --database gbt_os_restored

# 升级（先看 CI 全绿再操作）
git pull && bash infra/deploy/bootstrap.sh   # 幂等：重建镜像 + 迁移到 head + 冒烟

# 健康探活（crontab：失败即告警，接你现有的告警渠道）
*/5 * * * * curl -fsS http://127.0.0.1:8080/v1/health >/dev/null || echo "gbt-os api down" | mail -s alert you@example.com
```

日志：`docker compose -f infra/deploy/docker-compose.prod.yml logs -f api worker`。

## 6. iOS 发版

```bash
bash scripts/ios_release.sh --upload   # 版本号自动 +1 → 归档 → TestFlight 上传
```

前置：Xcode 已登录 Apple ID、ASC App 记录存在、图标齐全（都已就绪）。
上传后 10–30 分钟 TestFlight 可见；对外发版在 ASC 里提交审核。

## 7. 安全边界（当前取舍，升级路径）

| 现状 | 风险 | 生产化动作 |
|---|---|---|
| `GBT_DEV_AUTH=true`（身份头声明） | 知道 org/user id 即可冒充；数据是单租户演示数据 | 接 OIDC/Apple 登录网关，网关验签后注入身份 |
| HTTP + 共享部署 token | 防扫描器噪音，不是认证 | 域名 + Caddy/Nginx TLS + 真认证 |
| 无速率限制 | token 泄露可被刷 | 反代层限流（Caddy/Nginx 均一行配置） |

以上三项都在网关层解决，应用代码不需要改；有真实多租户需求时再排期。
