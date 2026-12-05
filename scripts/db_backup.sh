#!/usr/bin/env bash
# 数据库备份/恢复（上线清单 docs/runbooks/launch-checklist.md §5）。
#
# 用法：
#   bash scripts/db_backup.sh backup                        # dump 本机 zhi-tu-pg → backups/
#   bash scripts/db_backup.sh backup --output /tmp/x.sql.gz # 指定输出文件
#   bash scripts/db_backup.sh restore --input x.sql.gz --database gbt_os_copy
#
# 容器与库默认按本仓开发栈（zhi-tu-pg / gbt_os）；生产 VPS 上用环境变量覆盖：
#   GBT_DB_CONTAINER=gbt-os-prod-db-1 GBT_DB_NAME=gbt_os bash scripts/db_backup.sh backup
#
# 恢复是"整库替换到新库"：目标库不存在则创建，已存在则先 DROP——
# 恢复语义必须可重复，靠 pg_dump 全量 + 建库前 DROP 保证。
set -euo pipefail

CONTAINER="${GBT_DB_CONTAINER:-zhi-tu-pg}"
DATABASE="${GBT_DB_NAME:-gbt_os}"
BACKUP_DIR="${GBT_BACKUP_DIR:-backups}"

MODE="${1:-}"
shift || true

case "$MODE" in
  backup)
    OUTPUT=""
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --output) OUTPUT="$2"; shift 2 ;;
        *) echo "未知参数: $1" >&2; exit 2 ;;
      esac
    done
    if [[ -z "$OUTPUT" ]]; then
      mkdir -p "$BACKUP_DIR"
      OUTPUT="$BACKUP_DIR/$DATABASE-$(date +%Y%m%d-%H%M%S).sql.gz"
    fi
    echo "== 备份 ${DATABASE}（容器 ${CONTAINER}）→ ${OUTPUT} =="
    docker exec "$CONTAINER" pg_dump -U postgres -d "$DATABASE" | gzip > "$OUTPUT"
    SIZE=$(du -h "$OUTPUT" | cut -f1)
    echo "== 完成：${OUTPUT}（${SIZE}）=="
    ;;

  restore)
    INPUT=""
    TARGET=""
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --input) INPUT="$2"; shift 2 ;;
        --database) TARGET="$2"; shift 2 ;;
        *) echo "未知参数: $1" >&2; exit 2 ;;
      esac
    done
    [[ -n "$INPUT" && -n "$TARGET" ]] || { echo "restore 需要 --input 与 --database" >&2; exit 2; }
    [[ -f "$INPUT" ]] || { echo "输入不存在: $INPUT" >&2; exit 2; }
    if [[ "$TARGET" == "$DATABASE" ]]; then
      echo "拒绝直接覆盖源库 ${DATABASE}：请恢复到不同的库名（如 gbt_os_restored）" >&2
      exit 2
    fi
    echo "== 恢复 ${INPUT} → ${TARGET}（容器 ${CONTAINER}）=="
    docker exec "$CONTAINER" psql -U postgres -d postgres \
      -c "DROP DATABASE IF EXISTS \"$TARGET\"" \
      -c "CREATE DATABASE \"$TARGET\""
    gunzip -c "$INPUT" | docker exec -i "$CONTAINER" psql -U postgres -d "$TARGET" \
      -v ON_ERROR_STOP=1 -q
    echo "== 完成：${TARGET} =="
    ;;

  *)
    echo "用法: $0 {backup|restore} [参数]" >&2
    exit 2
    ;;
esac
