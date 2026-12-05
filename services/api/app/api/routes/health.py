"""健康检查与就绪探针。

契约（设计文档 v2.0 第 5 章）：``GET /v1/health`` **不要求身份头**——容器编排的健康探针
不该需要业务身份。它只回答两个问题：进程活着吗、数据库连得上吗。数据库不可用时返回
``200 + status="degraded"`` 而不是 5xx，因为"能响应但依赖降级"与"进程已死"是两种不同的
运维信号，混在一起会让探针无法区分。
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import APIRouter
from sqlalchemy import text

from app import __version__
from app.api.schemas import HealthRead, ReadyRead
from app.config import get_settings
from app.db import app_engine

router = APIRouter(tags=["health"])

#: services/api/alembic.ini 的位置——容器 WORKDIR 与本地测试的 CWD 都可能是仓库根，
#: 探针必须按模块自身定位，不依赖启动目录。
_ALEMBIC_INI = Path(__file__).resolve().parents[3] / "alembic.ini"


def _migration_head() -> str:
    """代码侧迁移 head（从迁移脚本目录解析，不连库）。"""
    return ScriptDirectory.from_config(Config(str(_ALEMBIC_INI))).get_current_head()


@router.get("/health", response_model=HealthRead, summary="健康检查")
def health() -> HealthRead:
    settings = get_settings()
    database = "up"
    status = "ok"
    try:
        with app_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 —— 探针必须把任何连接失败都转成降级信号
        database = "down"
        status = "degraded"
    return HealthRead(
        status=status,
        env=settings.env,
        version=__version__,
        database=database,
        time=datetime.now(UTC),
    )


@router.get("/health/ready", response_model=ReadyRead, summary="深度就绪探针（含迁移版本）")
def ready() -> ReadyRead:
    """部署门禁：进程活着 + 库连得上 + **schema 迁移到代码 head** 才算 ready。

    ``migrations`` 三态：head（与代码一致）/ behind（库落后，流量进来前必须拦）/
    unknown（连不上或 alembic_version 不可读）。任何失败都 200 + 降级字段，
    与 /v1/health 同一探针哲学。
    """
    settings = get_settings()
    database = "up"
    migrations = "unknown"
    status = "degraded"
    try:
        with app_engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            row = connection.execute(text("SELECT version_num FROM alembic_version")).first()
        if row is not None and row[0]:
            migrations = "head" if row[0] == _migration_head() else "behind"
    except Exception:  # noqa: BLE001 —— 探针必须把任何失败都转成降级信号
        database = "down"
    if database == "up" and migrations == "head":
        status = "ok"
    return ReadyRead(
        status=status,
        env=settings.env,
        version=__version__,
        database=database,
        migrations=migrations,
        time=datetime.now(UTC),
    )