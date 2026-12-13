# MP-FreeLLMAPI-Android — Universal Tools Hub

An Android-friendly project to evolve FreeLLMAPI into a broader, searchable catalog of free and open tool integrations, with a future MCP gateway for compatible AI assistants.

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
7. Build Android UI and packaging after the backend and integration layer are tested.

## Security

Never commit API keys, OAuth client secrets, access tokens, cookies, or session data. Do not bypass provider login, paywalls, quotas, CAPTCHAs, or access restrictions. Use official APIs and OAuth flows.

## Attribution

The initial discovery seed is adapted from the MIT-licensed [BM804/free-public-apis](https://github.com/BM804/free-public-apis) curated catalog. Imported community snapshots retain their upstream source and license metadata. Individual API names, services, and data remain subject to their providers' terms.
