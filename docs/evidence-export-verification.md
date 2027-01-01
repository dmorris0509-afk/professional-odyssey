# Evidence Export & Verification — local development

## Player package
With the local API running, open the player interface at `http://127.0.0.1:38765/` and use the seeded Player A or Player B test identity. Request `GET /api/export/player` with that identity to receive a portable JSON package containing only that player's profile, full mission submission snapshots, linked reviewer findings, achievement decisions, appeal/review history, and receipt corrections. The export deliberately excludes the global audit ledger and other players' records.

## Governance audit metadata package
`GET /api/export/audit` is restricted to the seeded adjudicator test identity. It exports event identifiers, entity references, event types, actors, timestamps, and hash links. It deliberately excludes audit `details`, which can contain private before/after record content. This is governance metadata, not a public player credential.

## Offline integrity check
Save an API response as a JSON file and run:

```sh
python3 scripts/verify_export.py path/to/export.json
```

The verifier checks the SHA-256 digest of the canonical JSON payload and schema version. Any payload edit invalidates the manifest.

## Assurance limits
- SHA-256 detects changes relative to the manifest; it does not authenticate the issuer or prove who generated the package.
- No digital signature, trusted timestamp, external hash anchor, or independent identity provider is configured.
- The API's `X-Dev-Player-ID` header is a seeded local test identity, not authentication.
- Exported player submissions are player-provided content. Reviewer findings and adjudicator decisions are separately labeled records, not independent proof of external facts.
- No package proves competence, business success, investment skill, customer demand, IP ownership, revenue, or real-world outcomes.
- This is local development only. Do not put confidential or sensitive real-world evidence into the seeded test environment.
- The export includes a player's submitted content. Treat the resulting file as private and share it only intentionally.
