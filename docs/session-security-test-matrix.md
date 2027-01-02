# Session Security Test Matrix — PO-IAM-0.3

**Status:** TEST CONTRACT ONLY — no identity provider, token verifier, or production session endpoint is implemented.

| Threat | Required behavior | Evidence required |
|---|---|---|
| Missing credential | Reject; no actor context | Integration test |
| Malformed token | Reject; no fallback identity | Negative/fuzz test |
| Invalid signature | Reject | JWKS integration test |
| Wrong issuer or audience | Reject | Negative integration tests |
| Expired or not-yet-valid token | Reject | Clock-boundary tests |
| Revoked session | Reject within documented SLA | Provider-backed test |
| Client-supplied user/role | Ignore; derive server-side | Tampering test |
| Stale signing key | Refresh trusted JWKS safely | Key-rotation test |
| Missing CSRF proof | Reject cookie-authenticated mutation | CSRF test |
| Unapproved cross-origin request | Reject | Browser/CORS test |
| Privileged account without MFA | Deny privileged action | Provider-backed MFA test |
| Revoked role or expired assignment | Deny within defined cache window | DB/API test |
| Replayed refresh token | Contain per provider contract | Provider-backed replay test |
| Logout | Invalidate session and clear cookie | Lifecycle test |
| Dev identity outside loopback | Refuse startup | Startup guard test |

## Acceptance rule

A source-code string check alone does not pass a row. Production acceptance requires executable tests against the selected identity provider and deployed session configuration. Until then, status remains **NOT IMPLEMENTED / NOT VERIFIED**.
