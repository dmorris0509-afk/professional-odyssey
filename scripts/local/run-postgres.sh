#!/bin/sh
set -eu
NAME=${PO_DB_CONTAINER:-professional-odyssey-local-db}
VOLUME=${PO_DB_VOLUME:-professional_odyssey_pgdata}
PORT=${PO_DB_PORT:-55432}
if docker container inspect "$NAME" >/dev/null 2>&1; then
  docker start "$NAME" >/dev/null || true
else
  docker run -d --name "$NAME" --restart unless-stopped \
    -e POSTGRES_DB=professional_odyssey \
    -e POSTGRES_USER=po_local \
    -e POSTGRES_HOST_AUTH_METHOD=trust \
    -p "127.0.0.1:$PORT:5432" \
    -v "$VOLUME:/var/lib/postgresql/data" \
    postgres:16-alpine >/dev/null
fi
ready=0
for i in $(seq 1 45); do
  if docker exec "$NAME" pg_isready -U po_local -d professional_odyssey >/dev/null 2>&1; then ready=1; break; fi
  sleep 1
done
[ "$ready" = 1 ] || { echo "PostgreSQL did not become ready" >&2; exit 1; }
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/bootstrap.sql
if [ "$(docker exec "$NAME" psql -At -U po_local -d professional_odyssey -c "select to_regclass('public.profiles') is null")" = "t" ]; then
  docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000100_initial_mvp_schema.sql
else
  echo "Existing local schema detected; skipping one-time initial migration."
fi
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000200_appeals_and_corrections.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000300_governance_audit_trail.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000400_identity_authorization_foundation.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270101000500_case_scoped_privileged_rls.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270102000100_controlled_conflict_workflow.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270102000200_harden_conflict_authorization.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270102000300_enforce_separation_of_duties.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < supabase/migrations/20270102000400_provider_neutral_identity_mapping.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/seed.sql
docker exec "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey -c "grant select, insert, update on public.profiles to authenticated; grant select, insert on public.mission_submissions, public.review_assessments, public.achievement_decisions, public.achievement_appeals, public.appeal_reviews, public.decision_corrections to authenticated;"
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/verify.sql

docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/verify-iam.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/verify-case-authorization.sql
docker exec -i "$NAME" psql -v ON_ERROR_STOP=1 -U po_local -d professional_odyssey < scripts/local/verify-conflict-functions.sql
