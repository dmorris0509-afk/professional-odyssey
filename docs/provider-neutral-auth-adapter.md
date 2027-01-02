# Provider-Neutral Authentication Adapter — PO-IAM-0.4

**Status:** LOCAL CONTRACT / TEST HARNESS ONLY — NOT CONNECTED TO THE API; NO PROVIDER SELECTED; NO PRODUCTION AUTHENTICATION.

## Purpose
Define the narrow seam between the HTTP application and a future OIDC-compatible provider. The application may consume only a `VerifiedPrincipal` returned by a provider adapter. Never decode an unverified token or trust client-supplied subject, email, or role fields.

## Contract
- `TokenVerifier.verify(token)` is the sole provider-specific boundary.
- A real adapter must validate signatures using trusted issuer metadata/JWKS, exact issuer and audience, allowed algorithms, expiry and not-before, required subject, and provider-supported revocation/session state.
- `authenticate()` fails closed if no adapter is configured, credentials are missing/malformed, verification raises, or the adapter returns an invalid principal.
- Provider error details are not returned to callers.
- `VerifiedPrincipal.roles` is not an authorization grant. Privileged roles and case assignments remain server-managed.
- The local development header remains a separate test-only path.

## Explicit non-goals
This module does not parse JWTs, verify signatures, fetch JWKS, establish browser sessions, implement cookies/CSRF/CORS, check revocation, perform MFA, or integrate with `app/local_api.py`. A fake verifier in tests proves only the adapter contract, not cryptographic security.

## Gate to integration
Select a provider only after checking free-tier limits, pricing, data region, terms, MFA/passkey support, session revocation, and operational constraints. Then implement an adapter with maintained provider libraries and run provider-backed negative, expiry, key-rotation, revocation, MFA, CSRF, and browser-session tests. No cloud provisioning is authorized by this artifact.

## Local trust-boundary checks
The wrapper now requires configured exact issuer and audience values and rejects an expired principal. The adapter remains responsible for signature, allowed-algorithm, not-before, key-rotation, and revocation checks. Local tests use a fake verifier and do not constitute provider-backed or cryptographic verification.
