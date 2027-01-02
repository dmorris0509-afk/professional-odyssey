# Professional Odyssey Ω∞ — Identity & Authorization Design

**Artifact:** PO-IAM-0.1  
**Status:** DESIGN PROPOSAL — NOT APPROVED, NOT IMPLEMENTED, NOT A PRODUCTION SECURITY CONTROL  
**Parent:** PO-SEC-0.1  
**Scope:** Mission 001 and Mission 002 only. This design does not authorize cloud provisioning or deployment.

## 1. Decision summary

**Recommended production direction:** use a managed OIDC-compatible identity provider. Supabase Auth is the leading candidate because the current database proposal already targets Supabase-compatible authentication primitives. This is a candidate, not a selected or activated service. Confirm current plan limits, pricing, authentication features, data region, terms, and operational requirements before selection. If any required feature creates a charge, defer it rather than silently incur cost.

The browser must never be the authority for identity or role. The server validates the session and derives the actor subject from the validated token. The database applies RLS as a second authorization boundary.

**Never promote the current local development identity header to production.** It is a test harness only.

## 2. Identity principals

| Principal | Authentication | Permitted scope | Prohibited scope |
|---|---|---|---|
| Player | Verified account session; email verification or approved equivalent | Own profile, submissions, decisions, appeals, corrections, own export | Other players' private records; reviewer/adjudicator writes |
| Reviewer | Verified account plus MFA and active role + case assignment | Assigned Mission 002 submissions; create one scoped assessment per assignment | Unassigned submissions; award decisions; own/related-party review |
| Adjudicator | Verified account plus MFA and active role + case eligibility | Eligible assessments; create separate decision; review assigned appeals | Reviewing own assessment; rewriting original records; unauthorized role grants |
| Administrator | Verified account plus phishing-resistant MFA and separately approved admin role | Account and role administration through controlled workflows | Silent edits to submissions, assessments, decisions, corrections, or audit history |
| Support operator | Standard account; elevated access only via approved break-glass | Time-limited minimum necessary support task | Standing access to raw evidence or governance decisions |
| Service identity | Non-human, workload-specific credential | One explicitly defined server task | Interactive login or broad table access |

## 3. Authentication contract

### Required production behavior
1. User signs in through the selected identity provider.
2. Provider returns a signed session/token.
3. API validates signature, issuer, audience, expiry, and required claims using maintained provider libraries/JWKS validation.
4. API derives immutable actor subject from the verified subject claim.
5. API rejects missing, malformed, expired, revoked, wrong-issuer, or wrong-audience sessions.
6. API does not accept user ID, email, role, player ID, or reviewer ID from request payload as proof of identity.
7. Role and assignment authorization is checked against server-managed records on each privileged operation.
8. Session revocation and privileged-role revocation take effect within a defined and tested maximum interval.

### Session requirements
- Prefer secure, HttpOnly, SameSite cookies for browser sessions where supported; if bearer tokens are used, avoid persistent browser storage where feasible.
- Apply CSRF defenses to cookie-authenticated state changes.
- Apply strict CORS allowlists; do not use wildcard origins with credentials.
- Use short-lived access tokens and provider-supported refresh-token rotation.
- Re-authenticate for sensitive actions such as role changes, recovery, and account security changes.
- MFA mandatory for reviewer, adjudicator, and administrator; phishing-resistant passkeys/WebAuthn preferred.
- Account recovery must not bypass MFA for privileged accounts.
- Do not log raw tokens, magic links, passwords, recovery codes, or secrets.

## 4. Authorization model

Authorization is the intersection of:
- authenticated subject;
- active account state;
- active role grant, where required;
- object ownership or explicit case assignment;
- workflow state;
- separation-of-duties constraints;
- request-specific purpose and scope.

A global role alone does not grant access to every record. Reviewer and adjudicator access must be case-scoped.

### Permission matrix

| Action | Player | Reviewer | Adjudicator | Administrator | Support |
|---|---:|---:|---:|---:|---:|
| Read own profile | Allow | Allow if own | Allow if own | Allow if own | Deny by default |
| Edit own display profile | Allow | Allow if own | Allow if own | Allow if own | Deny |
| Create own M001/M002 submission | Allow | Allow if own player | Allow if own player | Allow if own player | Deny |
| Read own submission | Allow | Allow if assigned or own | Allow if assigned or own | Deny by default | Ticketed exception only |
| Read assigned M002 submission | Deny unless owner | Allow | Allow only if assigned as adjudicator | Deny by default | Ticketed exception only |
| Create assessment | Deny | Allow if assigned and conflict-free | Deny | Deny | Deny |
| Read assessment | Own linked summary per disclosure policy | Assigned case only | Eligible case only | Deny by default | Ticketed exception only |
| Create achievement decision | Deny | Deny | Allow if eligible and independent | Deny | Deny |
| Submit appeal | Own decision only | Deny | Deny | Deny | Deny |
| Review appeal | Deny | Deny | Allow if assigned and independent | Deny | Deny |
| Create correction | Deny | Deny | Allow through appeal workflow | Deny | Deny |
| Read global audit metadata | Deny | Deny | Allow scoped to adjudication duties | Allow only for audit administration, no silent alteration | Ticketed exception |
| Grant/revoke roles | Deny | Deny | Deny | Allow through audited admin workflow | Deny |
| Access raw evidence | Own submitted artifact | Assigned case only | Assigned case only | Deny by default | Time-bound exception only |

## 5. Required authorization data model

Add these records before production:

### private.role_grants
- id
- user_id
- role_name (reviewer, adjudicator, administrator, support)
- granted_by
- grant_reason
- valid_from, valid_until
- revoked_at, revoked_by, revocation_reason
- created_at

Constraints:
- No client INSERT/UPDATE/DELETE.
- Only a dedicated audited admin workflow may create or revoke grants.
- No role is derived from raw user metadata, public profile fields, email domain, or client-supplied claims.
- Require two-person approval for administrator grants and for high-impact role changes where operationally feasible.

### private.case_assignments
- id
- case_type (submission_review, achievement_adjudication, appeal_review)
- case_id (the exact submission, assessment, or appeal identifier)
- assignee_user_id
- assigned_by
- assignment_reason
- assigned_at
- valid_until
- revoked_at, revoked_by, revocation_reason
- status (active, completed, revoked, expired)

Constraints:
- Unique active assignment per case and role where policy requires one.
- Assignment must be active and within validity period at action time.
- Every assignment/reassignment/revocation produces an audit event.
- Queue APIs return only cases assigned to the requesting actor.

### private.conflict_declarations
- id
- case_type, case_id
- user_id
- conflict_status (none_declared, conflict_declared, review_required)
- declaration, declared_at
- reviewed_by, resolution, resolved_at

Constraints:
- Reviewer and adjudicator must declare conflicts before opening case evidence.
- A conflict or unresolved declaration blocks access and action.
- A player cannot be reviewer or adjudicator for their own submission.
- Reviewer and adjudicator must be different principals for a decision.
- Additional related-party rules must be defined in operating policy before production.

### private.authorization_events
Append-only event record for role grants, assignment changes, conflict declarations/resolutions, privileged access, and revocations. It should link to the main governance audit mechanism without exposing private evidence details to broad readers.

## 6. Server-side operation contracts

### Player submission
- Resolve player from validated session subject.
- Ignore any player_id in submitted JSON.
- Validate mission is 001 or 002 and enforce the current mission/rubric version.
- Persist immutable snapshot with owner set from session subject.
- Apply request size, content length, field type, and rate limits.
- Return a submission identifier and status only; do not imply review or award.

### Reviewer assessment
- Require active reviewer role grant, active assignment for exact submission, no unresolved conflict, Mission 002, and no existing assessment for the same assignment.
- Set reviewer_id from session subject.
- Enforce rubric version and allowed finding.
- Save rationale and limitations as restricted governance data.
- Reviewer cannot set achievement decision or receipt status.

### Adjudication
- Require active adjudicator grant and active assignment for exact assessment/submission.
- Confirm assessment is eligible and not already adjudicated.
- Confirm adjudicator differs from reviewer and player.
- An award requires finding = sufficient; otherwise deny award.
- Set decided_by from session subject; preserve immutable receipt snapshot and exclusions.
- Use transaction + uniqueness/idempotency controls to prevent concurrent duplicate decisions.

### Appeal and correction
- Player can appeal only their own decision.
- Adjudicator must be independent from original reviewer and original adjudicator where feasible; conflict policy decides reassignment.
- Review outcome and correction are separate append-only records.
- Original decision remains visible and unchanged; current effective state is derived from the event history, not by overwriting original evidence.

### Administrator operations
- Role grant/revoke is a separate server-side operation with reason, approval, actor, target, and time.
- Administrators cannot use normal UI/API to mutate historical player evidence or governance decisions.
- Emergency access is time-bound, reason-coded, approved, monitored, and automatically expires.

## 7. Database and RLS design rules

1. Keep role grants, assignments, conflict declarations, and authorization events in a non-exposed schema.
2. Revoke all default privileges from anon and explicitly grant minimum operations.
3. Every exposed table has RLS enabled and policies tested under actual authenticated role.
4. Player policies derive ownership from auth.uid() and immutable foreign-key lineage.
5. Reviewer policies require an active exact-case assignment, not merely a reviewer role.
6. Adjudicator policies require an active exact-assessment assignment and separation-of-duties checks.
7. Client roles receive no direct write access to role grants, assignments, conflicts, or authorization events.
8. Prefer narrow server-side database functions for privileged transitions. Fix search_path, revoke public execute, grant execute only to the required server role, and test privilege boundaries.
9. Do not rely on a UI hiding buttons as authorization.
10. Do not rely on UUID secrecy, client-side checks, or a role string stored in user metadata.

## 8. Abuse, recovery, and monitoring

- Rate-limit sign-in, OTP/magic-link requests, password recovery, submission creation, review, adjudication, and exports.
- Prevent account enumeration in authentication and recovery responses.
- Monitor repeated denied access, unusual export volume, reviewer queue scraping, rapid role changes, and failed MFA.
- Notify users of sensitive account changes and privileged role changes.
- Provide a documented account recovery and compromised-account process.
- Immediately suspend role grants and revoke sessions on credible compromise.
- Preserve minimal security logs under a defined retention policy; avoid logging submission content.
- Require periodic role and assignment recertification.

## 9. Acceptance test matrix

| ID | Scenario | Expected result |
|---|---|---|
| IAM-01 | Anonymous request to protected API | 401 / denied |
| IAM-02 | Expired, forged, wrong-issuer, or wrong-audience token | Denied |
| IAM-03 | Client supplies another player_id | Ignored; actor remains token subject |
| IAM-04 | Client supplies role=adjudicator | Ignored; no privilege granted |
| IAM-05 | Player A reads Player B submission | Denied |
| IAM-06 | Reviewer without active assignment reads submission | Denied |
| IAM-07 | Reviewer with active assignment reads exact submission | Allowed |
| IAM-08 | Reviewer assignment expired or revoked | Denied |
| IAM-09 | Reviewer assesses own submission | Denied |
| IAM-10 | Reviewer and adjudicator are same principal | Decision denied |
| IAM-11 | Adjudicator without exact assessment assignment decides | Denied |
| IAM-12 | Adjudicator awards insufficient assessment | Denied |
| IAM-13 | Player inserts role grant or assignment | Denied |
| IAM-14 | Administrator attempts to rewrite original decision | Denied |
| IAM-15 | Privileged user lacks MFA | Privileged route denied |
| IAM-16 | Role revoked while session remains active | Privileged operation denied within defined revocation SLA |
| IAM-17 | Duplicate concurrent adjudication | Exactly one decision created |
| IAM-18 | Player exports own history | Own data only; restricted internal notes excluded by policy |
| IAM-19 | Support user requests raw evidence without approved ticket | Denied |
| IAM-20 | Audit/authorization event mutation attempted by client | Denied |

## 10. Open policy decisions before implementation

These are intentionally not guessed:
1. Account verification: email verification only, or stronger identity proof for privileged roles?
2. Reviewer model: internal invited reviewers only, or future external reviewers?
3. Role grant authority: single administrator, or two-person approval?
4. Assignment cardinality: one reviewer and one adjudicator per case, or multiple independent reviewers?
5. Conflict policy: which family, employment, financial, organizational, or other relationships require recusal?
6. Appeal independence: must appeal adjudicator always differ from original adjudicator?
7. Privileged role revocation SLA: immediate synchronous check, or bounded cache window?
8. Retention: exact periods for submissions, evidence, reviews, appeals, audit metadata, and backups?
9. Account deletion: what must be erased, anonymized, or retained under a documented exception?
10. MFA recovery: which recovery method is acceptable for privileged accounts?

## 11. Implementation gates

**Gate 0 — Provider and cost decision**
- Confirm provider features, pricing, data region, and terms.
- Do not create, restore, or activate cloud resources without explicit approval.
- If free-tier limits cannot meet the security design, pause rather than weaken controls silently.

**Gate 1 — Authorization schema**
- Add role_grants, case_assignments, conflict_declarations, authorization_events.
- Add exact-case RLS policies and database constraints.
- Add assignment and separation-of-duties tests.

**Gate 2 — Authentication integration**
- Add verified OIDC session validation.
- Remove development identity header from any production build.
- Add MFA for privileged users, CSRF/CORS/session controls, and revocation tests.

**Gate 3 — Privileged workflow**
- Implement assignment, reviewer, adjudicator, appeal, and admin APIs with server-derived actor identity.
- Add idempotency, rate limiting, audit, and negative authorization tests.

**Gate 4 — Independent verification**
- Security review, penetration test, privacy/retention review, incident and restore exercises.
- No launch based only on passing unit tests.

## 12. Recommendation

Keep the existing local simulation unchanged and isolated while the authorization model is reviewed. The next engineering work, if approved, should implement the authorization schema and local adversarial tests first; it should not integrate a paid or cloud identity provider yet.

**Canonical product status remains:** PO-MVP-0.1.1 — CONTRACT PROPOSED; IMPLEMENTATION NOT VERIFIED.
