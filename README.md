# Professional Odyssey Ω∞
Browser-local prototype of the two-mission MVP contract.

## Scope
- Mission 001 — The $100,000 Decision: structural submission of a strategy brief.
- Mission 002 — Test One Assumption: artifact submission marked for scoped human review; no automated award.
Missions 003–005 and later concepts are not part of this MVP implementation.

## Run locally
Open index.html in a modern browser. No dependencies, paid service, or build step required.

## Data and privacy
Submissions are stored in browser localStorage on the device and browser used. No server, account system, authentication, sync, or public submission sharing. Export records before clearing browser data.

## Recognition limits
Mission 001 confirms required fields were submitted only. Mission 002 is not reviewed by this application and receives no achievement automatically. Neither submission certifies competence, demand, ownership, revenue, or real-world outcomes.

## Deployment
GitHub Actions publishes the static site to GitHub Pages from the main branch.

## Local API development (simulation only)

Start the local PostgreSQL harness, then start the loopback API:

```sh
./scripts/local/run-postgres.sh
./scripts/local/run-api.sh
```

The API listens on `http://127.0.0.1:38765`. It accepts `X-Dev-Player-ID` only as a **test identity header** for two seeded local identities (`00000000-0000-0000-0000-000000000001` and `...0002`). This is not authentication and must never be exposed to a network or deployed. The API supports only Mission 001 and Mission 002. Mission 002 submissions move through separate reviewer assessment and adjudicator decision steps; no automatic award is created.

Run the API integration tests after the database harness is running:

```sh
python3 -m unittest tests.test_local_api -v
```

## Local reviewer workspace (simulation only)

With the local PostgreSQL harness and API running, open `http://127.0.0.1:38765/reviewer`.
The reviewer page uses the third seeded identity and the local-only `X-Dev-Player-ID`
test header. This is not authentication or production authorization. It can view
unreviewed Mission 002 submissions and submit a scoped finding (`sufficient`,
`insufficient`, or `inconclusive`) with rationale and limitations. Player test
identities are denied access to reviewer routes. Review assessments are separate
from achievement decisions; the endpoint explicitly creates no award. Do not
deploy this reviewer page or use it with confidential material.

Reviewer integration tests are included in:

```sh
python3 -m unittest discover -s tests -v
```

## Local adjudicator workspace (simulation only)

With the local PostgreSQL harness and API running, open
`http://127.0.0.1:38765/adjudicator`. The fourth seeded identity is a
local-only adjudicator test identity, not an authenticated person or production
role. The adjudicator queue exposes reviewed Mission 002 assessments that have
no decision. An award is allowed only for a `sufficient` finding; a decision
receipt records scope and explicit exclusions. A unique database constraint
prevents more than one decision per assessment. Player identities cannot access
adjudication routes. This is a local simulation only: do not use confidential
material or deploy the page. Appeals, receipt supersession, and production
identity/authorization remain unimplemented.

## Appeals and receipt corrections (local simulation only)

Players can view their own achievement decisions on the local player page and
submit an appeal with grounds and a requested outcome. An appeal is available
only for a decision belonging to that simulated player. The original decision
is not edited when an appeal is submitted.

The adjudicator page includes a separate appeal queue. An adjudicator may record
one of three outcomes:

- `upheld`: the original decision stands.
- `reopened`: further review is required; this local build records the outcome
  but does not implement a second review cycle.
- `corrected`: an append-only correction record stores the corrected status,
  scope, exclusions, and rationale, linked to the original decision.

The original achievement decision remains unchanged. Appeals, appeal reviews,
and corrections are separate records with restrictive foreign keys and RLS
policies. This is still a local simulation using fixed test identity headers,
not production authentication, legal appeal administration, or an externally
verified achievement system. Do not enter confidential information.

## Governance audit trail (local simulation only)

The local database now writes audit events automatically for inserts, updates,
and deletes affecting mission submissions, review assessments, achievement
decisions, appeals, appeal reviews, and decision corrections. Each event records
the entity, operation, actor available from the local request context, timestamp,
a JSON snapshot, the prior event hash, and a SHA-256 event hash.

The adjudicator workspace exposes the chronological event ledger. Player
identities cannot read the global ledger. Database triggers reject updates and
deletes to audit-event rows, and the table grants no client write privileges.

**Integrity limitation:** the hash chain is tamper-evident, not independently
tamper-proof. A database owner or privileged operator could alter database
objects or rebuild the ledger. The current local single-database implementation
also does not provide externally anchored hashes, concurrency serialization,
trusted time, or production-grade actor identity. Do not describe it as a
certified or independently verified audit system.

## Evidence export and verification
See `docs/evidence-export-verification.md` for player-owned portable JSON exports, adjudicator-only audit metadata exports, and offline SHA-256 manifest verification. These packages are local simulation artifacts, not issuer-signed credentials.

## Release readiness

Run `./scripts/release-check.sh` for a clean-room verification. It provisions a disposable local PostgreSQL container and volume, applies the complete schema from scratch, runs the RLS checks, starts an isolated loopback API for integration tests, runs the full test suite, and removes only the disposable resources it created. See `docs/release-readiness.md` for the release gate and limitations. This does not approve production deployment.

## Production security architecture (proposal only)

See `docs/security-architecture-threat-model.md` for the proposed identity, authorization, privacy, abuse, audit, incident-response, and production release controls. This is a design proposal, not an implemented security layer or security certification. The local API remains a seeded-identity simulation and must not be exposed or used with real confidential evidence.

## Identity and authorization design (proposal only)

See `docs/identity-authorization-design.md` for the proposed player, reviewer, adjudicator, administrator, and support identity contracts; case-scoped assignments; conflict controls; MFA; session requirements; and acceptance tests. Supabase Auth remains a candidate only. No provider has been selected or activated, and no production authentication has been implemented.

## Local authorization foundation (not production auth)

Migration `supabase/migrations/20270101000400_identity_authorization_foundation.sql` adds private role grants, case assignments, conflict declarations, and restricted authorization events. `scripts/local/verify-iam.sql` exercises local RLS visibility and write-denial cases. See `docs/local-authorization-foundation.md` for exact implementation boundaries. This does not yet replace all legacy reviewer/adjudicator policies or the local seeded-identity HTTP API; do not treat it as production authorization.

See `docs/conflict-workflow-local.md` for the local conflict declaration, administrator resolution, and reassignment workflow and its limitations.
