#!/usr/bin/env bash
set -euo pipefail
umask 027
export LC_ALL=C
retention=${BACKUP_RETENTION_DAYS:-14}
[[ $retention =~ ^[1-9][0-9]*$ ]] || exit 2
stamp=$(date -u +%Y%m%dT%H%M%SZ)
pending=$(mktemp -d /backups/.pending-XXXXXXXX)
trap 'if [[ -n $pending ]]; then rm -rf -- "$pending"; fi' EXIT
pg_dump --no-password --format=custom --file="$pending/db.dump"
pg_restore --list "$pending/db.dump" > /dev/null
(cd "$pending" && sha256sum db.dump > SHA256SUMS)
chmod 750 "$pending"
mv -T --no-clobber "$pending" "/backups/backup-$stamp"
[[ ! -d $pending ]] || exit 1
pending=
find /backups -maxdepth 1 -type d -name 'backup-????????T??????Z' -mtime "+$((retention-1))" -exec rm -rf -- {} +
printf '%s INFO backup_completed backup-%s\n' "$(date -u +%FT%TZ)" "$stamp"
