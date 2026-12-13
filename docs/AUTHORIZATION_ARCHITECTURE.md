# Central Authorization Architecture

Status: design scaffold; not a deployed or executable OAuth service.

## Goals

- One Google identity sign-in for the Universal Tools Hub account.
- Separate, explicit provider connections for third-party services.
- Support OAuth 2.0 / OpenID Connect where providers offer it, API-key credentials where that is the provider's documented method, and anonymous public APIs where permitted.
- Let users review, disconnect, and revoke individual connections.
- Expose only authorized tools to the MCP gateway.

## Important distinction

Google Sign-In authenticates a person to this Hub. It does not grant access to Gemini API, Gmail, or unrelated third-party accounts. Each provider grant is separate. Gemini API keys are API-key authentication, not OAuth. Do not request Gmail scopes unless a future Gmail feature genuinely needs them.

## Planned authorization flow

1. Android app opens the Hub backend's authorization-start endpoint.
2. Backend creates a one-time state value, PKCE verifier/challenge, and nonce where OIDC requires it; stores the transaction server-side with a short expiry.
3. App opens the provider's official authorization page in the system browser.
4. Provider redirects to the registered backend callback URI.
5. Backend validates state, issuer, audience, redirect URI, nonce, and PKCE as applicable, then exchanges the code server-side.
6. Backend stores provider tokens encrypted at rest. Access tokens are never embedded in the APK, source repository, logs, or analytics.
7. Backend returns only a non-secret connection status to the app.
8. Tool calls are authorized server-side against the user's active connection and granted scopes.

## Required security controls

- Authorization Code flow with PKCE for public/mobile clients; no implicit flow.
- Exact registered redirect URIs; no wildcard callbacks.
- Random, single-use state and nonce; short transaction expiry.
- Least-privilege scopes and incremental consent.
- Encrypt refresh/access tokens using a managed key service or equivalent envelope encryption. Keep encryption keys separate from the database.
- Never log credentials, authorization codes, cookies, or token responses.
- Revoke provider grants and delete local token material on disconnect.
- Refresh tokens server-side with rotation/replay handling where supported.
- Per-user and per-provider rate limits; audit connection events without recording secrets.
- Validate provider issuer and token audience; do not trust arbitrary callback parameters.
- Do not bypass provider login, consent, quotas, CAPTCHAs, or paid restrictions.

## Provider connection types

| Type | Example | Handling |
|---|---|---|
| Hub identity | Google OIDC sign-in | Identifies the Hub user; separate from provider data access |
| OAuth/OIDC connection | A provider with official OAuth | Per-provider consent and server-side token exchange |
| API key | Gemini API key or another documented key-based API | User enters key into a secure backend flow; encrypt at rest |
| Anonymous API | Public endpoint documented for unauthenticated use | No user credential; still enforce terms and rate limits |
| Unsupported/manual | No supported API or authorization mechanism | Do not automate browser sessions or scrape protected features |

## API contract (planned)

- `GET /auth/providers`: list providers and supported connection methods.
- `POST /auth/{provider}/start`: begin an OAuth transaction; returns an authorization URL.
- `GET /auth/{provider}/callback`: registered server callback.
- `GET /me/connections`: return provider, status, scopes, and expiry metadata only.
- `DELETE /me/connections/{provider}`: revoke where supported and remove local credentials.
- `POST /me/api-keys/{provider}`: accept a provider API key over TLS, validate using a low-risk documented request, encrypt, and return status only.
- `GET /me/tools`: return tools available under the user's current connections.

These routes are a contract proposal, not implemented endpoints.

## Android client rules

- Use the system browser / supported AppAuth-style authorization flow.
- Keep client IDs (which are public identifiers) in build configuration; never ship client secrets.
- Do not store provider refresh tokens in plain SharedPreferences or assets.
- The app receives connection status, not raw provider tokens.
- Google identity sign-in must request only identity scopes. Additional Google product scopes require separate, feature-specific consent.

## Current implementation status

This repository currently contains the discovery catalog and CI importer. It does not yet contain a backend, Android app module, OAuth callback server, database, token vault, or working provider adapters. Those must be built and tested before claiming authorization works.
