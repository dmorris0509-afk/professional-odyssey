# Production Identity Gate — PO-IAM-0.2

**Status:** DESIGN / LOCAL HARDENING ONLY — NO PRODUCTION AUTHENTICATION IMPLEMENTED.

The local API accepts `X-Dev-Player-ID` only when `PO_ENABLE_DEV_IDENTITY=1` is explicitly set. The normal module entry point fails closed by default. Startup now requires an explicit `PO_AUTH_MODE=local_dev` plus the development identity opt-in, or refuses to start. `PO_AUTH_MODE=oidc_production` requires issuer, audience, and an HTTPS JWKS URL, rejects development identity, and still refuses startup until production request-authentication integration is implemented. `scripts/local/run-api.sh` opts into this development-only identity simulation for loopback tests. This is not authentication: any local process able to reach the loopback port can choose one of the seeded test IDs.

Do not expose this server to a LAN, reverse proxy, tunnel, public interface, or production deployment. Do not use real personal data or real credentials. Do not copy the development flag into production configuration.

## Production replacement contract

1. Select and cost-review an OIDC provider before provisioning. No provider is selected or activated here.
2. Validate signed tokens server-side: signature, issuer, audience, expiry, not-before, and key rotation.
3. Derive actor identity only from the verified subject claim. Ignore client-supplied actor IDs and role claims.
4. Use secure HttpOnly, Secure, SameSite cookies where appropriate; add CSRF protection for cookie-authenticated mutations.
5. Enforce strict CORS, TLS, rate limits, request-size limits, session revocation, and privileged MFA.
6. Re-check active role, case assignment, conflict status, and separation of duties for every privileged operation.
7. Keep secrets out of source control, browser storage, logs, and exports.
8. Add negative integration tests for missing, malformed, expired, wrong-issuer, wrong-audience, revoked, and role-escalated sessions.

## Gate status

- [x] Development identity disabled by default in API module.
- [x] Local launcher explicitly opts into test identity mode.
- [ ] Real OIDC provider selected after cost/terms review.
- [ ] Signed-token validation and session lifecycle implemented.
- [ ] Privileged MFA and recovery controls verified.
- [ ] CSRF/CORS/TLS/rate-limit controls verified in deployment environment.
- [ ] Independent security review completed.

Until every production item is complete, the application remains a local development prototype, not a production identity system.


## Startup configuration gate

- `PO_AUTH_MODE=local_dev` and `PO_ENABLE_DEV_IDENTITY=1`: permitted only on loopback by the local launcher.
- `PO_AUTH_MODE=oidc_production`: requires `PO_OIDC_ISSUER`, `PO_OIDC_AUDIENCE`, and `PO_OIDC_JWKS_URL` (HTTPS remote endpoint). Development identity must be disabled. The current API deliberately refuses to start in this mode because the OIDC verifier is not wired into request authentication.
- Missing, malformed, or unsupported mode/configuration fails closed. No environment variable alone can currently activate production mode through the API entry point.
