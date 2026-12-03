# NEXORA Developer Identity and API Keys — Implementation Plan

## Selected sign-in methods
NEXORA will support both:
- Email + password, with verified email before a developer account can issue API keys.
- Google sign-in using OAuth 2.0 Authorization Code flow with PKCE and server-side client secret.

## Data model
Migration `0002_nexora_developer_identity.sql` creates:
- `nexora_users`
- `nexora_oauth_accounts`
- `nexora_sessions`
- `nexora_email_verification_tokens`
- `nexora_oauth_states`
- `nexora_api_keys`

Only SHA-256 digests of session, verification, OAuth state, and API key tokens are persisted. Raw API keys are returned once at creation and cannot be recovered later.

## API key format and tiers
Prefixes are identifiers, not secrets:
- Free: `nx_free_`
- Medium: `nx_pulse_`
- High: `nx_apex_`
- Max: `nx_omega_`

A user's selected tier must be checked against a server-side entitlement record before a key is issued. A browser-provided tier value is never authoritative. Until paid entitlements and billing are implemented, only the Free tier may be activated; higher tiers are catalog entries and must remain unavailable.

## Required server-side configuration before enabling sign-in
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `NEXORA_AUTH_SESSION_SECRET` (high-entropy secret)
- `NEXORA_EMAIL_PROVIDER_API_KEY`
- `NEXORA_EMAIL_FROM` (verified sender identity)
- Public application origin / Google OAuth redirect URI

Never put these values in Vite variables, source files, GitHub commits, or client-side storage.

## Security requirements
- Use secure, HttpOnly, SameSite cookies for browser sessions.
- Verify email before enabling API-key creation.
- Use password hashing with a unique salt and a deliberately expensive KDF.
- Validate Google ID-token issuer, audience, signature, expiry, nonce/state, and PKCE.
- Store only API-key hashes; compare digests server-side.
- Rate-limit registration, login, verification, OAuth callbacks, and API-key creation.
- Enforce per-key tier, quotas, and revocation at the gateway.
- Never trust a tier supplied by the browser or API caller.
- Do not expose password hashes, OAuth tokens, session tokens, or API-key hashes.
- Do not enable public key issuance until migrations, email delivery, OAuth callback, account recovery, abuse limits, and integration tests are deployed and verified.

## Deployment boundary
This document and schema are preparatory. They do not create live accounts, register a Google OAuth application, configure email delivery, deploy the migration, or expose a working public API-key service. Those steps require the account owner to configure provider credentials and run the migration in the correct Cloudflare D1 database.
