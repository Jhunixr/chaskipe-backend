#!/bin/sh
set -eu
export CHASKIPE_METRICS_TOKEN="$(cat /run/secrets/metrics-token)"
if [ "${1:-}" = replica ]; then
    exec uvicorn app.main:app --host 0.0.0.0 --port 8000
fi
exec ./start.sh
