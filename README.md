# Professional Odyssey Ω∞
Browser-local prototype of the two-mission MVP contract.

## Scope
- Mission 001 — The $100,000 Decision: structural submission of a strategy brief.
- Mission 002 — Test One Assumption: artifact submission marked for scoped human review; no automated award.
Missions 003–005 and later concepts are not part of this MVP implementation.

## Run locally
Open index.html in a modern browser. No dependencies, paid service, or build step required.

## Data and privacy
Submissions are stored in browser localStorage on the device and browser used. No server, account system, authentication, sync, or public submission sharing. Export records before clearing browser data.

## Recognition limits
Mission 001 confirms required fields were submitted only. Mission 002 is not reviewed by this application and receives no achievement automatically. Neither submission certifies competence, demand, ownership, revenue, or real-world outcomes.

## Deployment
GitHub Actions publishes the static site to GitHub Pages from the main branch.

## Local API development (simulation only)

Start the local PostgreSQL harness, then start the loopback API:

```sh
./scripts/local/run-postgres.sh
./scripts/local/run-api.sh
```

The API listens on `http://127.0.0.1:38765`. It accepts `X-Dev-Player-ID` only as a **test identity header** for two seeded local identities (`00000000-0000-0000-0000-000000000001` and `...0002`). This is not authentication and must never be exposed to a network or deployed. The API supports only Mission 001 and Mission 002; Mission 002 submissions remain pending scoped human review and no API route can create reviewer assessments or achievement decisions.

Run the API integration tests after the database harness is running:

```sh
python3 -m unittest tests.test_local_api -v
```
