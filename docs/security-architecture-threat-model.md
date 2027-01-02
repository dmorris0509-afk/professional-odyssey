# Professional Odyssey Ω∞ — Production Security Architecture & Threat Model

**Artifact:** PO-SEC-0.1  
**Status:** DESIGN PROPOSAL — NOT APPROVED, NOT IMPLEMENTED, NOT A SECURITY CERTIFICATION  
**Scope:** Mission 001 and Mission 002 only, plus scoped review, adjudication, appeal/correction, audit, and export records.  
**Environment distinction:** Current MacBook backend is a local simulation. This document defines a future production boundary; it does not make the existing backend production-safe.

## 1. Security objectives

1. A player can access and export only their own profile, submissions, decisions, appeals, and corrections.
2. A reviewer can access only assigned Mission 002 submissions and can create only scoped assessments.
3. An adjudicator can make decisions only within explicit authorization and only against eligible assessments.
4. Reviewer assessment and achievement adjudication remain separate actions and records.
5. No client-supplied identity, role, player ID, status, or award claim is trusted.
6. Private evidence is not public by default; sharing is explicit, scoped, revocable where feasible, and auditable.
7. Every privileged action has an attributable actor, authorization basis, timestamp, and append-only event record.
8. Deletion, retention, appeal, correction, and legal-hold obligations are designed before launch.
9. Security controls fail closed: missing identity, assignment, permission, or required evidence means deny, not infer.

## 2. Proposed trust boundaries

- **Public web / LinkedIn:** discovery and community only. No privileged application operations, no scraping, no bulk engagement automation.
- **Browser client:** untrusted. It may submit player content and request actions, but cannot decide ownership, reviewer role, award eligibility, or adjudication status.
- **Identity provider:** authenticates users and issues verifiable sessions. Production candidate: Supabase Auth or another reviewed OIDC provider, selected only after a cost and security gate.
- **Application/API boundary:** validates session, resolves subject from verified token, checks rate limits and input schemas, and applies workflow authorization. Never accept the development identity header in production.
- **Database:** authoritative persistence with RLS as defense in depth; server-side authorization must also check assignment and workflow state.
- **Reviewer/adjudicator workspaces:** separate routes and permissions, MFA required for privileged roles, no shared accounts.
- **Evidence storage:** private object storage, per-object authorization, short-lived signed URLs, malware/content scanning where appropriate, size/type limits, no public buckets.
- **Audit and export:** audit metadata separated from evidence content; export is least-privilege and privacy-filtered.

## 3. Identity and role model

### Authentication
- Require verified email or another approved identity proof before account activation.
- Require MFA for reviewers, adjudicators, and administrators; prefer phishing-resistant passkeys/WebAuthn.
- Use short-lived access tokens, rotating refresh tokens, secure cookies where browser architecture permits, CSRF protection for cookie-authenticated writes, and explicit session revocation.
- Resolve the actor exclusively from validated server-side session claims. Ignore player IDs or role labels in request bodies and untrusted user metadata.

### Authorization
- Player: own profile and own submissions; own decision/appeal/correction history; no ability to write assessments or adjudications.
- Reviewer: read only submissions explicitly assigned to them; submit one scoped assessment per assignment; cannot award or change decisions.
- Adjudicator: read eligible assessments and issue separate decisions; cannot assess their own submission; separation-of-duties policy should prevent reviewer and adjudicator from being the same person on a given case.
- Administrator: manage accounts and role assignments through a separate audited administrative workflow; cannot silently rewrite evidence, assessments, decisions, or audit events.
- Support operator: no default access to raw evidence; time-bound, ticketed, audited break-glass access only when strictly necessary.

Role grants must be stored in protected server-managed tables, never accepted from client metadata. Use explicit assignment records with grantor, reason, scope, start/end, revocation, and audit event. Review assignment should be per submission, not merely a global reviewer role.

## 4. Threat model

| Threat / abuse case | Impact | Required controls | Verification evidence |
|---|---|---|---|
| Spoofed player identity or role header | Cross-account access or unauthorized review/award | Verified sessions; server-derived subject; reject dev headers in production | Forged-header tests and auth integration tests |
| IDOR / guessed submission UUID | Private submission disclosure | Ownership checks in API and RLS; non-enumerable IDs are not a control | Player A/B isolation tests for every endpoint and export |
| Reviewer accesses unassigned submission | Evidence confidentiality breach | Per-submission reviewer assignment; query and RLS enforce assignment | Assigned/unassigned reviewer matrix |
| Reviewer awards own or related submission | Conflict of interest | Separation of duties; conflict declarations; adjudicator independence | Self-review and same-actor adjudication negative tests |
| Client forges sufficient finding or award | False achievement receipt | Assessment and decision tables writable only by trusted server workflow; strict transitions | Direct REST/SQL privilege tests |
| Duplicate/replayed requests | Duplicate assessments, appeals, or decisions | Idempotency keys, unique constraints, transaction boundaries, replay detection | Concurrency and replay tests |
| Malicious upload / oversized evidence | Malware, storage abuse, resource exhaustion | Allowlisted types, size caps, malware scanning, quarantine, no inline execution | Upload validation and malware test suite |
| XSS / injection in submitted content | Session theft or unauthorized actions | Contextual output encoding, CSP, parameterized SQL, input validation | SAST/DAST and payload tests |
| CSRF / session theft | Account takeover and unauthorized submission | Secure cookies, SameSite, CSRF tokens, origin checks, session rotation | Browser security tests |
| Brute force / scraping / denial of service | Account compromise or service disruption | Rate limits, abuse monitoring, quotas | Rate-limit and load tests |
| Audit ledger tampering or deletion | Loss of accountability | Restricted DB owner access, external immutable/WORM anchor, signed checkpoints, independent monitoring | Reconciliation and tamper exercise |
| Export leaks another player's data | Privacy breach | Subject-scoped server query, field allowlist, no global audit detail in player export | Export red-team and schema snapshot tests |
| Backup exposure or unbounded retention | Long-lived sensitive data leak | Encryption, least privilege, retention schedule, tested deletion propagation | Restore, deletion, and retention evidence |
| Privileged insider misuse | Unauthorized access or altered outcomes | MFA, least privilege, separation of duties, approvals, immutable logs, periodic review | Access recertification and incident drills |
| Dependency / supply-chain compromise | API or data compromise | Pinned dependencies, lockfiles, updates, secret scanning, CI provenance | Dependency scan and build attestations |

## 5. Data classification and privacy

- **Public:** approved product descriptions, public mission instructions, explicitly public achievement metadata.
- **Private player data:** profile, submissions, raw artifacts, appeal grounds, personal identifiers.
- **Restricted governance data:** reviewer rationale, adjudicator rationale, assignment/conflict records, audit details.
- **Secrets:** API keys, signing keys, database credentials, session secrets. Never place in browser bundles, Git, logs, or exports.

Default to private. Collect only fields necessary for the two missions. Do not solicit sensitive personal information or confidential employer/customer records. Require redaction and consent for interview or third-party material. Keep raw artifacts separate from public-facing receipts.

### Retention and deletion
Before launch, publish a retention schedule per data class and legal basis. Support account closure and deletion requests, including evidence objects, derived exports, caches, and backups according to a documented schedule. If a record must be retained for an appeal, fraud investigation, or legal obligation, disclose the narrow exception and restrict access. Never promise immediate deletion from immutable backups unless the system can prove it.

## 6. Application and database controls

- Production API validates JWT signature, issuer, audience, expiry, and subject using a supported library.
- Database connections use TLS; secrets from managed secret storage; no trust authentication.
- RLS enabled on every exposed table. Revoke default privileges from anon; explicitly grant the minimum operations to authenticated.
- Use security-definer functions only when required, with fixed search_path, explicit execute grants, ownership review, and tests for privilege escalation.
- Keep role and assignment tables in a non-exposed schema; do not grant direct client writes.
- Use server-side transaction functions for assessment, adjudication, appeal review, correction, and audit events.
- Enforce state transitions and uniqueness in database constraints as well as application code.
- Add reviewer assignment, conflict-of-interest, idempotency, and export-job records before production.
- Do not let users update original submission snapshots, reviewer assessments, adjudication decisions, or audit events. Corrections are new linked records.
- Protect audit chain with serialized append or an external anchoring service; current local hash chain alone is insufficient.

## 7. Workflow integrity

1. Player submits a versioned Mission 001 or Mission 002 snapshot.
2. Mission 001 receipt confirms structural submission only.
3. Mission 002 enters a pending queue; an authorized reviewer must be assigned.
4. Reviewer submits a scoped finding and limitations; reviewer cannot issue an award.
5. An independent adjudicator evaluates the finding and issues an award or denial with a reason.
6. Player may appeal; an independent adjudicator reviews the appeal.
7. Corrections append a new record; original decision remains preserved.
8. Player export includes only the player's own records and clearly distinguishes player statements, reviewer findings, and adjudicator decisions.

No Mission 003 or later expansion is included in this security scope.

## 8. Incident response and operations

- Maintain an incident contact, severity matrix, containment steps, evidence-preservation procedure, and user notification criteria.
- Revoke sessions and privileged assignments rapidly.
- Rotate compromised secrets and signing keys; document key version and revocation.
- Monitor authentication failures, privilege changes, unusual export volume, cross-tenant denials, and audit-chain gaps.
- Backups must be encrypted, access-controlled, and restore-tested.
- Conduct periodic access recertification, dependency updates, and independent penetration testing before broad launch.

## 9. Production release gates

**Gate A — Architecture approval**
- [ ] Select identity provider and confirm cost/terms.
- [ ] Approve data map, retention schedule, deletion behavior, and privacy notice.
- [ ] Approve role/assignment matrix and conflict-of-interest policy.
- [ ] Approve threat model and abuse response.

**Gate B — Secure implementation**
- [ ] Replace development identity header with verified OIDC/JWT session.
- [ ] Add reviewer assignment and adjudicator separation-of-duties checks.
- [ ] Review every RLS policy and exposed table grant.
- [ ] Add CSRF/CORS/CSP/session controls, rate limiting, and input/output protections.
- [ ] Add private evidence storage and upload scanning only if artifact uploads are enabled.
- [ ] Add idempotency and concurrency controls.
- [ ] Implement deletion, retention, backup, and restore operations.
- [ ] Add externally anchored audit integrity and key management if signed receipts are required.

**Gate C — Independent verification**
- [ ] Threat-model review by a qualified independent reviewer.
- [ ] Automated SAST, dependency, secret, and DAST scans.
- [ ] Authorization matrix tests, including adversarial cross-player/reviewer tests.
- [ ] Penetration test and remediation of critical/high findings.
- [ ] Incident-response and backup-restore exercises.

**Gate D — Explicit release approval**
- [ ] Document unresolved risks and named risk owner.
- [ ] Verify no test identities, secrets, local trust auth, or debug routes in production.
- [ ] Confirm privacy notice and user-facing claim boundaries.
- [ ] Approve deployment separately. Passing tests alone is not approval.

## 10. Current implementation gap register

| Current local condition | Production gap | Disposition |
|---|---|---|
| Seeded development identity header | No real authentication; actor is spoofable | Must replace, never deploy |
| API hard-codes reviewer/adjudicator UUIDs | No dynamic assignment or secure role administration | Must replace |
| Local Docker uses PostgreSQL trust auth | No production DB authentication/TLS | Local only |
| API runs loopback with subprocess psql | No production application runtime or managed connection pool | Local only |
| Reviewer queue returns all unreviewed Mission 002 records | No per-submission assignment | Must add |
| No conflict-of-interest enforcement | Same-person review/adjudication risk | Must add |
| Audit chain is DB-local SHA-256 | Privileged owner can rewrite/rebuild; no external anchor | Not tamper-proof |
| Export uses SHA-256 manifest only | No issuer signature or trusted timestamp | Integrity check only |
| No evidence upload service | No malware scanning/storage lifecycle | Do not accept real uploaded evidence |
| No rate limiting or abuse monitoring | Availability and abuse risks | Must add |
| No production retention/deletion workflow | Privacy obligations unresolved | Must define before launch |

## 11. Decision

**Recommendation:** keep the current local build isolated. Do not restore or provision a cloud backend, connect real players, accept confidential evidence, publish reviewer access, or issue externally relied-upon credentials until Gates A–C are complete and Gate D is explicitly approved.

**Canonical product status remains:** PO-MVP-0.1.1 — CONTRACT PROPOSED; IMPLEMENTATION NOT VERIFIED.
