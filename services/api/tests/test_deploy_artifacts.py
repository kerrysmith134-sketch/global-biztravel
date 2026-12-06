"""部署制品契约测试（2026-12-06 部署就绪冲刺）。

背景：``infra/deploy/`` 的生产 compose / bootstrap 从未在真实环境验证过，2026-12-06
本地真实起栈时暴露三个 blocker（initdb 挂载路径不存在、API 绑 127.0.0.1 与文档矛盾、
项目名/数据卷与开发栈冲突）。本文件把部署制品当成被测对象，把这类"纸面部署"问题
锁死在 CI 里——每个断言对应一个会让一键部署失败的具体故障模式。

这些测试不需要数据库；compose 渲染校验用 ``docker compose config``（无 docker 时跳过）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
PROD_COMPOSE = REPO_ROOT / "infra" / "deploy" / "docker-compose.prod.yml"
DEV_COMPOSE = REPO_ROOT / "infra" / "docker" / "docker-compose.yml"
BOOTSTRAP = REPO_ROOT / "infra" / "deploy" / "bootstrap.sh"
API_DOCKERFILE = REPO_ROOT / "services" / "api" / "Dockerfile"
DEPLOY_DOC = REPO_ROOT / "infra" / "deploy" / "DEPLOY_CLOUD.md"
LAUNCH_CHECKLIST = REPO_ROOT / "docs" / "runbooks" / "launch-checklist.md"


def _load_compose(path: Path) -> dict:
    import yaml

    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_prod_compose_exists_and_defares_full_stack() -> None:
    """R1: 生产 compose 必须能解析且同时定义 db/api/worker 三个服务。"""
    compose = _load_compose(PROD_COMPOSE)
    services = compose["services"]
    assert {"db", "api", "worker"} <= set(services), f"服务缺失: {set(services)}"


def test_db_initdb_mount_points_to_existing_directory() -> None:
    """R2（blocker-1 回归锁）：initdb 必须挂载真实存在的角色引导 SQL 目录。

    旧的 `./initdb` 相对 infra/deploy/ 不存在——干净 VPS 上首启直接挂空目录，
    gbt_owner/gbt_app 角色不会被创建，迁移必然失败且失败在部署最末尾最难排查。
    """
    compose = _load_compose(PROD_COMPOSE)
    mounts = compose["services"]["db"]["volumes"]
    initdb = next(
        m for m in mounts if ":/docker-entrypoint-initdb.d" in str(m)
    )
    source = Path(str(initdb).split(":")[0])
    resolved = (PROD_COMPOSE.parent / source).resolve()
    assert resolved.is_dir(), f"initdb 挂载源不存在: {resolved}"
    bootstrap_sql = resolved / "01-bootstrap.sql"
    assert bootstrap_sql.is_file(), "角色引导 SQL 缺失"
    sql = bootstrap_sql.read_text(encoding="utf-8")
    assert "gbt_owner" in sql and "gbt_app" in sql, "引导 SQL 必须创建迁移/应用双角色"


def test_api_port_bind_is_env_configurable_public_by_default() -> None:
    """R3（blocker-2 回归锁）：API 端口必须经 GBT_API_BIND 可配且默认公网。

    硬编码 127.0.0.1 会让 VPS 冒烟（http://<IP>:8080）永远连不上；硬编码 0.0.0.0
    又断绝了反代部署的收口路径。默认公网 + token，反代场景用环境变量收紧。
    """
    compose = _load_compose(PROD_COMPOSE)
    ports = compose["services"]["api"]["ports"]
    assert any("${GBT_API_BIND:-0.0.0.0}:8080:8080" in str(p) for p in ports), f"ports={ports}"


def test_prod_stack_isolated_from_dev_stack() -> None:
    """R4（blocker-3 回归锁）：生产栈项目名/数据卷必须与开发栈隔离。

    同名项目会让 `docker compose up` 直接接管开发栈容器；同名数据卷会把生产库
    指到开发数据上——两者都是"本地没问题、上机就炸"的部署事故。
    """
    prod = _load_compose(PROD_COMPOSE)
    dev = _load_compose(DEV_COMPOSE)
    assert prod.get("name") == "gbt-os-prod"
    assert prod["name"] != dev.get("name"), "生产/开发栈不能共用 compose 项目名"
    prod_volume = prod["volumes"]["gbt_pg_data"]["name"]
    dev_volume = dev["volumes"]["gbt_pg_data"]["name"]
    assert prod_volume != dev_volume, f"数据卷同名: {prod_volume}"
    assert prod_volume == "gbt_os_prod_pg_data"


def test_api_healthcheck_and_migration_before_serve() -> None:
    """R5: API 容器健康探针指向 /v1/health，且启动命令先迁移再起服务。"""
    compose = _load_compose(PROD_COMPOSE)
    healthcheck = compose["services"]["api"]["healthcheck"]
    assert "/v1/health" in " ".join(healthcheck["test"]), "健康探针必须打 /v1/health"

    dockerfile = API_DOCKERFILE.read_text(encoding="utf-8")
    cmd_line = next(line for line in dockerfile.splitlines() if line.startswith("CMD"))
    assert "alembic" in cmd_line and "upgrade head" in cmd_line, "API 启动必须先迁移"
    assert "uvicorn" in cmd_line and cmd_line.index("alembic") < cmd_line.index("uvicorn"), (
        "迁移必须先于 uvicorn"
    )


def test_worker_waits_for_healthy_api_and_runs_worker_loop() -> None:
    """R6: worker 必须等 API 健康（迁移完成）后再启动后台循环。"""
    compose = _load_compose(PROD_COMPOSE)
    worker = compose["services"]["worker"]
    depends = worker["depends_on"]["api"]
    condition = depends["condition"] if isinstance(depends, dict) else depends
    assert condition == "service_healthy", f"worker 启动条件: {depends}"
    command = " ".join(worker["command"])
    assert "app.workers.main" in command, f"worker 命令: {command}"


def test_app_env_carries_both_db_roles_for_rls() -> None:
    """R7: 应用/迁移双角色连接都必须显式传入——RLS 生效的前提（角色分层）。"""
    compose = _load_compose(PROD_COMPOSE)
    env = compose["x-app-env"]
    assert "gbt_app" in env["GBT_DATABASE_URL"]
    assert "gbt_owner" in env["GBT_MIGRATION_DATABASE_URL"]
    assert env["GBT_DATABASE_URL"] != env["GBT_MIGRATION_DATABASE_URL"]


def test_secrets_are_env_injected_not_hardcoded() -> None:
    """R8: 敏感配置必须走 ${VAR:-默认} 注入，凭证改动不需要改 compose 文件。"""
    compose = _load_compose(PROD_COMPOSE)
    env = compose["x-app-env"]
    assert env["GBT_API_TOKEN"].startswith("${GBT_API_TOKEN:-"), "部署 token 必须可注入"
    assert env["GBT_LLM_PROVIDER"].startswith("${GBT_LLM_PROVIDER:-"), "LLM provider 必须可注入"
    assert env["GBT_FIELD_ENCRYPTION_KEY_FILE"].startswith("${"), "加密密钥路径必须可注入"
    # 默认值兜底仍然非空（首次部署零配置可用）
    assert env["GBT_API_TOKEN"].split(":-")[1].rstrip("}") != ""


def test_prod_compose_renders_without_error() -> None:
    """R9: `docker compose config` 必须能渲染（变量插值/挂载/构建上下文合法）。"""
    import shutil
    import subprocess

    if shutil.which("docker") is None:
        pytest.skip("docker 不可用（CI 的 static lane 也没有 docker）")
    result = subprocess.run(
        ["docker", "compose", "-f", str(PROD_COMPOSE), "config", "--quiet"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"compose 渲染失败: {result.stderr[-500:]}"


def test_bootstrap_smoke_covers_three_codes_and_matches_compose_names() -> None:
    """R10: bootstrap 冒烟必须覆盖 health/无token/带token 三态，容器名与 compose 一致。"""
    script = BOOTSTRAP.read_text(encoding="utf-8")
    for expected in ("/v1/health", '== "401"', '== "200"'):
        assert expected in script, f"冒烟缺少 {expected}"
    assert "GBT_API_TOKEN:-gbt-os-demo-2026" in script, "冒烟应读注入的 token 而非写死"
    assert "gbt-os-prod-api-1" in script, "种子容器名必须与 compose 项目名一致"


def test_bootstrap_fails_loud_when_api_never_healthy() -> None:
    """R11: 等健康的循环必须有上限并在超时时打印日志退出，而不是无限等待。"""
    script = BOOTSTRAP.read_text(encoding="utf-8")
    assert "seq 1 60" in script, "健康等待必须有上限"
    assert "logs" in script and "exit 1" in script, "超时必须打日志并失败退出"


def test_deploy_doc_matches_compose_container_names() -> None:
    """R12: 部署文档引用的容器名必须与 compose 渲染结果一致（文档漂移门禁）。"""
    doc = DEPLOY_DOC.read_text(encoding="utf-8")
    assert "gbt-os-prod-api-1" in doc
    assert "gbt-os-api-1" not in doc, "残留旧项目名容器引用"
    assert "GBT_API_BIND" in doc, "必须说明公网绑定开关"


def test_launch_checklist_covers_required_ops_sections() -> None:
    """R13: 上线清单必须覆盖部署必改项与安全升级路径。"""
    checklist = LAUNCH_CHECKLIST.read_text(encoding="utf-8")
    for required in (
        "GBT_API_TOKEN",
        "GBT_FIELD_ENCRYPTION_KEY_FILE",
        "scripts/db_backup.sh",
        "OIDC",
        "ios_release.sh",
        "GBT_DEV_AUTH",
    ):
        assert required in checklist, f"上线清单缺少 {required}"


def test_launch_checklist_uses_backup_script() -> None:
    """R21: 运维清单的备份章节必须指向可测试的脚本，而不是裸 pg_dump 命令。"""
    checklist = LAUNCH_CHECKLIST.read_text(encoding="utf-8")
    assert "scripts/db_backup.sh" in checklist, "备份章节应引用 db_backup.sh"


def test_image_carries_seed_scripts_and_bootstrap_seeds_before_smoke() -> None:
    """R26（blocker-4 回归锁）：镜像必须带 seed 脚本，bootstrap 必须先种后冒烟。

    全新库 organizations 为空 → 冒烟的带 token 请求 403（身份上下文解析不出组织）。
    Dockerfile 不 COPY scripts/ 时，文档里的 `docker exec … /app/scripts/seed_dev.py`
    永远执行不了——这是"照文档部署必然失败"的第四个 blocker。
    """
    dockerfile = API_DOCKERFILE.read_text(encoding="utf-8")
    assert "\nCOPY scripts /app/scripts" in dockerfile, "镜像必须包含 scripts/（seed 入口）"
    script = BOOTSTRAP.read_text(encoding="utf-8")
    seed_pos = script.find("seed_dev.py")
    smoke_pos = script.find("== 5. 冒烟 ==")
    assert seed_pos != -1, "bootstrap 必须调用 seed_dev.py"
    assert smoke_pos != -1 and seed_pos < smoke_pos, "必须先种数据再冒烟"
