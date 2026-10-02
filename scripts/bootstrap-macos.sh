#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v brew >/dev/null && brew --prefix mysql >/dev/null 2>&1; then
  mysql_prefix="$(brew --prefix mysql)"
  export MYSQLCLIENT_CFLAGS="-I${mysql_prefix}/include/mysql"
  export MYSQLCLIENT_LDFLAGS="-L${mysql_prefix}/lib -lmysqlclient -L$(brew --prefix zstd)/lib -L$(brew --prefix openssl@3)/lib -lssl -lcrypto -lz -lzstd"
fi
uv sync --frozen
docker compose up -d --wait
uv run python backend/manage.py migrate
npm --prefix frontend ci
