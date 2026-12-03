#!/usr/bin/env bash
set -euo pipefail

# Exercise schema creation and repeat application against a fresh temporary DB.
fresh_db="migration_test_$(tr -d '-' < /proc/sys/kernel/random/uuid)"
created=0
cleanup() {
  if [[ "$created" == 1 ]]; then
    docker compose exec -T db dropdb -U demo_app --if-exists "$fresh_db" >/dev/null
  fi
}
trap cleanup EXIT

docker compose exec -T db createdb -U demo_app -O demo_app "$fresh_db"
created=1
docker compose run --rm --no-deps -e "DB_NAME=$fresh_db" migrate
docker compose run --rm --no-deps -e "DB_NAME=$fresh_db" migrate
rows="$(docker compose exec -T db psql -U demo_app -d "$fresh_db" -tAc 'SELECT count(*) FROM resources')"
migrations="$(docker compose exec -T db psql -U demo_app -d "$fresh_db" -tAc 'SELECT count(*) FROM schema_migrations')"
printf 'Fresh database rows: %s; recorded migrations: %s\n' "$rows" "$migrations"
[[ "$rows" == 8 && "$migrations" == 2 ]]
printf 'Fresh migration and repeat application passed\n'
