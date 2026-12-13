# Universal Free Tools Catalog — Discovery Sources

This repository is building a searchable directory of tools and APIs that can be integrated legitimately.

> This is a discovery seed, not a claim that every listed tool has a free API or can be called without authentication. Each integration must be checked against its official documentation, current pricing, terms, rate limits, and authentication requirements before it is marked usable.

## Discovery sources

| Source | Scope | Initial use |
|---|---|---|
| https://github.com/chid/awesome-free-ai | Curated free AI tools, APIs, platforms, local/self-hosted resources | Seed AI categories; re-check each entry |
| https://github.com/kritagyadubey/awesome-tools | Curated free, open-source and free-tier tools | Broader cross-category discovery |
| https://github.com/public-apis/public-apis | Public API directory | Find public APIs; verify current status and auth |
| https://github.com/tashfeenahmed/freellmapi | Free LLM provider adapters and model catalog | Study provider adapters, quotas and keyless support |
| https://freellmapi.co/models | FreeLLMAPI model catalog | Discover current model endpoints and limits |

## Categories to index

- LLMs and chat
- Image generation and image editing
- Video generation and editing
- Audio, speech and transcription
- Search and research
- Coding and developer utilities
- Documents, OCR and translation
- Productivity and project management
- Data, charts and analytics
- Automation and workflow tools
- Local and self-hosted models/services

## Required metadata for every catalog entry

Every imported entry should record:

- `id`: stable internal identifier
- `name` and `description`
- `category` and `tags`
- `official_url` and `documentation_url`
- `integration_type`: REST, MCP, SDK, CLI, web-only, local
- `auth_type`: none, API key, OAuth, account login, unknown
- `pricing_type`: open-source, permanently free, free tier, trial, paid, unknown
- `free_quota` and `rate_limits`, when officially documented
- `license` and `terms_url`
- `data_handling` / privacy notes
- `last_verified_at` and `verification_status`
- `adapter_status`: discovered, reviewed, implemented, tested, disabled

## Import and verification rules

1. Import directory metadata and links; do not blindly copy third-party code or scrape private content.
2. Prefer official APIs, official SDKs and documented MCP servers.
3. Do not bypass sign-in, API keys, paywalls, rate limits, CAPTCHAs or provider restrictions.
4. Never harvest, embed or publish private API keys, cookies, session tokens or OAuth secrets.
5. A tool is **keyless** only after its documented public endpoint has been tested without credentials and its terms permit that use.
6. A browser-accessible free website is not automatically an API and may not be automatable.
7. Keep source attribution and comply with each repository's license before reusing code.
8. Re-verify free-tier availability and quotas regularly; free plans change.

## Initial implementation milestones

1. ~~Build a normalized catalog importer.~~ Implemented as `scripts/normalize_catalog.py`.
2. ~~Deduplicate by canonical URL and provider identifier.~~ Canonical URL and fallback name/category deduplication implemented.
3. Add a human review queue for auth, pricing, terms and privacy.
4. Implement adapters only for verified, documented integrations.
5. Expose compatible tools through an MCP gateway with per-tool permissions.
6. Add automated health checks that respect provider rate limits.

## Status

- Discovery source list: seeded
- Full directory import: workflow configured; execution pending
- Normalized review queue: implemented; generated after imports
- Per-entry verification: not yet run
- Tool adapters: not yet implemented
- MCP gateway: not yet implemented
