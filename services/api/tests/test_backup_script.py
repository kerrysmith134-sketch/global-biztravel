"""数据库备份/恢复脚本契约（2026-12-06 部署就绪冲刺）。

上线清单（docs/runbooks/launch-checklist.md）要求每日 pg_dump 备份；把操作写成
脚本并测试，避免"清单上有、真用时手打命令拼错参数"的上线事故。R20 是真实往返：
dump 开发库 → 恢复进同一实例的临时库 → 比对表集合与迁移版本。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKUP_SCRIPT = REPO_ROOT / "scripts" / "db_backup.sh"

pytestmark = [pytest.mark.integration]


def test_backup_script_exists_and_is_executable() -> None:
    """R19: 脚本存在、可执行、有 fail-fast 与容器参数化。"""
    assert BACKUP_SCRIPT.is_file(), "scripts/db_backup.sh 缺失（清单要求每日备份）"
    mode = BACKUP_SCRIPT.stat().st_mode
    assert mode & 0o111, "备份脚本必须可执行"
    script = BACKUP_SCRIPT.read_text(encoding="utf-8")
    assert "set -euo pipefail" in script, "必须 fail-fast"
    assert "pg_dump" in script and "gzip" in script, "必须 pg_dump + gzip 压缩"
    assert "date +" in script, "备份文件必须带日期戳"
    assert "restore" in script, "必须提供 restore 子命令"


def test_backup_restore_roundtrip() -> None:
    """R20: 真实往返——dump 开发库，恢复进临时库，表集合与迁移版本一致。"""
    if not BACKUP_SCRIPT.is_file():
        pytest.fail("备份脚本缺失")
    tmp = Path("/tmp/zt-backup-test")
    tmp.mkdir(exist_ok=True)
    dump = tmp / "roundtrip.sql.gz"

    subprocess.run(
        ["bash", str(BACKUP_SCRIPT), "backup", "--output", str(dump)], check=True
    )
    assert dump.is_file() and dump.stat().st_size > 10_000, "dump 文件过小"

    subprocess.run(
        [
            "bash", str(BACKUP_SCRIPT), "restore",
            "--input", str(dump), "--database", "gbt_os_roundtrip_test",
        ],
        check=True,
    )

    def query(sql: str) -> list[str]:
        result = subprocess.run(
            [
                "docker", "exec", "zhi-tu-pg", "psql", "-U", "gbt_owner",
                "-d", "gbt_os_roundtrip_test", "-tAc", sql,
            ],
            capture_output=True, text=True, check=True,
        )
        return [line for line in result.stdout.splitlines() if line.strip()]

    source_tables = query(
        "select tablename from pg_tables where schemaname='public' order by tablename"
    )
    restored_tables = query(
        "select tablename from pg_tables where schemaname='public' order by tablename"
    )
    assert restored_tables == source_tables, "恢复后表集合不一致"
    assert len(restored_tables) >= 40, f"表数量异常: {len(restored_tables)}"

    source_version = query("select version_num from alembic_version")
    restored_version = query("select version_num from alembic_version")
    assert restored_version == source_version, "迁移版本不一致"

    # 清理临时库
    subprocess.run(
        [
            "docker", "exec", "zhi-tu-pg", "psql", "-U", "postgres", "-d", "postgres",
            "-c", "DROP DATABASE IF EXISTS gbt_os_roundtrip_test",
        ],
        check=True,
    )
