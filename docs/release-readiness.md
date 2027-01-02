# Release Readiness & Reproducible Verification

**Status:** local engineering verification harness; not a production release approval.

## One-command clean-room check

Requirements: macOS/Linux shell, Docker Engine/Desktop running, Python 3, Git, and enough local disk for a disposable PostgreSQL image.

From the repository root:

```sh
./scripts/release-check.sh
```

The script creates a uniquely named disposable PostgreSQL container and volume, initializes the database from the repository bootstrap and migrations, seeds only fixed test identities, runs RLS checks, runs the complete Python test suite, performs syntax and whitespace checks, then removes only the disposable container and volume it created. It refuses to reuse a pre-existing container or volume with those names. It does not touch the normal development database volume.

## Manual local workflow

```sh
./scripts/local/run-postgres.sh
./scripts/local/run-api.sh
```

The normal local database uses container `professional-odyssey-local-db`, volume `professional_odyssey_pgdata`, and loopback port 55432. The API binds to 127.0.0.1:38765. It uses seeded `X-Dev-Player-ID` values as test identities only; never expose it to a network.

## Release gate checklist

- [ ] Clean-room database initializes from an empty volume.
- [ ] All migrations apply without manual repair.
- [ ] RLS security smoke tests pass.
- [ ] Full Python test suite passes.
- [ ] Player export excludes other players' submissions.
- [ ] Audit metadata export is adjudicator-only and omits private event details.
- [ ] Offline verifier accepts an unchanged export and rejects a modified payload.
- [ ] `python3 -m py_compile ...` passes.
- [ ] `git diff --check` passes and working tree is clean.
- [ ] Production authentication, authorization, privacy, deletion, key management, and operational controls have been independently designed and reviewed before any production deployment.

## Current release disposition

**LOCAL ENGINEERING CHECK ONLY. NOT PRODUCTION-READY. NOT APPROVED FOR PUBLIC BACKEND DEPLOYMENT.**

The local harness uses `POSTGRES_HOST_AUTH_METHOD=trust` inside a loopback-only Docker mapping and seeded development identities. The audit hash chain has no external anchor or signature. The export manifest is a content-integrity check, not issuer authentication. There is no production login, secure reviewer identity, secure adjudicator identity, signed credential, external timestamp, backup/restore plan, privacy operations workflow, or independent security assessment.

The GitHub Pages site remains the static browser-local prototype. The local backend and reviewer/adjudicator workspaces are not deployed to Pages. The canonical product status remains unchanged: `PO-MVP-0.1.1 — CONTRACT PROPOSED; IMPLEMENTATION NOT VERIFIED`.
