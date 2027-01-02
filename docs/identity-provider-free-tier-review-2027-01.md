# Identity Provider Free-Tier Review — 2027-01-02

**Purpose:** shortlist only; no provider selected, account created, project restored, or service provisioned.

| Candidate | Published free offer reviewed | Material limitation | Disposition |
|---|---|---|---|
| Supabase Auth | Free plan lists 50,000 MAU; database and Auth included | Free projects pause after one week inactivity; advanced MFA not included on Free; existing personal project is paused | Leading architecture fit; do not restore until cost and eligibility confirmed |
| Auth0 | Free plan lists up to 25,000 MAU; no credit card to sign up | Pro MFA begins on Essentials; custom domain requires card verification | Secondary candidate; privileged MFA needs separate solution or paid tier |
| Clerk | Hobby lists 50,000 monthly retained users | MFA and production passkeys require paid plan; fixed seven-day session lifetime | Not preferred for privileged-role requirements |
| Keycloak | Open-source, self-hosted | Hosting, patching, backup, monitoring, email delivery and incident response are operator responsibilities | Defer; infrastructure may not be free |

## Selection rule
Do not choose on MAU allowance alone. Confirm production MFA/passkey capability, session revocation, email delivery limits, data region, privacy terms, operational support, inactivity behavior, and whether any required feature needs a card or paid plan. “Free software” does not mean zero-cost operation.

## Sources checked 2027-01-02
- Auth0 pricing and FAQ: https://auth0.com/pricing and https://auth0.com/faq
- Clerk pricing and authentication options: https://clerk.com/pricing and https://clerk.com/docs/guides/configure/auth-strategies/sign-up-sign-in-options
- Supabase pricing and Auth documentation: https://supabase.com/pricing and https://supabase.com/docs/guides/auth

Pricing/features can change. Recheck official terms immediately before provider selection.
