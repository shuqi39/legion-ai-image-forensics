#!/usr/bin/env bash
set -euo pipefail

UI_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_ROOT="${LEGION_UI_VENV:-$UI_ROOT/.venv}"
ENV_FILE="${LEGION_UI_ENV_FILE:-$UI_ROOT/.env}"
LOG_DIR="${LEGION_UI_LOG_DIR:-$UI_ROOT/logs}"

if [[ ! -x "$VENV_ROOT/bin/uvicorn" ]]; then
  echo "UI venv 不存在或未安装 uvicorn：$VENV_ROOT" >&2
  echo "请先创建虚拟环境并执行：pip install -r requirements.txt" >&2
  exit 1
fi

if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
else
  echo "未找到 $ENV_FILE，将使用当前环境变量启动（可复制 .env.example 为 .env）。" >&2
fi

mkdir -p "$LOG_DIR"
cd "$UI_ROOT"
exec "$VENV_ROOT/bin/uvicorn" app:app \
  --host "${LEGION_UI_HOST:-0.0.0.0}" \
  --port "${LEGION_UI_PORT:-8000}" \
  --workers 1
