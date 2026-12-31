#!/usr/bin/env bash
# Reset a throwaway database, boot the backend, run the mobile DTO contract
# sweep against it, and shut everything down again.
#
# The database is reset first because the sweep creates orders and consumes
# stock; without the reset a second run fails on a sold-out variant. The server
# is restarted after the reset because SQLite holds the file open.
set -euo pipefail
cd "$(dirname "$0")/.."

export DATABASE_URL="${DATABASE_URL:-sqlite+aiosqlite:///./sweep.db}"
PORT="${SWEEP_PORT:-8902}"

rm -f sweep.db
.venv/bin/alembic upgrade head >/dev/null 2>&1
.venv/bin/python -m app.seed >/dev/null

.venv/bin/uvicorn app.main:app --port "$PORT" >/tmp/dto_sweep_boot.log 2>&1 &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true; rm -f sweep.db' EXIT

for _ in $(seq 1 40); do
    if curl -sf -o /dev/null "http://127.0.0.1:${PORT}/api/health"; then
        break
    fi
    sleep 0.5
done

SWEEP_BASE="http://127.0.0.1:${PORT}/api/v1" .venv/bin/python tools/dto_sweep.py
