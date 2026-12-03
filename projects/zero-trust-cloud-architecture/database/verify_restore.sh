#!/usr/bin/env bash
set -euo pipefail

# Run from the project root while the Compose stack is up. This creates a
# temporary database, restores a fresh backup, compares ordered row exports,
# and removes only resources created by this script.

backup_file="$(mktemp)"
restore_db="restore_test_$(tr -d '-' < /proc/sys/kernel/random/uuid)"
created=0
cleanup() {
  rm -f -- "$backup_file"
  if [[ "$created" == 1 ]]; then
    docker compose exec -T db dropdb -U demo_app --if-exists "$restore_db" >/dev/null
  fi
}
trap cleanup EXIT

docker compose exec -T db pg_dump -U demo_app -d enterprise_demo -Fc > "$backup_file"
test -s "$backup_file"
docker compose exec -T db createdb -U demo_app -O demo_app "$restore_db"
created=1
docker compose exec -T db pg_restore -U demo_app -d "$restore_db" --no-owner < "$backup_file"

source_count="$(docker compose exec -T db psql -U demo_app -d enterprise_demo -tAc 'SELECT count(*) FROM resources')"
restored_count="$(docker compose exec -T db psql -U demo_app -d "$restore_db" -tAc 'SELECT count(*) FROM resources')"
source_hash="$(docker compose exec -T db psql -U demo_app -d enterprise_demo -c 'COPY (SELECT * FROM resources ORDER BY resource_id) TO STDOUT WITH CSV HEADER' | sha256sum | cut -d ' ' -f 1)"
restored_hash="$(docker compose exec -T db psql -U demo_app -d "$restore_db" -c 'COPY (SELECT * FROM resources ORDER BY resource_id) TO STDOUT WITH CSV HEADER' | sha256sum | cut -d ' ' -f 1)"

printf 'Source rows: %s\nRestored rows: %s\nSource SHA-256: %s\nRestored SHA-256: %s\n' "$source_count" "$restored_count" "$source_hash" "$restored_hash"
[[ "$source_count" == "$restored_count" && "$source_hash" == "$restored_hash" ]]
printf 'Restore verification passed\n'
