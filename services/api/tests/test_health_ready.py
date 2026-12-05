"""深度就绪探针 ``GET /v1/health/ready``（2026-12-06 部署就绪冲刺）。

``/v1/health`` 只回答"进程活着吗、库连得上吗"——它回答不了"**schema 到 head 了吗**"。
真实部署故障态是：容器健康、端口通、但迁移没跑/镜像落后于库结构，第一个写请求才炸，
而 bootstrap 的冒烟恰好都是只读请求，三态全绿照样带病上线。就绪探针把"迁移版本 =
代码 head"纳入就绪定义，编排/运维才能在流量进来前拦住这种状态。

与 /v1/health 同一探针哲学：任何失败都返回 200 + 降级字段，不抛 5xx——
"能响应但依赖降级"与"进程已死"是两种不同信号。
"""

from __future__ import annotations

import pytest
from app.main import app
from fastapi.testclient import TestClient

pytestmark = [pytest.mark.integration]

client = TestClient(app)


def test_ready_endpoint_reports_migration_head() -> None:
    """R14: 干净库 + 代码 head 一致 → status=ok / migrations=head。"""
    response = client.get("/v1/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "up"
    assert body["migrations"] == "head"
    assert body["version"]
    assert body["time"]


def test_ready_reports_behind_when_db_is_older_than_code() -> None:
    """R15: 库版本落后于代码 head → status=degraded / migrations=behind。

    通过把代码侧 head 抬高到一个假修订来模拟"库落后"，不动数据库本身。
    """
    import app.api.routes.health as health_module

    original = health_module._migration_head
    health_module._migration_head = lambda: "9999_not_a_real_revision"
    try:
        response = client.get("/v1/health/ready")
    finally:
        health_module._migration_head = original
    body = response.json()
    assert response.status_code == 200
    assert body["migrations"] == "behind"
    assert body["status"] == "degraded"


def test_ready_is_exempt_from_deploy_token() -> None:
    """R16: 就绪探针与 /v1/health 一样免部署 token（编排探针没有业务凭证）。"""
    from app.main import _TOKEN_EXEMPT_PATHS

    assert "/v1/health/ready" in _TOKEN_EXEMPT_PATHS
    # 无 X-API-Key 请求必须 200，而不是 401
    assert client.get("/v1/health/ready").status_code == 200


def test_ready_survives_db_outage_as_degraded() -> None:
    """R17: 数据库不可用时仍 200，database=down / migrations=unknown / status=degraded。"""
    import app.api.routes.health as health_module
    from app import db as db_module

    class _BrokenConnect:
        def __enter__(self):
            raise RuntimeError("db down")

        def __exit__(self, *args):
            return False

    original_engine = health_module.app_engine
    health_module.app_engine = db_module.app_engine  # 保持模块真实引用类型
    health_module.app_engine = type("E", (), {"connect": lambda self: _BrokenConnect()})()
    try:
        response = client.get("/v1/health/ready")
    finally:
        health_module.app_engine = original_engine
    body = response.json()
    assert response.status_code == 200
    assert body["database"] == "down"
    assert body["migrations"] == "unknown"
    assert body["status"] == "degraded"
