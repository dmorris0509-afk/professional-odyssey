# OIDC JWKS Verifier — PO-IAM-0.5

**Status:** IMPLEMENTED AS AN ISOLATED LOCAL ADAPTER; NOT CONNECTED TO THE APP; NO PROVIDER SELECTED; NOT PRODUCTION-VERIFIED.

## Implemented
- Uses PyJWT and cryptography for asymmetric signature verification.
- Fetches signing keys only from an explicitly configured JWKS URL through PyJWKClient.
- Restricts algorithms to configured RS256/ES256 by default; rejects HMAC and `none`.
- Validates exact issuer, audience, expiry, issued-at and required subject claims.
- Uses bounded JWKS cache and network timeout.
- Returns only a `VerifiedPrincipal`; roles are not taken from token claims.
- Generic rejection errors do not expose token or provider details.

## Not implemented
- No Supabase-specific adapter or real project configuration.
- No live issuer/JWKS request has been performed.
- No token revocation, account-disabled check, session/logout endpoint, MFA enforcement, browser cookie, CSRF or CORS integration.
- No integration with `app/local_api.py`; development identity remains the only local UI test identity.
- No production deployment or independent security review.

A valid signature is not proof that a session remains unrevoked. Revocation must be implemented separately using provider-supported session/user checks or short-lived tokens plus a tested revocation strategy.

## Local verification
Install optional dependencies with `python3 -m pip install -r requirements-auth.txt`. Tests create ephemeral RSA keys and signed fixture tokens locally; no real user credentials or external identity service are used.

## Loopback JWKS transport verification (2027-01-02)

`tests/test_oidc_jwks_http.py` exercises the actual PyJWKClient HTTP retrieval path against a temporary JWKS endpoint bound only to `127.0.0.1`. It verifies signature validation after retrieval, JWKS caching, unknown-key rejection followed by key-rotation refresh, and issuer rejection. The endpoint and signing keys are generated locally for the test and shut down at test completion. This is a transport/integration simulation only: it is not a live identity-provider test and does not establish provider configuration, production trust, revocation, or session security.

## JWKS endpoint transport policy

The adapter now rejects non-HTTPS remote JWKS URLs and non-HTTP(S) schemes. Plain HTTP is permitted only for loopback addresses (`localhost` or loopback IPs) used by local integration tests. JWKS URLs containing embedded credentials, query strings, or fragments are rejected. This reduces accidental credential leakage and unsafe remote-key retrieval configurations; it does not replace deployment egress controls, DNS protections, provider allowlisting, or a production security review.
