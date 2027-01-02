# Professional Odyssey MVP 0.2 — Persistence and Review Boundary

**Status: DESIGN PROPOSAL — NOT APPROVED, NOT DEPLOYED, NOT VERIFIED**

This document does not change the controlling product status:
PO-MVP-0.1.1 — CONTRACT PROPOSED; IMPLEMENTATION NOT VERIFIED.

The deployed GitHub Pages site is a browser-local prototype of two mission submission flows. It is not the production MVP.

## Objective
Prepare a no-cost-first path from browser-local records to authenticated, persistent player submissions and a separately controlled human-review workflow. Do not provision a new paid service or alter an existing Supabase project without explicit project selection and cost review.

## Proposed scope
1. Authenticated player identity through Supabase Auth (email magic link or OTP; exact method selected during implementation).
2. Player-owned profile with minimal public-facing fields. Email and internal identifiers remain private.
3. Durable mission submissions with immutable submitted snapshots and explicit mission/rubric versions.
4. Separate reviewer assessments, with reviewer identity, rubric version, findings, evidence limitations, and timestamps.
5. Separate achievement decisions and immutable receipt snapshots. Mission 001 structural submission does not imply competence. Mission 002 can receive a reviewed label only after scoped human review.
6. Player export and documented deletion/retention behavior.
7. Row Level Security (RLS) on every exposed table. Players can read their own records; only authorized reviewers can create assessments; only authorized adjudicators can issue decisions.

## Explicitly out of scope
- Missions 003–005.
- Automated scoring or automated achievement awards.
- Public leaderboards, marketplace, payments, messaging, or social scraping.
- Claims of independently verified business outcomes.
- Admin role assignment through user-editable profile metadata.
- Migration or modification of existing Supabase projects until the owner explicitly selects the target project and approves the exact change.

## Record model

### profiles
- id: primary key, references auth.users(id).
- display_name: optional player-controlled display field.
- created_at, updated_at.
- No reviewer or adjudicator privileges are derived from profile fields or user-editable metadata.

### mission_submissions
- id: UUID primary key.
- player_id: authenticated owner.
- mission_id: constrained to 001 or 002 for this MVP.
- mission_version, rubric_version: required immutable version labels.
- content_snapshot: JSONB snapshot of submitted answers and artifact references at submission time.
- status: submission lifecycle only (e.g. submitted, withdrawn); not an assessment or award status.
- submitted_at, created_at.
- Submitted snapshots are not edited in place. A revision creates a new submission linked by supersedes_submission_id.

### review_assessments
- id: UUID primary key.
- submission_id: reviewed submission.
- reviewer_id: authenticated reviewer principal.
- rubric_version: exact rubric applied.
- finding: sufficient, insufficient, or inconclusive.
- rationale, limitations, reviewed_at.
- Assessment completion is distinct from a sufficient finding. An assessment may be completed with an insufficient or inconclusive result.

### achievement_decisions
- id: UUID primary key.
- submission_id, assessment_id: explicit lineage.
- player_id: recipient.
- achievement_code, receipt_version, scope, exclusions.
- decision_status: awarded or not_awarded.
- workflow_status: issued, under_appeal, superseded, or revoked.
- decided_by, decided_at, reason.
- Receipt content is snapshotted. An appeal or correction creates a linked event/decision; it does not silently rewrite the original receipt.

### governance_roles (private schema)
- Maps a user UUID to a controlled role such as reviewer or adjudicator.
- Not writable by players.
- Role assignment is an owner/admin operation with a separately documented authorization process.
- Never trust raw_user_meta_data or client-supplied role claims for authorization.

## Access-control requirements
- Enable RLS on every exposed table.
- Player policies: select own profile and own submissions; insert own submissions; no update of submitted content snapshots; no access to other players' private evidence.
- Reviewers: access only submissions assigned to them, through a controlled assignment mechanism. Reviewer role must come from a trusted server-controlled source, not user-editable metadata.
- Adjudicators: read the required assessment and submission lineage; create decisions only through a controlled server-side path.
- Players cannot insert or update assessments, adjudication decisions, reviewer roles, or receipt contents.
- Avoid broad TO authenticated policies without an ownership or role predicate.
- Do not expose service-role or secret keys in browser code.
- Any privileged database function must be security-reviewed; do not use SECURITY DEFINER as a shortcut around RLS.

## Required invariants
1. A submission belongs to exactly one authenticated player.
2. Mission ID is limited to 001 or 002 for this MVP.
3. Submitted content and version labels are immutable.
4. A review assessment references one exact submission and one exact rubric version.
5. An assessment can be complete while its finding is insufficient or inconclusive.
6. An achievement decision must reference the same submission and a permitted assessment for that mission.
7. A Mission 001 submission alone cannot issue a competence credential.
8. A Mission 002 award requires a sufficient scoped human assessment and explicit adjudication.
9. Players cannot award achievements to themselves or modify reviewer/adjudicator records.
10. An appeal does not erase or rewrite the original decision; it creates a traceable workflow event.
11. Exports distinguish player statements, reviewer findings, and adjudicator decisions.
12. Deletion/retention must be documented before production launch; do not promise erasure of legally retained records without a defined policy.

## Implementation sequence

Gate 0 — Owner selection and cost boundary
- Confirm whether an existing Supabase project may be used, or whether no backend is to be provisioned yet.
- Review project status, organization plan, and any cost before changes.
- Do not reuse CORI or constitutional-system projects as Professional Odyssey infrastructure by assumption.

Gate 1 — Schema and RLS
- Prepare versioned migration through Supabase CLI.
- Review all grants, RLS policies, role sources, and foreign-key lineage.
- Apply only to an explicitly selected development project.
- Run Supabase security/performance/health checks and targeted policy tests.

Gate 2 — Authenticated player flow
- Implement sign-in, sign-out, own-profile read/update, submission creation, and player export.
- Confirm one user cannot read or mutate another user's data.

Gate 3 — Human review and adjudication
- Add reviewer assignment and controlled review UI.
- Keep assessment and achievement decision separate.
- Test negative paths, appeals, corrections, and unauthorized role attempts.

Gate 4 — Release gate
- Reproduce tests from a clean checkout.
- Record exact commit, migration checksums, test output, and environment.
- Update product status only after implementation evidence and independent review support it.

## Acceptance tests
| ID | Test | Expected result |
|---|---|---|
| AUTH-01 | Anonymous user attempts to read a submission | Denied |
| OWN-01 | Player A reads Player B submission | Denied |
| OWN-02 | Player A inserts submission with Player B as owner | Denied |
| SNAP-01 | Player edits a submitted snapshot | Denied |
| VER-01 | Submission omits mission or rubric version | Rejected |
| MISSION-01 | Submission uses Mission 003 | Rejected |
| REVIEW-01 | Player inserts reviewer assessment | Denied |
| REVIEW-02 | Completed assessment has insufficient finding | Allowed and preserved as insufficient |
| AWARD-01 | Mission 001 structural submission attempts to issue competence award | Denied |
| AWARD-02 | Mission 002 award without sufficient human assessment | Denied |
| AWARD-03 | Player attempts self-adjudication | Denied |
| APPEAL-01 | Award enters appeal | Original decision remains historically visible |
| EXPORT-01 | Player exports own record | Export labels player statements, reviewer findings, and decisions separately |
| PRIV-01 | Player requests deletion | Defined retention/deletion policy is applied and auditable |

## Current limitations and decision needed
The existing GitHub Pages prototype stores records in browser localStorage. It has no account system, server persistence, reviewer console, or authenticated receipt service. This document is a design proposal only. No Supabase project has been selected, no database has been changed, and no authentication has been configured.

Before Gate 1, the owner must select the target Supabase project (or explicitly defer backend provisioning). A free-first preference does not guarantee that all required Supabase features or usage will remain within free limits.
