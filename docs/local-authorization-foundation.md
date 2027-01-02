# Local Authorization Foundation — Implementation Record

**Artifact:** PO-IAM-0.1-LOCAL  
**Status:** LOCAL SCHEMA FOUNDATION IMPLEMENTED; PRODUCTION AUTHORIZATION NOT IMPLEMENTED  
**Scope:** role grants, case assignments, conflict declarations, authorization events, and local RLS negative tests for Mission 001/002 MVP boundary.

## Implemented locally

Migration 20270101000400_identity_authorization_foundation.sql adds:
- private.role_grants: time-bounded reviewer/adjudicator/administrator/support role grants, grant reason, and revocation metadata.
- private.case_assignments: exact case type and ID, assignee, assigner, reason, validity, revocation, and status.
- private.conflict_declarations: case-scoped conflict declarations and resolution metadata.
- private.authorization_events: restricted event record for role, assignment, conflict, and privileged-access lifecycle events.

All four tables have RLS enabled. Client roles have no direct write grants. Role grants, assignments, and conflict declarations have self/assignee-scoped read policies. Authorization events are not directly readable by client roles. Local seed records include a reviewer, adjudicator, and administrator role grant for deterministic test identities only.

## Verification

./scripts/release-check.sh provisions a disposable local database and verifies:
- clean-room schema creation;
- existing local RLS security suite;
- player cannot read privileged role grants, assignments, or conflict declarations;
- player cannot create a role grant, assignment, conflict declaration, or authorization event;
- reviewer can read their own role grant and assigned case;
- another player cannot read the reviewer's assignment;
- reviewer cannot read restricted authorization events;
- full Python tests and static checks.

The migration does not yet replace all legacy broad reviewer/adjudicator policies with exact-case assignment checks, and the existing local HTTP API still uses seeded development identity headers. The new records are a schema foundation, not an active production authorization service. Production server-side grant/assignment workflows, conflict enforcement, OIDC session validation, MFA, revocation behavior, and complete RLS policy migration remain unimplemented.

No cloud identity provider or database was activated. No paid service was used. The local harness continues to use disposable/test identities and must not be exposed to real users or confidential evidence.

**Canonical product status remains:** PO-MVP-0.1.1 — CONTRACT PROPOSED; IMPLEMENTATION NOT VERIFIED.


### Adversarial assignment checks (2027-01-02)

The case-assignment predicate now fails closed when the current actor has an unresolved `conflict_declared` or `review_required` declaration for the same case. A resolved declaration does not block access by itself; the active assignment and role must still be valid. Clean-room SQL checks cover active control, expired assignment, revoked assignment, reassignment (former reviewer denied; replacement reviewer allowed), and unresolved conflict denial. These are local synthetic fixtures and do not establish production identity assurance or a complete conflict-of-interest policy.
