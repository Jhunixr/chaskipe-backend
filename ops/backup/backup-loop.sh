#!/usr/bin/env bash
set -euo pipefail
: "${PGHOST:?Define PGHOST}" "${PGDATABASE:?Define PGDATABASE}" "${PGUSER:?Define PGUSER}"
umask 077
export PGPASSFILE="$(mktemp)"
cp /run/secrets/pgpass-source "$PGPASSFILE"
trap 'rm -f -- "$PGPASSFILE"' EXIT
interval=${BACKUP_INTERVAL_SECONDS:-86400}
[[ $interval =~ ^[1-9][0-9]*$ ]] || exit 2
while :; do
    bash /ops/backup.sh || printf '%s ERROR backup_failed\n' "$(date -u +%FT%TZ)" >&2
    sleep "$interval" &
    wait "$!"
done
