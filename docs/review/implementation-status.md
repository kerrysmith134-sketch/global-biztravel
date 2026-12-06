# 工程实施进度核对（PRD MVP-1 基线 / 设计文档 v2.0）

- 核对时间：2026-11-27（Trip Risk & Recovery 服务端聚合及 iOS 工作台增量更新）
- 核对方式：逐条对照原始 PRD 的 MVP-1 执行基线（`37314–38017`）、API 契约（`32633–33240`）、
  规划引擎契约（`33241–34236`）、DDL（`31849–32632`）与设计文档 v2.0；在真实 PostgreSQL 上执行
  后端测试、迁移/契约漂移检查、MyPy、Docker E2E、iOS 构建/单测/UI 冒烟。
- 结论：**PRD 与设计文档中可在本地完成的 MVP-1 开发项已落地。** 未完成项只剩需要真实外部
  凭证/生产设施的部分，以及"AT-001~AT-012 全部按钮级 UI 自动化"这一定位为测试工程的工作。

## 1. 里程碑核对

| 里程碑 | 要求 | 状态 | 证据 |
|---|---|---|---|
| MS-1 | 骨架 + PostgreSQL/PostGIS + 迁移 + RLS | ✅ | 迁移 `0001`~`0030`；`0010_security_rls` 全库兜底；RLS 断言测试 |
| MS-2 | 身份/组织/Trip/客户/地点 + Excel 两阶段导入 | ✅ | 导入 API、真实校验报告、E2E 第 3 步 |
| MS-3 | 规划引擎 + 独立验证器 + Outbox/Worker | ✅ | 六段流水线、双轨求解器、严格覆盖不变量（ADR-0007）、状态枚举、交通段/费用 |
| MS-4 | 计划版本/差异/激活 + 并发冲突 | ✅ | 不可变守卫、`If-Match`、单个 ACTIVE、diff、嵌套详情路径 |
| MS-5 | 现场记录 + 离线同步 + 主动式 + 记忆 | ✅ | `visit_records`、`sync:push`、四类触发、三层记忆与复盘、`sync_operations` 审计 |
| MS-6 | iOS 客户端 | ✅ | Today/行动中心/Trips/计划/地图/日历/现场记录/CRM/费用/简报/同步/记忆/设置/市场情报工作区；当前源码 **173** 个 XCTest 方法（含契约样本解码），**12** 条真实后端 UI 自动化用例；2026-11-29 本机实测 173/173 全绿 |
| MS-7 | 交付校验 | ✅ | `make e2e` 真实后端全链路；iOS UI 冒烟；CI 脚本与门禁 |

## 2. 批次 1（MVP-1.1）

| 编号 | 事项 | 状态 | 落点 |
|---|---|---|---|
| M5 | 数据库级租户隔离 | ✅ | ENABLE + FORCE + `tenant_isolation`；应用角色非 owner；事务级 GUC |
| M6 | 指标与验收 | ✅ | 9 项指标、快照幂等、Worker 周期写入、SLO 目标 |
| M1 | 主动式运行时 | ✅ | SCHEDULED / EVENT / STATE / EXTERNAL；抑制三层；审批+审计；通知通道 |
| M4 | 可靠性 | ✅ | 幂等、Outbox、任务租约/心跳/退避/DLQ、任务取消 |
| M3 | LLM 编排与工具契约 | ✅ | Provider 抽象、调用审计、缓存、schema 校验/重试、模板降级、工具目录 |
| M2 | Agent 记忆与复盘 | ✅ | 三层记忆、pgvector、混合检索、复盘 Worker、合规删除 |

## 3. PRD 缺口核对（本轮逐项关闭）

| PRD 要求 | 处理 |
|---|---|
| 规划结果状态 `OPTIMAL/FEASIBLE/PARTIAL/INFEASIBLE/UNKNOWN/ERROR` | `SolutionStatus` 入契约；成功解为 `FEASIBLE/PARTIAL`，绝不标 `OPTIMAL`；落库 `plan_versions.solution_status` |
| 交通段、时间矩阵、费用分项、未知费用不为 0 | `plan_travel_legs`（起终点真实外键）、`travel_estimates`、`cost_total/cost_unknown_count`；未知费用写 NULL |
| Provider 超时降级（AT-003） | `TravelProvider` 边界 + 重试 + 回退；所有受影响段 `stale=true`、来源 `fallback-haversine` |
| 统一计划变更 `POST /trips/{id}/plan-changes` | 已实现（改时间/时长、取消、增删拜访）；基础版本校验、WorkflowInstance、入队新任务（ADR-0011） |
| `WorkflowInstance / AgentRun / Evidence / SyncOperation / IntegrationConnection / ExternalAction` | 迁移 `0016` 全部建表并实际写入：计划变更、纪要任务、建议证据、同步逐项、集成连接、建议执行 |
| Trip `hold / resume / complete` | 端点与 `HOLD` 状态；恢复按生效计划回到 ACTIVE/READY/DRAFT |
| 规划任务取消 | `POST /v1/jobs/{id}:cancel`；PENDING 可取消，RUNNING 返回 409 |
| 会议纪要异步任务 | `POST /v1/visits/{id}/minutes:jobs` + `draft_minutes` Worker handler + AgentRun |
| iOS Map / Calendar | `PlanMapView`（MapKit Marker）与 `PlanCalendarView`（按日日程） |
| 离线更新时间 / 重启恢复 | 离线摘要带"更新于 HH:mm"；`lastTripId` 持久化并在出行页展示"上次出行" |
| `/api/v1` vs `/v1` | 以设计 v2.0 的 `/v1` 为契约真相；额外挂 `/api/v1` 隐藏别名兼容 PRD 基线 |
| CI：Ruff/MyPy/Pytest/PG/Alembic/OpenAPI/SwiftLint/XCTest | `scripts/ci.sh`、`make typecheck`、`make lint-ios`、`.github/workflows/ci.yml` |
| 当地生活指南（方向五） | `local_guide_service` + `app/data/local_guide_catalog.json` | 8 国离线目录按出行国家组装、城市贴士按拜访城市裁剪、实时源缺口显式标注、iOS 指南页 |
| AI 助手对话/会话内执行（页面 05） | `assistant_service` + 迁移 `0027` + iOS `AssistantView` + `test_assistant_actions.py` | 对话与工作流分离（删聊天不影响任务）、事实卡片由服务端计算、工具提案标注人审、llm_invocation 可回溯 |
| 通知用户偏好（S8-08） | `notification_preferences` + 迁移 `0028` | 静音等级不产生通知但保留建议；GET/PUT 偏好幂等；非法等级 4xx |
| 团队协作（P1） | `member_service` + `routes/members.py` | GET/PATCH/DELETE 成员；角色降级/移除保护最后 OWNER；ADMIN 不能提升 OWNER；跨租户隔离 |
| 出差结果分析与机会复盘（P1） | `trip_outcome_service` + `GET /trips/{id}/outcome` | 拜访结果计数、费用计划vs实际分列、纪要洞察按类计数、商机信号待确认、零 CRM 写入 |
| 纪要分类洞察（P1） | `meeting_minutes` v2 + `MUST_CONFIRM_KINDS` | 六类信息分类；非摘要强制人工确认（服务端覆盖模型）；模板兜底只回摘要；零 CRM 写入；iOS 待确认计数 |
| 入境评估结合证件/国籍（P0-7） | `traveler_nationality` + 迁移 `0030` | 画像登记/清除国籍（幂等、校验）；评估陈述证件前提、缺信息降置信度；不给确定性入境结论；租户隔离 |
| 客户多地址（P0-3） | `place_service.list/unlink_customer_place` + `routes/customers.py` | 一企业多地址增删查；主地址优先；来源+可信度随地址返回；解除关联不删地点；跨租户 404 |
| 自然语言创建出差（P0-2） | `trip_intake` v1 + `create_trip_draft` 动作 + 迁移 `0029` | 意图判定不误伤问状态；缺字段反问不编造；提案卡人确认；服务端二次校验 + 幂等；DRAFT 不预订 |
| 通知分级（S8-08 P0） | `notification_policy_service` + 迁移 `0026` | P0–P3 确定性规则入队落库；Feed `unread_by_priority`；`priority` 过滤；iOS 分组/徽标/已读 |

## 4. 验证记录

| 命令 | 结果 |
|---|---|
| `make test` | **515 passed / 1 skipped**（2026-11-29 本机；真实 PostgreSQL；数据库从 0047 升级到 `0054_trip_risk_event_sequence_guards`，`alembic check` 无漂移）。历史基线：2026-11-25 CI #45690696356 为 488 passed / 1 skipped（迁移 0048） |
| `make typecheck` | MyPy：138 个源文件无问题 |
| `make lint` / `make check` | Ruff 通过；迁移无漂移 |
| `make contract-check` | 85 路径 / 141 schema；契约一致（S6：`unplaced`/`policy_violations`/`cards`/`data_gaps`/`actual_cost` 已从 `list[dict]` 收紧为显式模型，见 ADR-0030） |
| `make e2e` | 创建 → 导入 → 求解 → 激活 → 记录 → 同步 → 纪要 → 复盘 → 指标 → 审计，全部通过 |
| `make bench` | N3 实例族 8 实例全门禁通过（覆盖/能力声明/确定性/金目标基线，2026-11-10 实测）：启发式全族 p50 ≤1.8ms；ortools 快实例 6.5ms~8.9s、corridor_rhine_12 39.4s。**实测发现**：`solver_budget_seconds` 是解数量预算而非墙钟，DFS+GLS 在 n≥12 后墙钟指数级（详见 `docs/architecture/performance.md` §3）。快速跑：`make bench ARGS="--skip-ortools"` |
| `make ios-build` | BUILD SUCCEEDED（2026-11-25 GitHub Actions #681） |
| iOS UI 自动化 | **12 / 12 全部通过**（2026-11-29 本机，806.8s；真实后端 + Worker + 五 Tab 新 IA） |
| iOS 单元测试 | **173 tests / 0 failures**（2026-11-29 本机 `xcodebuild test`，`GlobalTravelOSTests.xctest` 实际执行完毕）。历史基线：2026-11-25 CI 为 154 tests / 0 failures |
| `make ios-test`（历史完整运行） | **46 单测 + 9 条 UI 用例整轮全绿**（598s，连接真实后端，经 `scripts/ios_test_guard.sh` 保护；链式 207s、AT-007/008 专项 131s）。这是 2026-11-09 的完整运行记录，不代表本轮 CI 执行了 UI 运行时。 |
| `swiftlint lint` | 2026-11-25 CI #45690696356：141 个 Swift 文件报告 **77 条 warning、0 serious**；11 条既有 serious violation 已固定在版本化 `swiftlint-baseline.json` 中；新增 serious violation 仍会失败，普通 warning debt 仍可见。 |
| `make stack-up` + E2E | Docker DB/API/Worker 健康（`env=docker` 容器 API 接管 8080），对容器栈重跑真实全链路 e2e 通过；本地 uvicorn 栈此前同样通过 |

## 5. 迁移清单（当前源码 head `0054`；部署库版本以 `alembic current` 为准）

```text
0001_core_identity         0010_security_rls
0002_trip_domain           0011_external_signals
0003_reliability_core      0012_notifications
0004_planning_reliability  0013_approval_policies
0005_proactive_runtime     0014_push_channels
0006_visit_records         0015_plan_travel_legs
0007_agent_memory          0016_workflow_evidence_sync
0008_llm_invocations       0017_trip_hold_job_cancel
0009_metric_snapshots      0018_visa_cases
                           0019_trip_expenses
                           0020_travel_policies
                           0021_multi_approval
                           0022_expense_reports
                           0023_crm_sync
                           0024_fx_rates
                           0025_visit_objective
                           0026_notification_priority
                           0027_assistant_conversations
                           0028_notification_preferences
                           0029_assistant_msg_updated_at
                           0030_traveler_nationality
                           0031_visa_catalog_overrides
                           0032_market_workspace_foundation
                           0033_market_entities
                           0034_market_insights_evidence_versions
                           0035_market_opportunities
                           0036_market_research_plan_evidence
                           0037_market_question_answers
                            0038_market_evidence_derivations
                           0039_market_claim_verification
                           0040_market_research_graph
                           0041_market_question_evidence_scope
                           0042_market_claim_lineage
                           0043_market_opportunity_visit_links
                           0044_visit_follow_up_lifecycle
                           0045_receipt_assets
                           0046_report_receipt_snapshot
                           0047_receipt_ocr
                           0048_receipt_storage_reconciliation
                           0049_flight_segment_bookings
                           0050_flight_operational_updates
                           0051_recovery_follow_ups
                           0052_recovery_reassessment_events
                           0053_trip_risk_cases
                           0054_trip_risk_event_sequence_guards
```

- **拜访跟进闭环（H2.12）**：`visit_follow_ups` 保存经用户逐项 ACCEPT/DISMISS 的现场记录或会议纪要任务，以及用户手工创建的跟进项；`visit_follow_up_events` 追加记录确认、驳回、启动、完成、重开与修改。来源校验限定在同一组织/拜访；行动中心聚合 OPEN/IN_PROGRESS 与近 7 天 COMPLETED。强制租户 RLS；不递增 Trip 计划版本、不自动更新 CRM、不发送客户消息。API：`GET/POST /visits/{id}/follow-ups`、`PATCH /visit-follow-ups/{id}`。

- **H2.13 票据资产与报销证据快照（核心闭环已实现，持续进行生产化验收）**：新增私有 ReceiptAsset 元数据、原始文件私有存储适配器（本地原子文件存储 / S3 兼容 Bucket）、组织与 Trip 授权的上传/下载 API、签名嗅探与大小限制、SHA-256 和幂等重放；TripExpense 通过同组织/同 Trip 复合外键关联票据。迁移 `0046_report_receipt_snapshot` 为报销明细固定票据 Asset ID、内容 SHA-256、原始文件名、MIME 与字节数；复合外键保护相同组织/行程，延迟 NO ACTION 约束防止删除仍被报销快照引用的原件。原始二进制不进入 PostgreSQL，storage key 不暴露给客户端；Docker API/Worker 共用持久卷 `gbt_os_receipt_data`，重建容器不会清空本地票据对象。迁移 `0047_receipt_ocr`：对已保存图片 ReceiptAsset 执行 Tesseract OCR，保存 content hash、引擎版本、候选字段与 AgentRun 关联；不复制原始票据文本，不因识别结果创建/修改费用。用户可确认或驳回 OCR 候选，确认字段写入只追加审阅记录；iOS ExpenseEntrySheet 已展示候选、支持编辑商户/金额/币种/日期及显式确认/驳回，审核请求以 OCR Run ID 作为稳定幂等键。PDF 可保留与下载，但不显示图片 OCR 操作。iOS 云端模式先上传并核对服务端 Asset ID 与哈希，离线/本地模式保留原件；Trip Closeout Readiness 与报销证据快照已接入 iOS。迁移 `0048_receipt_storage_reconciliation` 新增组织级对象孤儿审计表；Worker 每小时按租户前缀对账，双 24 小时观察宽限、上传/对账 advisory lock、删除前二次查询，审计 DISCOVERED/DELETE_FAILED/DELETED/MISSING/RESOLVED。`GBT_RECEIPT_ORPHAN_CLEANUP_ENABLED` 默认 false，未显式开启时仅发现和 dry-run，不删除对象。生产启用前须验证 S3 ListBucket 的租户前缀权限。当前 CI 的 UI 步骤只执行 build-for-testing，不等于运行 UI 用例；完整真实后端 UI 自动化运行仍待补齐。

## 6. MVP 之后已开始推进（PRD 方向二 / 六）

- **签证案件与入境评估**：`visa_cases`（NEW→PREPARING→SUBMITTED→APPROVED/REJECTED，材料清单、
  提交/决定时间）与 `entry_assessments`（来源/版本/置信度/人工复核快照）；主动式签证建议批准
  时自动创建案件；不存护照号，只可选保存护照有效期。
- **费用与预算**：`trip_expenses` 录入类别/金额/币种/日期/凭证引用；`GET /trips/{id}/budget`
  返回预算、计划估算、实际费用与差额。多币种分列，不做假汇率；未知计划费用不当作 0。
- **客户端**：行程详情新增"签证与入境"（案件状态推进、刷新评估）与"费用与预算"摘要。
- **差旅政策**：四类确定性规则（预算/计划费用/提前天数/目的国）；计划生成存违规快照，
  严格政策在激活时 409 `POLICY_VIOLATION`；客户端计划详情展示违规。
- **多人会签**：审批策略可配 `required_approvals`；不同审批人达到阈值才执行，同一人重复批准
  幂等；未达阈值保持 PENDING。
- **报销单闭环**：费用明细快照 → 提交 → ADMIN 审批/驳回；提交/决定写 workflow 与 approvals；
  源费用删除不影响已建报销单。
- **CRM 回写**：`crm_sync_jobs` + 异步 `crm_sync` 任务；默认文件适配器写待导入 JSON 并返回
  `PREPARED`（不伪造外部成功），未配置适配器显式 `FAILED`；客户端现场记录页可发起同步并轮询状态。
- **显式汇率与预算折算**：`fx_rates` 由 ADMIN 按币种对录入（含生效时间/来源）；预算接口可传
  `base_currency`，只按最新已录入汇率折算，缺汇率时 `conversion_complete=false` 并列出缺口，
  不输出不完整总计。
- **行动中心**：`GET /v1/action-center` 实时聚合待决定建议、待审批报销单、执行中/失败任务与
  待导入 CRM 记录；不建第二套待办表，状态变化即时反映；iOS 从 Today 工具栏进入，可就地批准/
  驳回建议并跳转行程。
- **拜访前简报**：`GET /v1/visits/{id}/briefing` 聚合客户、地点、本次目标、同客户历史拜访、
  历史跟进项与复盘记忆；`visits.objective` 可编辑；未接入的 CRM 商机/资料以 `data_gaps`
  显式标注。iOS 出行详情的每个拜访可打开简报。
- **AI 助手对话（PRD 页面 05，服务端 v1）**：`/v1/assistant/conversations` 系列；回复由
  `assistant_reply v1` prompt 生成并挂 `llm_invocation_id`，事实卡片（行程状态/行动中心计数）
  由服务端计算随消息落库；关键词给出带人审标注的工具提案；删除对话只删聊天表。
  iOS 对话页已接入（Today 与行程详情入口：列表/消息流/事实卡片/行程卡片直达）；
  会话内执行已接：`POST .../actions` 白名单动作（批准/驳回建议、生成计划、生成报销单）复用
  `proactive_service` 的人审门槛与会签，结果以 ACTION_RESULT 卡片回到对话。
- **当地生活指南（PRD 方向五）**：离线目录（8 国 7 类条目 + 城市贴士）按出行国家与拜访
  城市组装 `GET /v1/trips/{id}/local-guide`；实时推荐/天气以 `data_gaps` 标注为未接入；
  iOS 行程详情新增"当地生活指南"。
- **通知分级（PRD S8-08）**：`NotificationPolicyEngine` 按建议类型与风险等级把通知定为
  P0–P3 并在入队时落库（迁移 `0026`）；Feed 提供分级未读与 `priority` 过滤；iOS Today
  新增通知中心，按等级分组、徽标与标记已读。
- **客户端费用录入**：出行详情新增“记一笔费用”（类别/金额/币种/日期/备注），复用已有费用
  API 与幂等键；保存后刷新预算与实际费用。
- **求解器基准集与回归（批次 3 的 N3，2026-11-10）**：`instance_family.py` 8 个具名实例
  覆盖七个难度轴（规模/走廊、规模×容量、星形、洲际、窄窗、锁定顺序、夏令时切换日、
  不可行），坐标由真实城市锚点算术插值、零随机源；`test_benchmark_family.py` 38 条回归
  （行为门禁/确定性/金目标）纳入引擎套件（127→165）；`make bench` 升级为全族四类门禁
  （覆盖/能力声明/确定性/金目标）；金目标基线 `regression_baselines.json` 由
  `scripts/gen_regression_baselines.py` 生成（`--check` 校验漂移），治理方式与契约样本
  门禁（ADR-0030）一致。实测校准了两条 S2 语义：`solver_budget_seconds` 是解数量预算
  非墙钟；启发式在窄窗/夏令时实例上诚实失败，只有 ortools 可解（`min_solver` 声明入
  门禁）。
- **OR-Tools 规模护栏（ADR-0031，2026-11-12）**：`ORTOOLS_MAX_ELIGIBLE=10`，超出在
  `solve()` 入口拒绝（`SolverFailed`），流水线沿既有兜底链落启发式（`degraded=true`）。
  依据：DFS+GLS 单解成本随 n 指数增长（12 站走廊单次 39s、16 站分钟级），解数量预算
  管不住；同实例墙钟跨日实测差 40 倍（6.2s→253s）坐实"墙钟不可作预算"。引擎套件
  165→168（护栏拒绝/兜底降级/边界尺寸三条）。金目标对超护栏实例记 null。
- **语言与国际化规范（批次 3 的 N2 语言维度，2026-11-12）**：`docs/architecture/i18n.md`
  ——数据面原文存储、契约面英文稳定键（中文永不进协议，`error.message` 唯一例外）、
  解释面 LLM 中文且语言随 prompt 版本追溯、客户端 MVP 中文单语不建假 i18n 骨架；
  时区/DST（`time.md`）与货币（ADR-0014/0019）此前已闭环，N2 至此完成。
- **审批矩阵预留设计（批次 3 的 N1，2026-11-12，ADR-0032 提议）**：现行
  `approval_policies` 已是单步矩阵（`subject_type × min_severity → required_role +
  required_approvals`）；预留 `chain` 有序级次与 `approvals.stage` 的演进路径，
  不破坏迁移不可变与人审门槛；触发条件 = 首个三级审批链的真实租户需求。
  N1 以设计预留形式关闭，不在 MVP-1 实施。

> **批次 3 状态（2026-11-12）**：N3（基准集与回归）、N2（时区/DST/货币/语言）、
> N1（审批矩阵预留设计）全部收口。设计评审 RICE 清单中可在本地完成的事项至此
> 全部落地；§7 剩余项均需真实外部凭证。
- **FX 行情源（§7-8 关闭，ADR-0033，2026-11-12）**：`POST /v1/fx-rates:sync`（ADMIN，
  幂等入队 `fx_rate_sync` 任务）把 Frankfurter（ECB 参考汇率，免钥公开源）的最新快照
  写进组织同一张 `fx_rates` 表：`source=fx-frankfurter`、`as_of=行情日`、行情行
  `created_by_user_id=NULL`；行情没覆盖的币种进任务结果 `missing` 显式暴露，不伪造；
  `GBT_FX_PROVIDER=unavailable`（默认）时任务终态 FAILED。折算与缺口逻辑（ADR-0019）
  零改动，手工录入更 `as_of` 的行天然覆盖行情行（组织口径优先）。契约 86 路径/143
  schema、iOS 契约样本 28 份同步；后端测试 325→334。真实 API 冒烟通过
  （2026-11-11 行情，含 CNY/SGD/JPY 等商旅币种）。


## 7. 仍缺项（非本地代码可闭环）——2026-11-12 按 ADR-0034 逐项收口后仅剩 APNs

1. ~~**真实交通/签证/汇率/天气/航班供应商**~~：**免费开源源已接入（ADR-0034）**——
   天气 = Open-Meteo（免钥，信号拉取 + 指南实时天气，消除 `WEATHER_NOT_CONNECTED` gap）、
   航班 = OpenSky（免钥匿名，FLIGHT_STATUS 信号）、地面交通 = OSRM（`GBT_TRAVEL_PROVIDER=osrm`，
   GROUND 段真实驾车时间，RAIL/AIR/SEA 保持大圆估算诚实标注）、汇率 = Frankfurter（ADR-0033）。
   拉取入口 ADMIN 显式触发；源未配置 503 显式失败。生产规模化前自托管对应开源组件。
2. ~~**APNs/SMTP 生产凭证**~~：**已收口（2026-11-12，ADR-0034 补篇 + 28 轮 TDD）**——
   APNs 代码链路完整（ES256 JWT + HTTP/2 + JWT 50 分钟缓存 + payload 带 suggestion_id）；
   `GBT_APNS_API_BASE` 可指向本地 mock 无凭证联调；**410 Unregistered 自动禁用失效
   设备 token 且通知直接终态**（失效不自愈，不烧重试次数）。SMTP = MailPit 本地闭环。
   剩余为**纯操作步骤**（非代码缺口）：用户在 App Store Connect 生成 .p8（随付费会员
   免费）并配置环境变量；未配置时 inapp 通知中心即兜底通道。
3. ~~**KMS 密钥托管**~~：**免费替代已落地（ADR-0034）**——`GBT_FIELD_ENCRYPTION_KEY_FILE`
   支持密钥文件（Docker secret/挂载文件，优先于环境变量）；自托管 Vault/Infisical 走同一路径。
4. ~~**真实 embedding 凭证**~~：**开源本地模型路径（ADR-0034）**——Ollama（开源）本地跑
   `nomic-embed-text`，`GBT_MEMORY_EMBEDDING_PROVIDER=openai_compatible` 指向
   `http://localhost:11434/v1` 即用；任何失败回退 hash（既有行为不变）。
5. **AT-001~AT-012 按钮级 UI 自动化**：2026-11-09 已补齐最后两个 UI 缺口——计划调整入口
   （`PlanChangeCreate` 客户端模型 + 仓储 + 计划详情「调整拜访」，走真实
   `POST /v1/trips/{id}/plan-changes`）与版本比较页（`PlanDiffView`）。
   **2026-11-09 最终验证：46 单测 + 9 条 UI 用例整轮全绿（598s）。2026-11-25 H2.14 CI #45690696356：154 XCTest 全绿，真实后端 UI automation target 编译成功（未运行 UI 测试）。**
   测试结构（按 8 轮完整套件实证调整）：`testAcceptanceJourneyChain` 单条串联
   **AT-001~006 + AT-010/012**（新建 → 导入 → 规划 → 激活 → 地图/日历/验证 → 费用 → 记录 → 纪要）；
   **AT-007/008** 由 `testPlanChangeAndDiffFlow` 覆盖（取消拜访 → 等重求解 → 版本比较页）；
   **AT-011** 由 `testLaunchBrowseSeedTripAndSyncCenter` 覆盖（逐项判定由 `make e2e` 与
   `test_records_sync_integration`）。拆分原因：链式从纪要 sheet 关闭后立即去计划版本区/切 Tab，
   在本机可复现地找不稳（属测试环境问题），拆开后 9 条用例可各自重试、失败点更近。
   **本机验证状态（2026-11-09）**：45 单测稳定全绿；拆分前 8 条 UI 用例 7 条稳定通过（链式两处 flaky
   已定位并加固）；拆分后 9 条结构的最终整轮验证被外部干扰打断（另一项目 yuzhang 的 xcodebuild
   抢占 Xcode/模拟器、本机 xcodebuild 偶发挂死），建议在空闲机器复跑确认。
   2026-11-09 已把此前的 flaky 定位并加固：`backToTripDetail` 在详情页改为滚回顶部（原左缘滑动
   曾让 XCUITest 桥接挂死）、`executionTimeAllowance` 兜底、文件选择器重试、Excel 用例夹具改在
   launch 前落地、激活等待与稳定用例对齐、全部裸断言补"阶段失守"消息。完整套件连续两轮 8/8。
   剩余：本机 Xcode 偶发构建挂死（`waitForBuildWithBuildLog` / `PruneExplicitPrecompiledModules`）
   属环境问题，遇到时清 `XCBuildData` 缓存重跑。
6. ~~**签证官方数据源与预约渠道**~~：**网页形式兜底（ADR-0034）**——无免费官方 API
   （Timatic 收费）；离线目录保持只读基线，新增 `visa_catalog_overrides` 表（迁移 0031，
   RLS 同款策略）+ ADMIN 维护页 `/v1/admin/visa-catalog.html`（网页增删改覆盖条目，
   `manual_confirmation_required` 强制为真，ADR-0027 语义不变）；删除覆盖即回落基线。
7. ~~**费用深度集成**~~：**开源 OCR + 网页形式财务对接（ADR-0034）**——票据 OCR 用
   开源 Tesseract（可选外部二进制，`POST /v1/expenses:ocr` 只产候选字段不自动建费用，
   未装 503 显式指引安装）；财务系统对接 = `GET /v1/trips/{id}/expenses:export` CSV 导出
   （列头固定、全字段引号转义、公式前缀防注入，ADMIN 专属）。报销单/审批/汇率折算此前已闭环。
8. ~~**汇率行情源**~~：**已闭环（2026-11-12，ADR-0033）**——Frankfurter（ECB 参考汇率，
   免钥）经 `POST /v1/fx-rates:sync` 写入同一 `fx_rates` 表并保留 `source`/`as_of`，
   折算与缺口逻辑不变。管理员手工录入保留为兜底路径。
9. **真实 CRM 适配器**：文件适配器与失败可见性已完成；Salesforce/Dynamics 等凭据、字段映射
   与回执确认（`SUCCEEDED`）需按租户接入。

> 迁移编号以本仓库实际顺序为准（设计文档的 `0008`~`0013` 是未拆批时的规划编号）。
> 本文件随每个里程碑完成后更新，不替代设计文档。

## 2026-11-14 客户端整改进度（审计报告 5.x）

- **5.6 设计系统**：新增 `Features/DesignSystem/DesignSystem.swift`——颜色（分级/严重度/优先级/
  行程状态）、间距、圆角、字体令牌 + `DSBadge` / `DSDataQualityTag` / `DSMetricRow`；客户分级、
  通知优先级、行程状态、日历空档四处手写 Capsule 已收敛到组件。
- **5.2 行程详情分区**：515 行聚合页拆为概览/日程/计划/费用/签证五段；顺带修掉
  "客户导入/当地与记忆"在非概览分区泄漏的问题。
- **信息架构**：行动中心/设置改为标签页根后清理无效的关闭/取消按钮；设置保存原地提示；
  同步中心入口统一走「我的 → 同步中心」，UI 冒烟 AT-011 同步链路同步调整。
- **ADR-0036 本地模式首启体验**：空库首启自动注入示例数据（一次性，`local-demo-auto-seeded`
  标记）；今日页展示即将出发卡片；差旅窗口按出发地时区格式化（设备时区不再把 08:00 显示成
  04:00）；计划列表按详情回算停靠/天数（修复 "0 停靠 / 0 天"）；启动参数覆盖 base URL 时
  隐含 cloud 模式，避免 UI 冒烟连到空本地库。
- **验证**：68 单测全绿；新增 `LocalModeUITests`（不依赖后端的五分区冒烟）通过；
  **1.0(13) 已上传 TestFlight**（含以上全部改动）。

## 2026-11-15 差旅驾驶舱（审计 5.1）

- 新增 `Core/Cockpit/TravelCockpit.swift`：纯函数构建器（行程选择 → 今日时间轴 → 下一站/建议
  离场 → 风险聚合 → 未来 7 天），`TravelCockpitTests` 13 条语义用例（选择优先级、跨天下一站、
  HIGH/MEDIUM/LOW 排序、签证缺口、7 天窗口）。
- 「今日」重构为驾驶舱：英雄卡（倒计时/位置/窗口）+ 今日分区（时间轴/下一站/离场建议）+
  待处理风险 + 需要你决策（主动建议流保留）+ 未来 7 天。时间统一按出发地时区并显式标注。
- 连带修复两个数据正确性问题：
  - `Trip` 的 Codable 漏了 `countries`（encode 与 decode 都没有）→ 本地库/离线缓存丢失目的国，
    签证风险与目的国展示静默失效；已补 encode/decode 并加往返回归测试。
  - `EngineMapping.makePlanDays` 用**设备时区**格式化计划日键 → 跨洲行程日整体偏移一天；
    改为按出发地时区格式化，并新增回归测试（上海 11/17 00:00 = 11/16T16:00Z）。
- 验证：83 单测全绿；`LocalModeUITests` 增加驾驶舱断言与首启通知权限中断处理，通过并附截图。

## 2026-11-21 市场情报引擎 H1 工程进展

- **H1.0 源码审计**：已核对 Customer、Evidence、WorkflowInstance、AgentRun、BackgroundJob、Trip、Visit、Worker 注册、RLS helper、API 装配与 iOS Repository 组合根；详见 docs/review/sprint-h1-code-audit.md。
- **H1.1 领域契约**：已冻结 Workspace、上下文快照、ResearchQuestion、MarketEntity、Insight、Opportunity 与证据关系边界；详见 docs/architecture/market-intelligence-domain-contract-v1.0.md。
- **0032_market_workspace_foundation**：新增 MarketWorkspace、不可变 ContextSnapshot 版本、MarketResearchQuestion、依赖关系、MarketActivityEvent 和 MarketWorkspaceWorkflow；全部新组织表 FORCE RLS，并以 organization_id 复合关系限制跨组织关联。
- **0033_market_entities**：新增 MarketEntity、Alias、WorkspaceEntity、EntityCustomerLink；候选实体与正式 Customer 分离，正式 Customer 只在 Admin 明确确认后关联；域名相同只提示可能重复，不自动合并，跨 Workspace 复用必须显式提供 entity_id。
- **ResearchPlan 整合**：复用现有 ResearchPlan Workflow / AgentRun / BackgroundJob / Evidence，Workspace 可关联多个单次研究；不重复建设检索 Worker 和研究计划主表。
- **API 契约**：已由仓库生成器导出 OpenAPI（107 paths / 182 schemas）并生成 28 份 iOS 契约样本；CI #196 的 Ruff、MyPy、contract-check 已通过。
- **尚未通过的门禁**：CI #196 在 docs-check 阶段发现 0032/0033 未登记，本次已补齐本迁移清单；PostgreSQL migration、全量 pytest、Alembic drift check、E2E 与当前分支 iOS 完整验证仍以最新严格 CI 为准。不得将未执行项宣称为通过。


## 10. 市场情报引擎 H1.3 — Evidence 版本化与 MarketInsight

> 本节记录 `feat/sprint-h1.3-evidence-insights` 叠加分支中的工程实现；不覆盖上文原有 Trip MVP 验收记录。

| 能力 | 实现 | 约束 |
|---|---|---|
| Evidence 兼容扩展 | 迁移 0034 为现有 evidence 增加 published_at、canonical_ref、content_hash、observation、verification_status、quality | 新字段允许 NULL；旧 record_many() 与原唯一约束保持不变 |
| 来源内容版本化 | 新市场来源按规范化来源标识 + 原文 SHA-256 生成 version ref | 同来源同内容幂等；同来源内容改变生成新行；不同来源不会因内容相同被合并 |
| MarketInsight | 组织级、Workspace 级版本化判断记录 | insight_key + version 唯一；生成来源 AgentRun 必须同组织；修订追加新版本 |
| InsightEvidence | 显式 SUPPORTS / CONTRADICTS / CONTEXT 关联 | 同组织复合外键；Evidence 删除受保护；不使用多态 target_id |
| 人工审核 | ACCEPTED / REJECTED 必须由用户动作记录 reviewer 和时间 | 采纳必须至少有一条支持证据，且不能有未解决反驳；同一 insight_key 同时只允许一个 ACCEPTED 版本 |
| 证据不足 | 可通过 insufficient_evidence_reason 明确记录信息缺口 | 不允许将无证据判断采纳为已确认事实 |
| 活动时间线 | 首次保存证据版本、Insight 创建/采纳/驳回追加 MarketActivityEvent | 幂等证据重放不重复产生事件；不提供普通修改/删除事件的 API |

新增 API：
- POST/GET /v1/market/workspaces/{workspace_id}/evidence
- POST/GET /v1/market/workspaces/{workspace_id}/insights
- POST .../insights/{insight_id}:accept
- POST .../insights/{insight_id}:reject

本节代码仍需在 PR #4 分支通过完整 CI 与 PostgreSQL 集成测试后，才能标记为验证完成。当前未声称 E2E、iOS UI 或生产数据库迁移已完成。MarketOpportunity、Trip 关联、iOS Workspace 原生 UI 与 Agent 自动化仍在后续切片。


## 11. 市场情报引擎 H1.4 — Opportunity 与 Trip 行动关联

> 本节记录 `feat/sprint-h1.4-opportunities-trip-links` 叠加分支的实现状态；以 PR #5 最新 CI 为最终验收依据。

| 能力 | 实现 | 约束 |
|---|---|---|
| MarketOpportunity | Workspace 级机会候选、负责人、当前阶段及下一步动作 | 动态行业/机会类型；不替代 Customer 主档 |
| Assessment 历史 | 每次评估写入 MarketOpportunityAssessment 不可变快照，Opportunity 行只保存当前投影 | 每维必须有 value 与 rationale；UNKNOWN 明确保留；证据引用必须属于该 Opportunity；不自动合成成交概率 |
| 机会证据 | MarketOpportunityEvidence 显式 SUPPORTS / CONTRADICTS / CONTEXT | 必须引用当前 Workspace 或其 ResearchPlan Evidence；Evidence 删除受保护 |
| 候选实体关联 | MarketOpportunityEntity 关联当前 Workspace 已纳入的 MarketEntity | 不能跨 Workspace 任意挂实体，不修改 Customer 主档 |
| 人工资格确认 | QUALIFICATION_PENDING → QUALIFIED | 必须有支持证据、无未解决反驳，并记录确认人/时间/理由 |
| 结果闭环 | ACTION_PLANNED → WON / LOST | 只允许人工记录且必须提供实际业务结果说明；DISQUALIFIED 必须提供理由 |
| Workspace–Trip | MarketWorkspaceTripLink 多对多关联现有 Trip，允许解除和重新关联 | 复合组织外键；解除保留审计历史；Workspace 删除不级联删除 Trip |
| 活动时间线 | 阶段变化、评估、机会证据/实体关联、Trip 关联/解除均写 MarketActivityEvent | 领域活动事件不替代 Outbox |

新增 API 包括机会列表/创建/详情、证据关联、候选实体关联、评估、状态迁移、人工资格确认、结果记录，以及 Workspace Trip 列表/关联/解除。

H1.4 当前代码 head 已通过 Backend 严格门禁：Ruff、MyPy、OpenAPI、文档、0035 PostgreSQL migration、Alembic drift 和全量 Backend pytest（416 passed / 1 skipped）。SwiftLint 与 Xcode Build 也已通过；iOS Unit Tests 正在对最新清理提交重新执行。PR #5 保持 Draft，尚未合并或部署。原生 iOS Opportunity UI 尚未实现。


## 12. 市场情报引擎 H1.5 — Research Worker 版本化证据闭环

新增迁移 `0036_market_research_plan_evidence.py`（revision `0036_market_plan_ev`，父 revision `0035_market_opps`），不新增 Evidence 主表、不新增搜索 Provider 或 Worker。

| 能力 | 实现 | 约束 |
|---|---|---|
| Worker 版本化落证据 | Workspace 关联的 ResearchPlan Worker 将搜索标题/摘要写入既有 Evidence，并调用既有来源规范化与 SHA-256 版本键 | source + content 变化产生新 Evidence；同源同内容复用已有 Evidence |
| ResearchPlan 来源归属 | MarketResearchPlanEvidence 关联 Workspace、ResearchPlan Workflow、Evidence、采集 AgentRun、搜索查询与 query SHA-256 | 复合外键跨租户保护；ResearchPlan 必须已关联当前 Workspace |
| 多查询归因 | 同一结果被多条已审阅 query 命中时，一条 Evidence 可以关联多个 query | 唯一键使相同 query 关联幂等 |
| ResearchPlan 详情 | 详情接口合并传统 ResearchPlan subject Evidence 与 Workspace 版本化 Evidence | 旧独立 ResearchPlan 保留原兼容读取路径 |
| 未核验边界 | SearXNG 搜索结果固定写为 UNVERIFIED，保留 snippet、发布日期原值、Provider、Engine、query 与 AgentRun | 不把搜索摘要伪装为全文或已核验事实 |
| 活动审计 | 新 Evidence 版本记录 MARKET_EVIDENCE_RECORDED；每个新 Plan/query 关联记录 MARKET_RESEARCH_EVIDENCE_LINKED | 同内容重放不重复创建 Evidence 事件或关系事件 |

新增集成验收覆盖：相同 Workspace、相同 URL、相同内容跨 ResearchPlan 只形成一条 Evidence；查询归属分别保存；同 URL 内容变化追加新版本；ResearchPlan 详情和 Workspace Evidence 列表均可读取；未核验状态不被抬高。

该切片仍不负责自动抓取全文、事实核验、LLM 综合结论或自动采纳 Insight；这些需要后续 Research Agent/Verification Agent 阶段。


## 13. 市场情报引擎 H1.6 — ResearchQuestion 答案版本与证据审阅

新增迁移 `0037_market_question_answers.py`（revision `0037_market_q_answers`，父 revision `0036_market_plan_ev`），增加：
- MarketResearchQuestionAnswer：每个问题的不可变答案版本、假设、未知项、置信度、证据缺口、来源 AgentRun 与审核记录；
- MarketResearchQuestionAnswerEvidence：明确 SUPPORTS / CONTRADICTS / CONTEXT 关系，引用同组织 Evidence；
- 人工审核接口：答案默认 NEEDS_REVIEW；支持、反驳并存标记 CONFLICTED；只有人工 Admin 接受后，ResearchQuestion 才变为 ANSWERED；
- 版本修订追加写入；新版本被采纳时旧 ACCEPTED 版本转 SUPERSEDED，同一问题至多一个 ACCEPTED；
- acceptance_criteria 中的 independent_sources 在采纳前由后端检查独立来源 host 数量；其它未实现自动判定的标准要求审核说明，不伪装成机器验证；
- 答案 Evidence 只允许来自当前 Workspace 或其关联 ResearchPlan；Service 校验 Workspace 来源范围，数据库复合外键确保答案/问题的组织与 Workspace 归属，以及 Evidence 同组织；
- 创建、采纳、驳回事件进入 MarketActivityEvent。

新增 API：
- POST/GET /v1/market/workspaces/{workspace_id}/questions/{question_id}/answers
- POST .../answers/{answer_id}:accept
- POST .../answers/{answer_id}:reject

该切片只建立证据驱动、可审核的答案工作流；尚未实现 LLM 自动回答/事实核验 Agent，也不自动将 ResearchPlan 产出的摘要采纳为答案。需要最新 CI 的 PostgreSQL 迁移、Alembic drift、全量 Backend pytest 和 iOS 门禁通过后才能验收。


## 14. 市场情报引擎 H1.7 — Research Answer Agent

新增异步答案草拟 Agent，完整复用现有组件：
- API：`POST /v1/market/workspaces/{workspace_id}/questions/{question_id}:draft-answer`；
- BackgroundJob job_type：`market_question_answer_draft`，注册于现有 `KNOWN_JOB_TYPES` 与 `TASK_HANDLERS`；
- WorkflowInstance workflow_type：`market_question_answer`，通过 MarketWorkspaceWorkflow 归属 Workspace；
- AgentRun 记录输入证据 ID 快照、Prompt 版本和最终答案版本；
- 唯一模型入口为既有 LLMGateway；输出有版本化 Prompt/Schema，并记录 LLMInvocation；
- 默认最多选择 24 条当前 Workspace 或关联 ResearchPlan Evidence；支持用户显式限定 evidence_ids；
- 模型只能引用输入证据快照中的 ID，越权/虚构引用由服务端排除；
- 未核验来源不能输出 HIGH confidence；缺少 SUPPORTS 时置信度降为 INSUFFICIENT；
- LLM 降级、输出不可用或无来源内容时产生明确 evidence_gap，不编造事实；
- 生成的答案版本始终 NEEDS_REVIEW / CONFLICTED，不自动采纳，不把问题标记为 ANSWERED；
- 相同问题、Prompt 版本、Evidence 快照的在途任务使用 dedupe key 复用。

新增 PostgreSQL 集成测试覆盖任务排队与去重、LLM Gateway 输入契约、来源 ID 白名单、未核验来源置信度上限、AgentRun/LLMInvocation 追溯、问题不被自动采纳及无证据时的显式缺口。

H1.7 不新增迁移和 Evidence 主表；也未实现全文网页抓取、独立来源核验 Agent、Research Plan 自动扩展或 iOS 原生 Agent 状态/审核界面。必须在本分支完整 CI 通过后才可验收。


## 15. 市场情报引擎 H1.8 — 用户选定来源的全文提取与派生证据链

H1.8 在 H1.7 Research Answer Agent 的基础上补齐一段严格受控的“搜索摘要 → 原始网页提取”链路，但**不把网页抓取视为事实核验**。

- **用户意图边界**：只有用户明确对 Workspace 中某条 `WEB_SEARCH_RESULT` 调用 `POST /v1/market/workspaces/{workspace_id}/evidence/{evidence_id}:extract`，才创建异步任务。搜索 Worker 不会自动抓取所有结果；其他 Evidence 类型、被驳回来源、跨 Workspace 来源均不能触发。
- **安全 Provider**：新增 `SafeHttpResearchPageProvider`，默认 `unavailable`（关闭）。显式设置 `GBT_RESEARCH_PAGE_PROVIDER=safe_http` 后才开放；只允许 HTTP 80 / HTTPS 443，禁止 URL 凭证；每一跳重定向都重新校验 URL 与 DNS；DNS 返回的全部地址都必须是公网地址，socket 直接连接已校验 IP，TLS 仍用原域名验证证书/SNI；最多 3 次重定向并禁止 HTTPS 降级；最大读取 2 MiB（配置上限 4 MiB）、只接受 HTML/XHTML/纯文本、10 秒默认超时。
- **数据留存**：不保存整页 HTML 或全文副本。提取后仅保存受限正文摘录（默认 12,000 字符，上限 20,000）以及规范化全文的 SHA-256 和字符数；来源元数据、抓取时间、最终 URL、提取器版本独立保留。全文哈希不是内容正确性证明。
- **版本与血缘**：新增 `MarketEvidenceDerivation` / 迁移 `0038_market_evidence_derivations`，通过 organization + workspace + workflow + AgentRun + source Evidence + derived Evidence 复合外键保存只追加的派生关系；FORCE RLS；应用角色不能 UPDATE/DELETE/TRUNCATE。
- **执行可靠性**：复用既有 WorkflowInstance、MarketWorkspaceWorkflow、BackgroundJob、AgentRun、TASK_HANDLERS、Job retry/DLQ。成功、失败、重试耗尽进入 MarketActivityEvent；API 可读取任务状态；相同来源内容与提取器版本使用 dedupe key。
- **事实状态不升级**：抓取结果固定写入新的 `WEB_PAGE_EXTRACT` Evidence，`verification_status=UNVERIFIED`；原始搜索摘要 Evidence 不被覆盖。后续独立来源比对与事实核验属于 H1.9，不在 H1.8 的完成范围。
- **新增测试**：纯离线 Provider 测试覆盖 URL/DNS/重定向 SSRF、安全端口、HTTP 429 可重试、404 终态、媒体类型/响应大小、隐藏内容剔除、正文截断与全文哈希；PostgreSQL 集成测试覆盖用户触发、Evidence 原文保留、异步任务执行、派生关系及状态读取。

**当前验证限制**：本次代码已提交到 `feat/sprint-h1.8-source-page-extraction`，新增数据库迁移 `0038`、API、Worker 与测试；还未在当前执行环境运行 Python/真实 PostgreSQL，也未完成本分支 GitHub Actions。不得将本切片标记为已通过 CI 或已部署。生产环境默认关闭网页抓取 Provider。


## 17. 市场情报 H1.9 — Claim-level Verification Agent

H1.9 在 H1.8 的 Evidence 版本和 H1.7 的答案版本上构建原子主张核验，不把“LLM 认为有支持”当作事实认证。

- **显式运行边界**：用户对某一答案版本显式触发 `POST /v1/market/workspaces/{workspace_id}/answers/{answer_id}:verify-claims`。任务只读取该答案版本已关联的 Evidence 快照；不会自动搜索、抓取或扩展来源范围。
- **领域对象**：新增 `MarketClaimVerificationRun`、`MarketClaim`、`MarketClaimEvidence` 与迁移 `0039_market_claim_verification`。保存答案版本、Workflow、AgentRun、输入摘要、原子主张版本、每条主张与 Evidence 的关系、来源 host/content hash/verification status 快照。
- **Agent 职责**：拆分 FACT / ESTIMATE / OPINION / FORECAST / INFERENCE；逐条输出 SUPPORTS / CONTRADICTS / CONTEXT；必须引用输入 Evidence ID。服务端丢弃虚构 ID、重复 ID、非法关系和空白主张。
- **确定性重算**：程序重新计算 PROVISIONAL_SUPPORT / POTENTIAL_CONTRADICTION / CONFLICTED / INSUFFICIENT，不直接采用模型置信度。只出现支持关系也仅是待审核的暂定支持。
- **来源独立性**：记录精确 host、内容哈希、来源核验状态；同 host / 重复 hash 会标注；不同 host 只叫 DISTINCT_HOST_UNCONFIRMED。`confirmed_independent_source_count` 数据库约束固定为 0，Agent 不得自动声明来源独立。并同步修正 H1.6：答案级 `independent_sources` 先按 host + 内容指纹聚类为候选来源组，达到数量仍必须管理员人工核查出版方所有权/转载关系并填写审核说明；不会自动通过独立性。
- **置信上限**：不输出 HIGH。默认 Evidence 未核验时为 LOW；只有所有支持 Evidence 已 VERIFIED 且存在多个 host 时才允许 MEDIUM，但仍明确说明 host 不等于独立出版方。
- **人工审核**：管理员可采纳/驳回单条主张；只有没有反驳且有 SUPPORTS 关系的 PROVISIONAL_SUPPORT 可进入人工采纳。数据库 CHECK 与列级权限共同禁止直接修改主张正文、范围和证据映射；接受状态必须有 reviewer/time/reason 且无反驳支持。采纳状态不等于 VERIFIED，也不改写原答案版本或 Evidence 状态。
- **数据库不可变性**：`gbt_app` 对 `market_claims` 只能 UPDATE 审核状态、人、时间、理由列；主张正文/范围/类型/核验结论/计数不可改。CHECK 约束要求 ACCEPTED 主张必须为 PROVISIONAL_SUPPORT、至少一条 SUPPORTS、零 CONTRADICTS，并具备非空审核理由；只追加 Evidence 关系仍禁止 UPDATE/DELETE/TRUNCATE。
- **可靠性**：复用 BackgroundJob、WorkflowInstance、MarketWorkspaceWorkflow、AgentRun、LLMInvocation、幂等入队与 retry/DLQ；同一答案/提示版本/证据内容快照可复用完成的结果。
- **新增验收测试**：覆盖支持与反驳冲突、不同 host 不能证明独立、UNVERIFIED 不升级、虚构 Evidence ID 排除、人工审核与原答案状态不变、无 Evidence 不可启动。

**当前验证状态**：代码与迁移已提交至 `feat/sprint-h1.9-claim-verification-agent`，尚未完成最新 GitHub Actions；在 CI 全绿前不得声称 H1.9 已验收或迁移已部署。


## 2026-11-22 市场情报引擎 H2.0 — Workspace context-aware Research DAG

- 在现有 ResearchPlan Planner 输入中加入 Workspace 名称、目标和当前采纳的 ContextSnapshot；按 Workspace 行锁读取，确保规划输入与上下文版本一致。`EXTERNAL_ONLY` 仍然禁止读取 Trip / Customer 内部记录，但不丢弃用户主动提供的 Workspace 研究背景。
- Planner context 不在 AgentRun 通用输入日志中复制原文；持久化 snapshot ID、版本和 SHA-256，并将上下文来源摘要记入 ResearchPlan Evidence。上下文指针无对应当前快照时，拒绝启动规划。
- Research Planner Prompt 升级到 v2，结构化输出研究图节点（问题、优先级、验收标准、预期证据和依赖 key）。服务端对 LLM 输出进行数量、类型、key、边引用和 DAG 校验；循环边不写入数据库，并显式返回 planning warning。
- 研究图节点物化为现有 `MarketResearchQuestion`，使用 `source=AGENT`、`generated_by_run_id` 和 `planner_question_key` 追溯生成运行；依赖写入现有 `MarketQuestionDependency`，不把依赖混同为 parent/child 层级。
- 新增 `0040_market_research_graph`：为问题节点增加预期证据和 Planner 运行来源字段、同组织复合外键、节点 key 唯一约束及来源字段成对约束。
- 新增 `GET /v1/market/workspaces/{workspace_id}/research-graph`，返回拓扑顺序、依赖边、就绪问题和阻塞状态；新增依赖 CRUD，服务端以 Workspace 行锁串行化写入并拒绝自依赖、跨 Workspace 引用和循环依赖。
- **验证状态：** 已提交到 `feat/sprint-h2.0-research-dag-orchestrator`；真实 PostgreSQL 集成用例、OpenAPI / iOS 契约、Alembic drift、全量 Backend pytest 和 iOS 门禁须以该分支最新 CI 为准。当前不声称 H2.0 已验收或已部署。

## 2026-11-22 市场情报引擎 H2.9 — Claim Impact Intelligence

- 新增只读 `GET /v1/market/workspaces/{workspace_id}/claim-impact-report`，通过 `MarketClaimEvidence` 与 `MarketInsightEvidence` / `MarketOpportunityEvidence` 的精确 Evidence ID 关联识别可能受影响的下游市场判断与商业机会。
- 最新主张仍待审核、存在冲突/证据不足时，报告提示关联消费者复核；新主张已采纳但消费者仍引用不在最新版本内的旧 Evidence 时，标记旧证据快照。
- 报告不修改任何 Insight / Opportunity / Claim 状态，不推进或回退商机阶段，不自动撤销人工决策；不使用语义相似度推断依赖。
- 查询按 organization + Workspace 隔离，并设置 200 条主张谱系、5000 条历史主张和 250 条影响关系的上限；截断时返回标记。
- **验证状态：** 代码和集成测试已提交至 `feat/sprint-h2.9-claim-impact-intelligence`；最新 GitHub Actions 为最终验收依据。该分支保持 Draft PR，不代表已合并或已部署。


## 2026-11-27 H2.22 — Appointment Recovery Agent（首个确定性切片）

- 航班运营事件通过 ADR-0044 完整性校验并产生预约影响后，确定性 APPOINTMENT_RECOVERY planner 按拜访状态生成恢复动作：错过预约窗口、取消/备降导致时间未定、交通链不完整、预约窗口缺失及仍在窗口但缓冲被消耗。
- 每项动作保留 Visit / PlanStop、计划/预计到达、延误分钟和判定状态；缺失的客户可用时段、联系人、客户时区或实时交通数据作为明确输入缺口。
- 复用既有 WorkflowInstance + AgentRun 持久化；与首次生成的 FLIGHT_STATUS_ALERT 同一事务写入，并在 ProactiveSuggestion Evidence 中引用。扫描去重命中不会重复创建 AgentRun。
- 不新增迁移和 API：恢复简报随现有 Suggestion proposed_action.params.recovery_brief 返回，recovery_agent_run_id / recovery_workflow_id 指向完整审计记录。
- 安全边界：不推断替代时间窗口；不生成假客户消息；不修改 Trip / Visit / PlanVersion / PlanStop / PlanTravelLeg / FlightSegment；不订票、不改签、不联系客户。后续执行必须取得客户确认的可用窗口并经过独立审批。
- 本切片的 PostgreSQL 集成测试覆盖 AgentRun/Workflow 血缘、无虚构时间、无外部动作与计划不变性；最终验收以当前 main 的 GitHub Actions 全绿为准。


### 2026-11-27 H2.22.1 — Appointment Recovery fail-closed integrity hardening

- Recovery planner 只在传播标记严格为布尔 `true` 且逐站快照无结构冲突时返回 `NO_RECOVERY_ACTION_REQUIRED`。
- 将受影响 / 错过 / 未评估 Visit ID 与逐站影响记录交叉核对；缺行、重复冲突、未知状态、非法延误值均生成明确复核动作。
- 无 ACTIVE 计划、航段绑定失效等没有站点行的早退评估，转为 trip-level 影响链复核，而不是被误报为“无需恢复”。
- Agent 版本更新为 `appointment-recovery-v1.1`，schema `1.1`；无数据库迁移、无自动计划/预订/外部沟通操作。


## 2026-11-27 H2.23 — Appointment Recovery Decision & Resolution Lifecycle

- 复用现有 VisitFollowUp，不新增通用任务表：新增来源 APPOINTMENT_RECOVERY，每项动作以 AgentRun ID + action index 精确定位；trip-level 动作不作为任意 Visit 的待办。
- Recovery suggestion 进入原有 follow-up feed，只有出差人 ACCEPT 后才进入 Action Center；DISMISS 保留既有审计。接受后继续使用 OPEN → IN_PROGRESS → COMPLETED / DISMISSED 状态链。
- 服务端校验 AgentRun、WorkflowInstance、来源 ProactiveSuggestion 的三方引用和组织/Trip/Visit 归属；决策时锁定 AgentRun，原有唯一 source_key 防止重复受理。
- iOS 展示恢复来源、优先级、原因和缺失输入。不改变正式行程，不联系客户、不订票、不自动改期。
- 数据库迁移 0051_recovery_follow_ups 仅扩展现有 VisitFollowUp 来源约束，不新增实体表。


## 2026-11-27 H2.24 — Evidence-backed Appointment Recovery Reassessment

- 新增 `POST /v1/visit-follow-ups/{id}:reassess`：仅允许 OPEN/IN_PROGRESS 且来源为 APPOINTMENT_RECOVERY 的已接受跟进项进入重评。
- 服务端重新校验原始 AgentRun、Workflow、ProactiveSuggestion、原航班事件及内容摘要；必须找到同一机票段（替代航班动作则要求用户显式指定已 BOOKED/TICKETED 且绑定当前 ACTIVE 计划的替代航班）晚于原事件、仍处于有效期的最新 FlightOperationalUpdate。
- 使用现行确定性 external_impact_service 对当前 ACTIVE PlanVersion 重新传播；缺 ETA、传播不完整、航班绑定或计划版本不一致一律输出 REVIEW_REQUIRED / data_gaps，不产生计划变更提案。
- 客户预约窗口由出差人提交 IANA 时区、起止时间、确认方式和可选外部参考编号；只保存用户陈述元数据，不上传邮件/消息正文、不采集客户联系方式，Evidence 标记 PARTIALLY_VERIFIED / externally_verified=false。
- 原评估、新航班事件、当前计划传播结果、客户窗口陈述及重评结果分别形成 Evidence，SHA-256 绑定规范化快照；WorkflowInstance / AgentRun 记录前后评估、输入摘要和差异。
- 仅在证据完整且预计到达满足所提供的客户窗口时返回 Plan Change 建议（CHANGE_VISIT_TIME + base plan/trip version）；不会调用 Plan Change 服务，不修改 Visit / Trip / PlanVersion / PlanStop / FlightSegment，不完成 FollowUp，不联系客户或改签。
- 新增 REASSESSED 事件（迁移 0052_recovery_reassessment_events）；跟进 Feed 显示最新重评摘要。相同输入摘要在同一 FollowUp 下语义去重。

### 2026-11-27 H2.24.1 — Customer Appointment Timezone Integrity

- 客户窗口的 `start_at` 与 `end_at` 分别按声明的 IANA 时区核验 UTC offset；允许跨 DST 边界使用不同 offset，拒绝不匹配 offset 和 DST 不存在的本地时间，不静默修正时间。
- 回归测试覆盖合法 DST 跨越、开始时间 offset 错误、DST 跳时段及结束时间 offset 错误。
- 不改变 API 字段结构，不新增数据库迁移；决策依据登记在 ADR-0048。
- 本轮未执行本地测试或 CI；GitHub 对本轮提交尚未返回状态检查，测试结果待验证。

### 2026-11-27 H2.24.2 — Appointment Recovery → Plan Change end-to-end bridge

- iOS FollowUp 工作区新增“提交计划变更”入口，复用既有 PlanRepository / Plan Change API；提交前重新读取 Trip，核对建议的 ACTIVE Plan ID 与 Trip Version。
- `PlanVersionDetail` 显式解码 `trip_version`；iOS 在 Job 结果读取、Diff 就绪与人工激活前都核对候选计划的 Trip Version 与本次 Plan Change / 当前 Trip Version 一致，服务端激活仍是最终裁决。
- 请求携带 `recovery_follow_up_id`；服务端对 APPOINTMENT_RECOVERY 来源重新解析最新成功的 Appointment Recovery Reassessment AgentRun / Workflow，核对租户、Trip、Visit、建议决策、数据缺口、基础版本及窗口时间的 UTC 瞬间完全一致，拒绝篡改和过期建议。
- 提交后沿用现有 BackgroundJob；iOS 可查询任务、读取新 PlanVersion、拉取相对基础计划的 Diff。只有 FEASIBLE/OPTIMAL、无未排拜访、草稿状态及 Diff 完整时开放人工激活；激活前再次读取 Trip 和 Plan，服务器仍做最终并发/策略校验。
- 规划任务失败或取消时，客户端可在当前已提交的 Visit 输入上重新排队求解，不重复写入时间窗；不会自动激活、订票或联系客户。
- Plan Change 先锁 Trip；Visit 创建/修改/删除统一 Trip → Visit 锁顺序。Workflow 保存 FollowUp 关联与变更后的 Trip Version；无新增数据库迁移。失败任务通过原 Workflow 的 `:retry` 端点重新入队，更新 `WorkflowInstance.job_id` 并追加有界重试历史，不再产生只存在于客户端内存里的孤立 Job。
- 后端集成测试新增伪造时间窗口、有效提交、重复/过期版本拒绝及 Workflow 血缘断言；iOS 增加计划变更请求 wire-contract 单测。
- **验证状态：** 代码与测试已推送 main；本环境未运行 PostgreSQL 集成测试、Swift XCTest 或 Xcode build，GitHub 当前未返回可用的状态检查。不得视为 CI 通过。
- 后端进一步 fail-closed：计划变更提交时验证原航班事件仍为该航班段最新事件、内容 SHA-256 未变、外部信号仍有效；基础计划必须为 ACTIVE 且其 `trip_version` 与当前 Trip Version 一致。
- 计划变更提交进一步重算 AgentRun `input_snapshot` SHA-256，并验证客户窗口陈述 Evidence、重评结果 Evidence 的 payload hash 与关键字段/Workflow 血缘；新增“Evidence payload 被篡改但旧 hash 未变时拒绝提交”的集成回归场景。
- 预约时间建议保留客户本地 UTC offset，并在 API/iOS 模型中传递 IANA timezone；iOS 日期显示和两个提交请求均按客户时区编码。API 契约 JSON/YAML 与独立 FollowUp 样本同步更新。
- 回归场景新增：重评信号过期后提交 409；Trip Version 刷新后仍引用旧 ACTIVE PlanVersion 提交 409；导入批次原始 Visit 插入同样遵循 Trip 行锁。

### 2026-11-27 H2.25 — Trip Risk & Recovery Case Aggregate

- 新增 TripRiskCase / TripRiskCaseEvent 与迁移 0053；Case 对主动建议和拜访 FollowUp 做稳定去重投影，FollowUp 通过 AgentRun 输入中的 source suggestion ID 回链到同一风险；独立 FollowUp 单独成案。来源表仍是各领域事实真相，不复制或接管业务操作。
- 新增列表、事件时间线、显式对账和人工状态转换 API；Case Version 乐观并发保护，所有状态变更追加带 `case_version` 的事件。事件表由数据库触发器拒绝 UPDATE，应用角色撤销 UPDATE / DELETE。新来源证据到达时系统自动重开已关闭 Case，并重新按来源状态进入 ACKNOWLEDGED / IN_PROGRESS；不允许人工无依据重开。
- RESOLVED 只接受当前 Trip Version 下的 ACTIVE Plan 重新验证、全部相关 FollowUp 完成、Trip 已关闭或显式人工确认；DISMISSED 只接受全部相关 FollowUp 已驳回或全部来源建议已驳回确认误报，两组依据不可交叉使用。
- 后台按 LOW 24h / MEDIUM 4h / HIGH 30m / CRITICAL 10m 复核；HIGH / CRITICAL 超期且仍未关闭时自动 ESCALATED。
- 升级通知在同一事务写入既有 Notification 队列，按用户通知偏好静音、按风险类型/等级映射 P0/P1/P2/P3，并以 Case ID + Version 去重；投递复用 Notification Worker。
- 主动建议批准/驳回、FollowUp 创建/更新和后台主动扫描周期触发聚合对账；不自动联系客户、不订票/改签、不改写正式行程或 ACTIVE Plan。
- 独立的人工/现场 FollowUp 进入 COMPLETED / DISMISSED 终态时，其独立风险 Case 会同步 RESOLVED / DISMISSED；若 Case 同时关联主动建议，则关闭依据还必须覆盖关联建议状态，不能因一个子任务完成就关闭全部来源风险。
- API 与 OpenAPI JSON/YAML 同步更新；新增 PostgreSQL 集成测试覆盖跨源合并、幂等对账、复核升级、过期 Version 冲突、关闭依据和来源证据更新后重开。
- **验证状态：** 代码、迁移、API 契约与测试已推送 main；本环境未运行 PostgreSQL 迁移/集成测试、Ruff、OpenAPI 生成器或 CI。GitHub 当前状态检查需以最新 commit 的实际 Checks 为准，不视为验收通过。


### 2026-11-27 H2.25.1 — Trip Risk & Recovery iOS Workspace

- 新增 iOS TripRiskCase / TripRiskCaseEvent / Reconciliation / Transition wire models，事件模型完整保留服务端单调递增的 `case_version`；风险和事件契约样本纳入 `scripts/gen_ios_contract_samples.py`，由 OpenAPI 样本驱动 XCTest 解码门禁。
- 新增 iOS GET 风险列表、GET 事件、POST 来源核对、POST 人工状态转换的 Endpoint 与 Repository；请求字段使用统一 snake_case 编码，所有写操作携带 Idempotency-Key，转换请求携带 `expected_version`，保持服务端乐观并发语义。
- 行程概览新增“风险与恢复工作台”：按活动/全部/已结束筛选，查看严重级别、下一次复核、来源引用、证据引用和完整追加事件时间线。
- 人工处置表单根据当前状态只展示可用转换；等待外部必须设置未来复核时间；解决/驳回必须选择关闭依据并填写审计说明。服务端仍重新验证依据和来源状态，客户端不直接关闭数据源、不联系客户、不订票或修改行程计划。
- 风险工作台不缓存状态数据；切换账号、API 地址或运行模式时通过 AppEnvironment 当前 Repository 访问最新身份配置。Local-first 尚未纳入风险源表，因此显式返回“需联网/云端模式”，不伪造本地风险视图。
- **验证状态：** 新增 9 项 Trip Risk 模型、端点、编码及状态映射 XCTest；更新 OpenAPI 样本生成器。当前执行环境没有运行 macOS Xcode / SwiftUI 构建、iOS XCTest 或真实后端集成测试；不得视为构建通过、CI 通过或已部署。以最新 main 的实际 GitHub Checks 和后续 Xcode 运行结果验收。

### 2026-11-27 H2.25.2 — Trip Risk iOS chronology and concurrency hardening

- 风险事件时间线改为按服务端单调递增的 `case_version` 排序；`created_at` 仅作为相同版本下的稳定次序辅助字段，避免数据库时间戳精度碰撞导致审计顺序错乱。
- 工作台列表和详情页刷新加入请求代次保护，较早发起但较晚返回的响应不能覆盖新请求结果；详情页刷新与状态转换互斥，避免正在处置时被并发刷新覆盖。
- 详情时间线最多展示最近 200 条；当接口返回的窗口已不包含首个 Case Version 时，明确提示仍有更早历史未加载，不把截断数据表述为完整历史。
- 工作台区分首次加载、真实空状态和加载失败；加载中显示进度，加载失败时显示不可用状态，不误报“暂无风险”。
- 关闭依据改为与后端六种 Literal 值一一对应的 Swift 强类型枚举；处置说明在客户端限制为 3–2,000 个 Unicode 标量，与 Pydantic 字符长度约束对齐。
- 新增 XCTest 用例，覆盖事件因果顺序及关闭依据 wire enum；Trip Risk 契约测试总数为 11 项。

**验证状态：** 代码已推送至 `main`。当前 HEAD 的 GitHub combined status 为空，GitHub Check Runs 返回 `total_count=0`；这表示目前没有可报告的 CI 检查结果，不代表通过。当前执行环境为 Linux，无 `xcodebuild` / iOS Simulator；本轮未执行 Swift XCTest、SwiftUI 构建、后端 PostgreSQL 集成测试或迁移。生产验收仍须在 macOS CI 与真实 PostgreSQL 环境完成。


### 2026-11-27 H2.25.3 — Trip Risk audit sequence and wire compatibility

- iOS TripRiskCase.resolutionBasis 改为开放字符串读模型，不再复用仅用于人工命令输入的六值枚举；因此服务端系统关闭依据（如 SOURCE_SUGGESTION_DISMISSED）和未来新增审计值不会导致整个风险列表解码失败。详情页显示已知关闭依据的本地化名称，未知值保留可读回退。
- 新增 iOS 契约回归测试，直接把系统关闭依据注入服务端 Case JSON 并验证完整解码。
- 新增迁移 0054_trip_risk_event_sequence_guards：对 case_version 增加正数 CHECK 与 (organization_id, trip_id, case_id, case_version) 唯一约束；若历史数据存在重复/非法版本，迁移明确失败，不改写审计历史。
- 数据库 append-only 触发器现在拒绝直接 UPDATE/DELETE；针对 Trip/Case 父记录的显式删除，保留既有 FK ON DELETE CASCADE 行为（嵌套 FK 触发器上下文允许级联删除），应用角色仍无 UPDATE/DELETE 权限。后端验收新增应用角色删除拒绝、重复事件版本拒绝断言；Trip 清理路径会覆盖级联兼容，但仍需真实 PostgreSQL 运行确认。
- **验证状态：** 本轮为代码与迁移推送；当前执行环境未运行 PostgreSQL 迁移/集成测试、Ruff、OpenAPI 样本生成、macOS Xcode 构建或 XCTest。不得视为通过 CI 或已部署。生产验收需先应用 0054，再运行 services/api/tests/test_trip_risk_cases.py 和 iOS TripRiskContractTests。

### 2026-11-27 H2.26.1 — ExternalSignal → Trip Risk evidence projection

- Trip Risk 对账现在直接读取当前有效的 ExternalSignal，匹配 Trip UUID 与行程覆盖国家；按 observed_at、valid_from、valid_until 使用同一对账时钟过滤，避免把未来或已失效的信号误当作当前风险。
- Signal-backed Case 使用稳定的 external_signal:{signal_id} 身份；如果已有主动建议通过 proposed_action.params.signal_id 指向该信号，则把建议与跟进来源合并到同一个 Case，避免建议重新生成时产生重复风险工单。已有旧版 suggestion:{id} Case 会优先保持原身份。
- 每个 Signal 留存 Provider、类型、主体、观察/有效时间、去重键和 payload 快照 SHA-256；另存影响评估 SHA-256。天气评估追加 ACTIVE PlanVersion、精确 Place/时间窗匹配的 PlanStop；航班运营事件追加 FlightOperationalUpdate、机票段、当前计划绑定、拜访影响与交通段引用。
- OpenSky 位置/速度/高度快照不会单独进入航班风险队列；即使该 Signal 已被主动建议域包装为 FLIGHT_STATUS_ALERT，只要缺少服务端规范化 FlightOperationalUpdate 引用，Risk 聚合会同时排除原始 Signal 与其关联 Suggestion，防止绕过来源门禁。原建议仍留在独立的人工核验建议域。只有具备规范化 FlightOperationalUpdate 服务端引用的航班信号才进行运营影响评估；即便运营事件完整性校验失败，也只形成待核验风险，不推断延误或预约损失。
- VISA_POLICY_CHANGE 与 FX_VOLATILITY 当前只记录可信来源身份和待人工核验状态；没有完成确定性规则和政策/汇率影响评估前，不声称签证结论或财务损失。
- iOS 风险详情新增“行程影响评估”，展示来源类型、评估状态、受影响/错过预约数量、计划版本与评估解释；来源和证据类型增加本地化标签。
- 新增 PostgreSQL 集成测试：天气信号与同一 PlanStop 精确地点/时间窗重叠时，必须并入已引用该 Signal 的建议 Case，生成唯一 Case、可追溯计划证据并在重复扫描时保持幂等；另验证 OpenSky telemetry 不会被提升成航班风险。
- **验证状态：** 代码和测试已推送 main，但当前工作环境不能访问 GitHub 工作区/运行项目依赖，尚未执行 PostgreSQL 迁移、test_trip_risk_cases.py、Ruff、Xcode 构建或 XCTest。GitHub Checks 必须以最新 HEAD 的实际结果为准；本轮不能视为 CI 通过或生产验收完成。
### 2026-11-28 H2.26.2 — Recovery Readiness Intelligence

- Trip Risk 对每个 Appointment Recovery Suggestion 做只读恢复就绪度投影，核验 Suggestion → APPOINTMENT_RECOVERY WorkflowInstance → AgentRun 的来源 Suggestion、Trigger、Signal、Trip、Workflow、Agent/Schema version、运行成功状态，以及 AgentRun output 与原始 recovery_brief 的规范化 JSON 完全一致。
- 每个 Recovery Brief action 按 `source_index` 与 `source_key = APPOINTMENT_RECOVERY:{agent_run_id}:{source_index}` 精确匹配 VisitFollowUp；拒绝重复索引、错误来源、错误 Visit、缺少人类确认记录或状态不合法。输出等待人工决策、等待执行、处理中、部分接受、重新评估、人工复核等状态及逐项计数。
- Recovery Brief 的 plan/booking/customer contact/message/candidate window guardrails 均做服务端再次检查；每个动作必须保持空的候选窗口且客户消息未起草。生成 Brief 不代表执行或完成。
- 对已接受的恢复 FollowUp，进一步关联 Appointment Recovery Reassessment Workflow、AgentRun、REASSESSED 审计事件及 Evidence。核验最新航班事件、输入摘要、原恢复 Run 与 action index、当前 PlanVersion、重评决策、Evidence 内容哈希与回执清单；重评证据缺失、被篡改或血缘不一致时失败关闭。
- 客户预约窗口 Evidence 明确保持 `PARTIALLY_VERIFIED` 且 `externally_verified=false`；该出差人陈述不等同于客户独立确认。即使重评结果为 REASSESSMENT_CLEARED，也只投影为待人工关闭，不能自动 RESOLVE Risk Case。
- 重新核对当前有效 Signal 的运营事件与计划版本；来源已失效/更换或当前计划发生变化时，原重评标记为 STALE，须重新评估。计划变更建议始终保持人工提交门槛。
- iOS Risk Case 详情新增“恢复就绪度”区，展示恢复链完整性、动作确认/完成数、FollowUp 状态及重评结果；过期重评显式展示为需重新评估。
- 不新增实体表、不新增数据库迁移，不复制 Appointment Recovery 或 Reassessment 工作流；继续复用现有 WorkflowInstance、AgentRun、VisitFollowUp、VisitFollowUpEvent 与 Evidence。
- **验证状态：** 本轮代码与集成/单元测试已推送 main。GitHub Actions 以最新 HEAD 的 Backend PostgreSQL/pytest 和 iOS Build/XCTest 实际结论为准；在其全部完成前不标记通过或生产就绪。
### 2026-11-28 H2.26.3 — Active Plan input freshness guard

- `PlanVersion.status == ACTIVE` 不再被视为计划输入仍然新鲜的充分条件。Weather/Flight impact assessment 同时核验 `PlanVersion.trip_version == Trip.version`；版本不一致返回 `STALE_ACTIVE_PLAN_INPUT`，不继续读取旧 PlanStop / PlanTravelLeg 计算当前影响。
- 影响快照显式记录 `trip_version`、`plan_trip_version`、`plan_input_current`。Appointment Recovery Brief、WorkflowInstance 与 AgentRun input 都持久化这些字段，Risk Readiness 重新解析当前 Signal 后逐项比较；任何版本变化都会使旧 Brief / Reassessment 过期。
- Appointment Recovery Reassessment 对当前 ACTIVE Plan 的输入版本再做服务端检查；即使数据库生命周期状态仍为 ACTIVE，只要输入版本落后当前 Trip，就增加数据缺口，不生成可提交的计划变更建议。
- 新增 PostgreSQL 集成回归：在真实航班事件和 ACTIVE Plan 已关联后递增 Trip Version，确认旧 ACTIVE Plan 的航班影响返回 `STALE_ACTIVE_PLAN_INPUT`，随后 Risk Case 将旧 Recovery Brief 标记为 `STALE_BRIEF`。
- 无新增数据库迁移；PlanVersion 与 Trip 原有版本字段已经提供必要信息。
- **验证状态：** 代码与回归测试已推送 main；以最新 HEAD 的 Backend Static/Contract/Docs、PostgreSQL migrations、pytest 与 iOS Build/XCTest 实际结论为准。
### 2026-11-28 H2.26.4 — Deterministic Recovery Brief Reproduction & Signal Clock Consistency

- Recovery Readiness 不再只验证 Suggestion.proposed_action.params.recovery_brief 与 AgentRun.output 两份可变 JSON 相互一致；它会基于当前已验证的 FlightOperationalUpdate、ExternalSignal 和 ACTIVE Plan impact snapshot，使用原始 generated_at 重新运行确定性 Recovery Brief builder，并对完整规范化 JSON 做逐字段比对。
- 双份副本同时被改写、单个 action 的 rationale/visit/action code/candidate windows 等与当前影响快照不一致、或其他确定性字段无法重现时，Readiness 返回 INTEGRITY_FAILURE，并给出 RECOVERY_BRIEF_RECOMPUTATION_MISMATCH；算法版本已更新时返回 STALE_BRIEF，要求重新生成，不把历史版本当作当前执行授权。
- 外部 Provider observed_at/valid_from 的未来时间容差集中到 signal_clock_policy.py，统一为最多 5 分钟时钟偏差；Appointment Recovery Reassessment 与 Trip Risk Reconciliation 共用同一常量。valid_until 仍按真实当前时钟判断；超出容差的未来天气/航班信号不会进入当前 Risk Case。
- TripRiskCaseEvent API 时间线按唯一单调递增的 case_version 排序，不再依赖可能发生微秒碰撞的 created_at + 随机 UUID；唯一约束索引同时为该顺序提供稳定数据库访问路径。
- 新增集成回归：同时篡改 Suggestion Recovery Brief 与 AgentRun output 仍需被确定性重建发现；恢复原始值后 Readiness 恢复 VERIFIED；未来 6 分钟的外部天气信号不进入当前 Risk Case；事件 API 返回 case_version 严格倒序。
- 无新增数据库迁移或工作流实体；继续复用原有 ExternalSignal、FlightOperationalUpdate、PlanVersion、WorkflowInstance、AgentRun、VisitFollowUp、VisitFollowUpEvent 和 Evidence。
- **验证状态：** 代码、集成测试与文档已推送 main；以最新 HEAD 的 GitHub Backend Static/Type/Contract/Docs、PostgreSQL Migration、pytest 和 iOS Build/XCTest 实际结论为准。不得在 Checks 完成前标记 CI 通过或生产就绪。
### 2026-11-28 H2.26.5 — Recovery Plan Change Execution & Activation Readiness

- Trip Risk 对每个恢复 FollowUp 读取当前组织/行程范围内的 PLAN_CHANGE Workflow；要求 source、recovery_follow_up_id、Visit、操作类型、原重评建议中的基础 Plan/Trip 版本及客户预约起止时刻一致。时刻比较按具备时区的 UTC instant，而不是要求等价 offset 字符串完全相同。
- Workflow 的 ACCEPTED 只说明计划变更输入已经提交并入队。Readiness 继续校验其 job_id、plan_trip Job 类型、Trip ID、结果 Trip Version，以及 Job 终态和 result.plan_version_id；Job SUCCEEDED 还必须解析同组织/同 Trip 的 PlanVersion，核对 PlanVersion.job_id、version_number 和 trip_version。候选生成时，原基础 ACTIVE Plan 必须仍是当前活动版本；候选已激活时则必须同时满足 PlanVersion.status=ACTIVE 与 Trip.active_plan_version_id 指针一致。
- 明确区分 PLAN_CHANGE_OPTIMIZATION_PENDING、PLAN_CHANGE_OPTIMIZATION_FAILED、PLAN_CHANGE_CANDIDATE_READY_FOR_ACTIVATION、PLAN_CHANGE_ACTIVATED_REASSESSMENT_REQUIRED、PLAN_CHANGE_STALE 与 PLAN_CHANGE_INTEGRITY_FAILURE；证据引用包含 Workflow、BackgroundJob 和结果 PlanVersion。
- 只有 PlanVersion.status == ACTIVE 且 Trip.active_plan_version_id 指向同一版本，才认为人工已激活计划。激活后旧 Reassessment 因 PlanVersion/Trip 输入快照改变而过期，需要在当前计划下重新评估；激活不会自动完成 FollowUp 或关闭 Risk Case。
- Post-activation 最新重评若仍有数据缺口/Integrity Failure，状态优先级保持 REASSESSMENT_REVIEW_REQUIRED / INTEGRITY_FAILURE，不会被计划激活状态覆盖。客户窗口仍是 PARTIALLY_VERIFIED，必须人工处理 FollowUp 与风险关闭。
- 新增真实集成流程：验证计划变更排队 → 注入已完成 Job 及 DRAFT PlanVersion → 对账验证候选计划待激活 → 调用真实 plans/:activate API → 对账验证激活后待重评，期间 Risk Case 与 FollowUp 都不得自动关闭。iOS 新增本地化阶段与候选计划版本号展示。
- 无新增数据库迁移或实体；复用 PLAN_CHANGE Workflow、BackgroundJob、PlanVersion、Trip、VisitFollowUp、Reassessment AgentRun 和现有证据链。
- Recovery Reassessment 的 Evidence Manifest 在 Evidence 写入后再持久化到 AgentRun.output。AgentRun 初始 output dict 已进入 ORM committed snapshot 后，不能再原地追加 evidence_ids；必须基于未修改的初始快照构造独立 final_output 并替换 JSONB 属性，否则 committed snapshot 会一起被原地改写，赋值比较时可能被误判为未变更。集成测试回读数据库，要求 AgentRun.output.evidence_ids 与当前 FollowUp 的三类核心 Evidence + 可选客户窗口 Attestation 行 ID 集合完全一致。
- **验证状态：** 代码、集成测试、iOS 展示与文档已推送 main。以最新 HEAD 的 GitHub Backend Static/Type/Contract/Docs、PostgreSQL Migration/pytest 和 iOS SwiftLint/Build/XCTest 实际结果为准；Checks 完成前不标记通过或生产就绪。

### 2026-11-28 H2.26.6 — Post-activation reassessment & human resolution closure

- Reassessment 现在绑定当前 Trip.active_plan_version_id、真实 ACTIVE PlanVersion、Plan/Trip Version 和重评输入快照；旧 Plan / Trip 版本不匹配时投影 STALE，不允许把历史清洁结果继续作为当前决策。
- Evidence Manifest 从“包含必需 ID”升级为精确集合校验；缺失、额外、重复 Evidence ID 均返回完整性失败。
- 当前 ACTIVE Plan 上重评通过后，即使 FollowUp 仍为 OPEN，也明确投影 REASSESSMENT_CLEARED_PENDING_HUMAN_RESOLUTION。Agent 清洁结果不代替人工完成任务。
- FOLLOW_UP_COMPLETED 对 Appointment Recovery 增加服务端强校验：FollowUp 必须有人工完成者、完成时间和匹配的 COMPLETED 审计事件；最新 Reassessment 必须 VERIFIED 且与当前 ACTIVE Plan / Trip Version 相同。
- 已接受恢复 FollowUp 关联的 PENDING Suggestion 只有在其原 Recovery AgentRun 明确回链、FollowUp 已人工完成、当前重评清洁时才可被覆盖；没有自动把 Suggestion 状态改为 EXECUTED。
- Case RESOLVED 事件记录结构化关闭证据，包括人工完成审计、来源 AgentRun / Suggestion、重评 Workflow / AgentRun / SHA-256、Plan/Trip Version 和 Evidence ID Manifest。
- 无新增迁移或业务实体，复用现有事件与 Evidence 数据。
- **验证状态：** 代码、真实 API 集成测试与 ADR 已更新并推送后，以最新 HEAD 的 Backend 静态/类型/契约/Docs、PostgreSQL migration/pytest、iOS SwiftLint/Build/XCTest 实际结果为准；CI 完成前不标记通过或生产就绪。


- 关闭依据隔离：只要风险 Case 含 Appointment Recovery FollowUp 来源，通用 `PLAN_REVALIDATED` / `HUMAN_ATTESTATION` 就无法绕过 FollowUp 的当前计划重评与人工完成；集成测试覆盖两种绕行请求均返回 422。

- 新版本航班重评前增加显式绑定步骤：激活 PlanVersion 后，出行人必须将机票段重新绑定到该版本的 AIR PlanTravelLeg；无当前版本绑定时系统继续 REVIEW_REQUIRED，不继承或猜测历史绑定。集成测试覆盖人工重绑定与新计划上的重评。

#### H2.26.6 回归加固（2026-11-29）

- 修正激活后最新 Reassessment 已在当前 ACTIVE Plan / Trip Version 上 VERIFIED 且清洁时，旧 PLAN_CHANGE workflow 因历史 recommendation 字段为空而错误覆盖整体状态为 PLAN_CHANGE_STALE 的问题。只有计划指针与版本绑定均匹配时，清洁复评才可作为后续阶段依据；计划激活前的旧复评仍保持 STALE。
- 修正 Suggestion + FollowUp 复合 Case 的提前驳回：建议被驳回且 FollowUp 不再处于活动状态时，不再将复合 Case 自动标为 DISMISSED；必须由人工关闭命令核验全部 FollowUp 审计事件和所有来源 Suggestion 状态。纯 Suggestion Case 的自动驳回行为保持不变。
- 新增回归断言：复合 Case 的 Suggestion 单独被驳回时 Case 仍开放；FollowUp 驳回后在执行完整人工关闭前仍不进入终态；激活后清洁复评必须同时保持候选版本、ACTIVE Plan 指针、Trip Version 的绑定。
- **验证状态：** 修复已推送后，必须以本次 HEAD 的 Backend full PostgreSQL/pytest 与 iOS 全流程 Checks 为准；尚未完成的 CI 不得标记生产就绪。


## 2026-12-06 部署就绪冲刺（Deploy readiness）

- 回归基线（本地实测）：`make lint/typecheck/check/contract-check/docs-check` 全过；
  契约样本无漂移（`ios-contract-check` 重新生成 0 diff）；数据库迁移在 head（0054）。
- **生产部署制品修复三个 blocker**（此前从未真实起过栈，纸面部署）：
  1. `infra/deploy/docker-compose.prod.yml` 挂载 `./initdb`（不存在）→ 改挂共用的
     `../docker/initdb`（gbt_owner/gbt_app 角色 + RLS 前置 SQL 同一份）；
  2. API 绑 `127.0.0.1:8080` 与 DEPLOY_CLOUD.md 的"公网 8080 直连冒烟"矛盾 →
     改 `${GBT_API_BIND:-0.0.0.0}:8080:8080`（默认公网 + token；走反代时设 127.0.0.1）；
  3. 项目名/数据卷与开发栈同名（`gbt-os` / `gbt_os_pg_data`）会互相顶掉 →
     独立为 `gbt-os-prod` / `gbt_os_prod_pg_data`，容器名相应 `gbt-os-prod-{api,worker,db}-1`。
  另：LLM/推送/加密密钥/token 改为 `${VAR:-默认}` 注入（.env 或 secret），bootstrap.sh
  同步更新（容器名、`GBT_API_BIND` 说明、健康等待 60×5s + 失败打日志）。
- 新增 `docs/runbooks/launch-checklist.md`：部署形态选择、一键部署、必须/推荐配置
  （token 轮换、Fernet key、LLM、APNs、SearXNG、SMTP）、验收走查、备份/恢复/升级/探活、
  iOS 发版、安全边界（dev_auth→OIDC、TLS、限流的网关层升级路径）。
- iOS：173 单测全绿；TestFlight 1.0(15) 已归档，上传被 Xcode Apple Account 会话过期挡住
  （"Failed to Use Accounts"），需在 Xcode → Settings → Accounts 重新登录后重跑
  `bash scripts/ios_release.sh --upload`（构建号已就位 15）。
- **验证状态：** 生产栈本地起栈冒烟与后端全量 pytest 的结果见下方补记；GitHub Actions
  在最新 HEAD（86cad7a）Backend PostgreSQL/pytest 与 iOS Build/XCTest 全绿（2026-11-29）。

#### 2026-12-06 部署就绪验证补记

- 后端全量 pytest（真实 PostgreSQL）：**脏库首跑 513 通过 / 2 失败**——失败的两条
  （test_apns_channel 410 禁用、test_flight_segments 恢复重评）单独跑全过，两文件合跑
  可复现失败，定性为共享开发库的历史脏数据污染（此前三周本地冒烟写入），与 HEAD 代码无关
  （CI 同 HEAD 全绿）。`make db-reset` + 迁移到 head 后全量重跑：**515 通过 / 0 失败 /
  1 跳过（4 分 04 秒）**。教训与 2026-11-12 一致：本地共享库定期 `db-reset`，
  依赖全局状态序的用例要圈作用域。
- 生产栈冒烟：镜像构建受本机网络限速（pip 全量重装 ~10 分钟），构建完成后的
  bootstrap 冒烟结果见下一条补记。

#### 2026-12-06 TDD 24 轮与部署 blocker 第二批（R23–R27）

- **R23 APNs 410 用例幂等化**：`dispatch_pending` 按组织认领全部 PENDING（上限 50），
  共享开发库上一轮用例遗留的 PENDING 会让 `claimed == 1` 假失败——净库首跑永远发现不了，
  第二轮全量才暴露。用例现在先清空组织 PENDING 队列独占投递；APNs 文件 10/10 绿。
- **R26 blocker-4**：Dockerfile 从未 `COPY scripts/`，镜像里没有 `seed_dev.py`——而
  DEPLOY_CLOUD 与 bootstrap 都让操作员 `docker exec … /app/scripts/seed_dev.py`。
  全新库 organizations 为空，带 token 冒烟请求 403（身份上下文解析不出组织）。
  修复：镜像补 `COPY scripts /app/scripts`；bootstrap 在冒烟前自动跑 seed_dev（幂等）。
- **R25**：Dockerfile 支持 `PIP_INDEX_URL` 构建参数（本机到 pypi 官方源下载 ortools
  27MB 停滞 30 分钟，清华源数分钟完成）。
- 环境坑记录：本机 OrbStack 上 `docker compose up --build`（buildx bake 路径）会
  无限停滞（CPU 0 秒级），直接 `docker build` 同一 Dockerfile 正常——本机冒烟一律
  先 build 后 up，不上 `--build`。R26 回归测试锁住了 Dockerfile/bootstrap 合约，
  `buildx bake` 停滞属本机环境问题，不影响 VPS（标准 Docker）。
- 部署制品契约测试扩到 15 条（test_deploy_artifacts.py），全部对应会让一键部署
  失败的具体故障模式。

#### 2026-12-06 生产栈冒烟结论（deploy readiness 收口）

- 本机真实起栈（infra/deploy/docker-compose.prod.yml，gbt-os-prod 项目）：db/api/worker
  三容器 healthy，API 启动自动迁移 0054，seed_dev 后冒烟 **health=200 / 无 token=401 /
  带 token=200** 全过；`/v1/health/ready` 返回 `status=ok, migrations=head`。
- 至此生产部署制品经过**真实端到端验证**（此前是纸面部署）：四个 blocker（initdb 路径、
  端口绑定、项目名/卷冲突、镜像缺 seed 脚本）全部修复并有回归测试锁定。
- 可部署判定：VPS 上 `git clone` + `bash infra/deploy/bootstrap.sh` 即可复现本机冒烟路径；
  剩余上线动作（token 轮换、Fernet key、APNs/LLM 凭证）见 launch-checklist §2，
  iOS TestFlight 包待 Xcode Apple Account 会话恢复后上传 1.0(15)。
