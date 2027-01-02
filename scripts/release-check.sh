#!/bin/sh
# Reproducible clean-room verification in a disposable local PostgreSQL container.
set -eu
cd "$(dirname "$0")/.."
NAME=professional-odyssey-release-check
VOLUME=professional_odyssey_release_check_pgdata
PORT=55433
API_PORT=38766
API_PID=
cleanup() {
  if [ -n "$API_PID" ]; then kill "$API_PID" >/dev/null 2>&1 || true; fi
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker volume rm "$VOLUME" >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM
if docker container inspect "$NAME" >/dev/null 2>&1; then
  echo "Refusing to reuse existing container $NAME" >&2
  exit 1
fi
if docker volume inspect "$VOLUME" >/dev/null 2>&1; then
  echo "Refusing to reuse existing volume $VOLUME" >&2
  exit 1
fi
export PO_DB_CONTAINER="$NAME"
export PO_DB_VOLUME="$VOLUME"
export PO_DB_PORT="$PORT"
export PO_LOCAL_API_PORT="$API_PORT"
echo "== Clean-room database initialization =="
./scripts/local/run-postgres.sh
echo "== Start isolated loopback API for integration tests =="
./scripts/local/run-api.sh >/tmp/professional-odyssey-release-api.log 2>&1 &
API_PID=$!
ready=0
for i in $(seq 1 30); do
  if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:$API_PORT/',timeout=1).read()" >/dev/null 2>&1; then ready=1; break; fi
  sleep 1
done
[ "$ready" = 1 ] || { cat /tmp/professional-odyssey-release-api.log >&2; echo "Local API failed to start" >&2; exit 1; }
echo "== Concurrent PostgreSQL authorization race tests =="
python3 scripts/local/verify-concurrency.py
echo "== Full automated test suite =="
python3 -m unittest discover -s tests -v
echo "== Static and syntax checks =="
python3 -m py_compile app/local_api.py app/export_package.py scripts/verify_export.py
git diff --check
echo "== Release verification passed =="
