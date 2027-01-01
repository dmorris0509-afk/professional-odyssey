#!/bin/sh
set -eu
NAME=professional-odyssey-local-db
if docker container inspect "$NAME" >/dev/null 2>&1; then
  docker start "$NAME" >/dev/null || true
else
  docker run -d --name "$NAME" --restart unless-stopped \
    -e POSTGRES_DB=professional_odyssey \
    -e POSTGRES_USER=po_local \
    -e POSTGRES_HOST_AUTH_METHOD=trust \
    -p 127.0.0.1:55432:5432 \
    -v professional_odyssey_pgdata:/var/lib/postgresql/data \
    postgres:16-alpine >/dev/null
fi
for i in $(seq 1 30); do
  if docker exec "$NAME" pg_isready -U po_local -d professional_odyssey >/dev/null 2>&1; then break; fi
  sleep 1
done
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/bootstrap.sql
# Apply the initial schema only on an empty local database. Do not replay DDL
# and recreate policies on an existing development volume.
if [ "$(docker exec "$NAME" psql -At -U po_local -d professional_odyssey -c "select to_regclass('public.profiles') is null")" = "t" ]; then
  docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000100_initial_mvp_schema.sql
else
  echo "Existing local schema detected; skipping one-time initial migration."
fi
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000200_appeals_and_corrections.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000300_governance_audit_trail.sql
docker exec "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey -c "grant select, insert, update on public.profiles to authenticated; grant select, insert on public.mission_submissions to authenticated; grant select, insert on public.review_assessments, public.achievement_decisions to authenticated;"
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/verify.sql
