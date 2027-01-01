# Professional Odyssey — Zero-Cost Local Development Track

**Status: DEVELOPMENT PLAN — LOCAL ONLY; NOT DEPLOYED; NOT VERIFIED AS PRODUCTION**

## Decision
Use the existing MacBook and repository for development. Do not restore, create, or modify a hosted Supabase project. Do not add paid services, subscriptions, domains, or usage-based dependencies.

## Free resources currently available
- Existing GitHub repository and GitHub Pages deployment.
- Existing static browser prototype.
- Local Docker Engine and a locally available PostgreSQL 16 Alpine image.
- Local Python, Node.js, and PostgreSQL client.
- Existing contract tests and MVP 0.2 design proposal.

Availability on this MacBook does not establish that a component is configured, secure, or production-ready.

## Implementation sequence
1. Preserve the deployed two-mission prototype and the existing draft PR.
2. Build a local-only PostgreSQL development database using the already available Docker image; bind it to localhost only and do not expose it publicly.
3. Add versioned SQL migrations and test them against the local database.
4. Validate ownership, immutable submission snapshots, mission/version constraints, and negative access paths.
5. Keep reviewer assessment and achievement adjudication unavailable until a trusted reviewer identity and controlled authorization path are implemented and tested.
6. Keep the browser prototype's localStorage behavior clearly disclosed until an authenticated backend is actually connected.
7. Reassess hosted deployment only after cost, privacy, security, backup, and retention requirements are satisfied.

## Explicit safeguards
- Never use the CORI or constitutional-system Supabase projects for this product.
- Never place database passwords, service-role keys, or other secrets in Git or browser code.
- Never expose the local database beyond localhost.
- Do not describe local database tests as cloud integration tests.
- Do not claim persistent player accounts, human review, issued receipts, or production RLS until each is implemented and independently tested.
- Keep Missions 003+ outside the MVP.

## Current state
The repository was found on branch `feature/mvp-0.2-persistence-review-contract` with a clean working tree. Docker Engine and a PostgreSQL 16 Alpine image are present. Supabase CLI and pytest were not found in the initial command check. No container, database, migration, or cloud resource was created by this inspection.
