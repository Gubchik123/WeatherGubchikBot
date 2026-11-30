#!/usr/bin/env bash
# Runs the checks (fake Telegram + a test PostgreSQL), see checks/README.md.
#   bash checks/run.sh                       # all scenarios
#   bash checks/run.sh scenario_mailing      # one scenario
# Env: CHECK_PG (default postgresql://postgres@localhost:5432),
#      PG_BIN (folder with createdb/dropdb, if they aren't in PATH),
#      HTTP_MODE=replay (only cached provider pages, default: record new ones)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(dirname "$HERE")"
PG="${CHECK_PG:-postgresql://postgres@localhost:5432}"
BIN="${PG_BIN:+$PG_BIN/}"
PY="${CHECK_PY:-$ROOT/venv/Scripts/python.exe}"; [ -x "$PY" ] || PY="$ROOT/venv/bin/python"

# ! Fake token and test databases only: .env doesn't override these
export PYTHONIOENCODING=utf-8 BOT_TOKEN=123456:CHECKS_NOT_A_REAL_TOKEN ADMINS=1 \
  HTTP_MODE="${HTTP_MODE:-record}"

db_url() { echo "$PG/$1"; }
pg_args() { local u="${PG#postgresql://}"; local user="${u%@*}" host="${u#*@}"; \
  echo "-U ${user} -h ${host%:*} -p ${host##*:}"; }

# Template: a database like the old prod one
"${BIN}dropdb" $(pg_args) --if-exists weather_check_prodlike
"${BIN}createdb" $(pg_args) weather_check_prodlike
DATABASE_URL="$(db_url weather_check_prodlike)" "$PY" "$HERE/seed_prodlike.py" || exit 1

SCENARIOS="${*:-scenario_basic scenario_mailing scenario_handlers scenario_widget}"
status=0
cd "$ROOT/bot" || exit 1
for s in $SCENARIOS; do
  "${BIN}dropdb" $(pg_args) --if-exists weather_check
  "${BIN}createdb" $(pg_args) -T weather_check_prodlike weather_check
  DATABASE_URL="$(db_url weather_check)" "$PY" "$HERE/$s.py" > "$HERE/.cache/$s.log" 2>&1
  code=$?
  echo "== $s (log: checks/.cache/$s.log)"
  grep -E "^(OK|FAIL|RESULT)" "$HERE/.cache/$s.log"
  [ $code -ne 0 ] && status=1
done
exit $status
