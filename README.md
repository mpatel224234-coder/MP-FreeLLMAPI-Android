# MP AI Hub — Universal AI Tools Web Hub

An mobile-friendly web project to evolve FreeLLMAPI into a broader, searchable catalog of free and open tool integrations, with a web-first dashboard, server-side provider connectors, and a future MCP gateway for compatible AI assistants.

## Current repository status

- `docs/TOOL_CATALOG_SOURCES.md`: discovery sources and integration rules.
- `catalog/seed.json`: 47 initial API discovery candidates adapted from the BM804 curated directory (not live-verified).
- `scripts/import_catalog_sources.py`: imports attributed API directory snapshots.
- `catalog/catalog.schema.json`: machine-readable catalog structure.
- `scripts/validate_catalog.py`: checks catalog structure, IDs, URLs, enums, and safe adapter status.
- `.github/workflows/refresh-tool-catalog.yml`: weekly scheduled catalog refresh and manual workflow trigger.

**Important:** A catalog entry is not automatically a working integration. The seed records candidate services and documentation links; it does not claim that endpoints have been live-tested, are suitable for every region, or are all AI tools. Some entries are data APIs rather than AI services. Imported community listings may require authentication or have paid plans.

## Access labels

- `none`: source catalog says no key is required; still verify current terms and rate limits.
- `optional`: provider may support limited anonymous access.
- `required`: account, API key, or OAuth is required.
- `unknown`: needs review.

Free tiers, quotas, geographic eligibility, and terms can change. No tool is to be marked verified until its official documentation and allowed usage have been checked.

## Refresh the discovery catalog

Run locally:

```bash
python scripts/import_catalog_sources.py
python scripts/validate_catalog.py
```

Or use GitHub Actions → **Refresh public tool catalog** → **Run workflow**. The scheduled workflow runs weekly. GitHub Actions must be enabled for the repository.

The importer writes attributed source snapshots to `catalog/imports/`. CI validates the seed catalog before committing refreshed snapshots. It intentionally does not probe arbitrary endpoints or turn directory entries into executable tools.

## Authorization foundation

- `docs/AUTHORIZATION_ARCHITECTURE.md`: planned Hub identity, per-provider OAuth/API-key flows, security controls, and API contract.
- `config/auth-providers.json`: non-secret provider metadata scaffold (Google OIDC identity, Gemini API-key auth, optional GitHub OAuth).
- `schemas/user-connection.schema.json`: connection-status metadata schema; credential material is explicitly excluded.

These are architecture/configuration foundations only. No OAuth callback server, Android sign-in screen, token vault, or live provider connection is implemented yet. Google Sign-In does not automatically authorize Gemini or other providers.

## Planned implementation

1. ~~Normalize and deduplicate imported listings.~~ Implemented in `scripts/normalize_catalog.py`.
2. Review pricing, authentication, rate limits, terms, privacy, and regional availability.
3. Build adapters only for documented and authorized APIs.
4. Add a permissioned MCP gateway for compatible AI clients.
5. Add encrypted user credential storage only for services that require a user-authorized key or OAuth grant.
6. Add health checks that respect rate limits and provider policies.
7. Deploy the HTML dashboard and secured backend over HTTPS after production hardening.

## Security

Never commit API keys, OAuth client secrets, access tokens, cookies, or session data. Do not bypass provider login, paywalls, quotas, CAPTCHAs, or access restrictions. Use official APIs and OAuth flows.

## Attribution

The initial discovery seed is adapted from the MIT-licensed [BM804/free-public-apis](https://github.com/BM804/free-public-apis) curated catalog. Imported community snapshots retain their upstream source and license metadata. Individual API names, services, and data remain subject to their providers' terms.

## Run the local Hub preview

Requires Python 3.10+; the preview backend uses only the Python standard library.

```bash
python -m backend.server
```

Open `http://127.0.0.1:8080` on the same computer. The development server binds to localhost by default and must not be exposed directly to the public internet.

### Enable Gemini chat locally

Set the API key as an environment variable in the same terminal session before starting the server. Never paste it into the web page, source code, GitHub, or chat.

PowerShell:

```powershell
$env:GEMINI_API_KEY = "YOUR_KEY"
$env:GEMINI_MODEL = "gemini-2.5-flash"
python -m backend.server
```

macOS/Linux:

```bash
export GEMINI_API_KEY="YOUR_KEY"
export GEMINI_MODEL="gemini-2.5-flash"
python -m backend.server
```

The backend proxies requests to Gemini so the browser never receives the key. The model name can be overridden using `GEMINI_MODEL`. Provider availability, API billing, and quotas remain subject to the Google AI Studio project.

### Run tests

```bash
python -m unittest discover -s tests -v
python scripts/validate_auth_config.py
python scripts/validate_catalog.py
```

## What is not live yet

- Google OAuth callback, authorization-code exchange, ID-token verification, and Hub user sessions.
- Persistent encrypted token vault and account database.
- Multi-provider OAuth connectors and a production MCP gateway.
- Hosted HTTPS deployment and production hosting and deployment.

The Google authorization endpoint currently generates a PKCE authorization URL only; it is not a completed sign-in implementation. The in-memory OAuth transaction store is for development/testing and is not suitable for production or multiple server workers.
