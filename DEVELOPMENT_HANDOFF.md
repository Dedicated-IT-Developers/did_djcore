# DID-DJCore upgrade checkpoint

Status: IN PROGRESS. Do not publish or deploy this checkpoint as a release.

Completed in this iteration:
- Added login and registration identifier budgets separate from network budgets to package session and API views.
- Hash package fixed-window limiter cache keys using Django salted_hmac.
- Namespaced session view budgets and API login/register network budgets.
- Trusted proxy middleware sets ASGI scope scheme after validating a trusted peer and protocol.
- Documented new knobs in START-HERE and changelog. Existing .env values override defaults.

Focused checks (Django 6.1.4, local memory cache, API sample): system check passed; 100 distinct invalid-credential login attempts from one IP returned 401; same identifier returned 20 x 401 then 429; raw target email absent in local memory cache keys. Trusted peer changed ASGI scheme to https and untrusted peer left it http.

Remaining before release:
- Add durable automated tests for both session and API, across IPs, concurrent Redis requests, outages, Retry-After, spoofing and all proxy/header cases.
- Review security of high shared-network defaults and endpoint-wide DRF rate limits; examples retain explicit older rate values. Assess denial-of-service tradeoffs and registration enumeration.
- Complete authentication flows, private storage security, database/Redis options, headers, media and cloud features in approved plan.
- Consolidate and reconcile all docs and agent guidance, create hosting guides, run integration and migration tests.
- Build and inspect wheel/sdist and test installed consumer. Previous distributions do not include these changes.
- Verify real provider deployments separately. No real Redis, cPanel, Render, Windows/IIS, or existing database migration was tested here.
