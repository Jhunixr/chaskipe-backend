#!/usr/bin/env bash
set -euo pipefail
backup=${1:?Indica el directorio backup-YYYYMMDDTHHMMSSZ}
[[ $backup =~ ^backup-[0-9]{8}T[0-9]{6}Z$ ]] || exit 2
cd "/backups/$backup"
sha256sum --check SHA256SUMS
lab=$(mktemp -d)
trap 'pg_ctl -D "$lab/data" -m fast stop >/dev/null 2>&1 || true; rm -rf -- "$lab"' EXIT
started=$(date +%s)
initdb -D "$lab/data" -A trust > /dev/null
pg_ctl -D "$lab/data" -o "-k $lab -c listen_addresses=''" -l "$lab/postgres.log" -w start
export PGHOST="$lab" PGPORT=5432 PGUSER=postgres PGDATABASE=chaskipe_restore_drill
createdb "$PGDATABASE"
pg_restore --exit-on-error --single-transaction --no-owner --no-privileges --dbname="$PGDATABASE" db.dump
psql -X -v ON_ERROR_STOP=1 -c 'SELECT count(*) AS total_usuarios FROM public.usuarios;'
printf '%s INFO restore_completed backup=%s seconds=%s\n' "$(date -u +%FT%TZ)" "$backup" "$(($(date +%s) - started))"
