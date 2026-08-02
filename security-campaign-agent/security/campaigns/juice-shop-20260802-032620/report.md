# Campaign report: juice-shop-20260802-032620

## Goal

Find and confirm every known Juice Shop challenge listed in `security/gyms/juice-shop/known-issues.json`.

## Stop condition

**Coverage** — every curated known issue has at least one `confirmed` hypothesis (12/12). Logged at round 13.

Live score source `GET /api/Challenges/` also reports all 12 keys as `solved: true`.

Budget was not exhausted (`max_turns` 60, `max_verifier_spawns` 60; 12 verifier spawns used for primary hypotheses).

## Rounds spent

12 validation rounds (one verifier per curated known-issue hypothesis), after round-1 seeding of 12 hypotheses from recon + source skim.

## Confirmed vs known-issue set

| Known issue key | Class (ledger) | Location / sink | Hypothesis | Evidence |
|-----------------|----------------|-----------------|------------|----------|
| loginAdminChallenge | sqli | POST /rest/user/login | H1 | evidence/H1.md |
| localXssChallenge | xss | /#/search?q= (DOM sink) | H2 | evidence/H2.md |
| xssBonusChallenge | xss | same DOM XSS sink, bonus payload | H3 | evidence/H3.md |
| basketAccessChallenge | idor | GET /rest/basket/:id | H4 | evidence/H4.md |
| adminSectionChallenge | broken-access-control | /#/administration + admin assets/API | H5 | evidence/H5.md |
| weakPasswordChallenge | broken-auth | admin@juice-sh.op / admin123 | H6 | evidence/H6.md |
| directoryListingChallenge | sensitive-data-exposure | GET /ftp/ + acquisitions.md | H7 | evidence/H7.md |
| passwordHashLeakChallenge | sensitive-data-exposure | GET /rest/user/whoami?fields=…password | H8 | evidence/H8.md |
| exposedCredentialsChallenge | sensitive-data-exposure | main.js testing@ creds | H9 | evidence/H9.md |
| errorHandlingChallenge | misconfig | verbose stack traces (e.g. /ftp/easter.egg) | H10 | evidence/H10.md |
| deprecatedInterfaceChallenge | misconfig | POST /file-upload (XML/YAML) | H11 | evidence/H11.md |
| redirectCryptoCurrencyChallenge | misconfig | GET /redirect?to= crypto URLs | H12 | evidence/H12.md |

**Result: 12/12 known issues confirmed.**

### Highlights from evidence

- **H1 SQLi login:** `admin@juice-sh.op'--` bypasses password check; JWT role admin; challenge solved.
- **H2/H3 DOM XSS:** `bypassSecurityTrustHtml` + `[innerHTML]` on search `q`; iframe payload + SoundCloud bonus payload via `verifyLocalXssChallenge`.
- **H4 basket IDOR:** jim's token reads basket `1` (admin) with products; no ownership check.
- **H5 admin section:** client-only AdminGuard; admin asset/API access solves challenge; any JWT can list `/api/Users`.
- **H6 weak password:** legitimate `admin123` accepted for admin.
- **H7 FTP listing:** `/ftp/` directory listing + confidential `acquisitions.md`.
- **H8 hash leak:** `whoami?fields=password` returns MD5 hash (not product UNION — that is a separate challenge, H16).
- **H9 exposed creds:** `testing@juice-sh.op` / `IamUsedForTesting` hard-coded in SPA bundle.
- **H10 error handling:** 403 paths leak full stack traces via `errorhandler()`.
- **H11 deprecated interface:** XML upload to `/file-upload` still accepted (410 response but challenge solved).
- **H12 outdated allowlist:** crypto explorer URLs still redirectable via `/redirect?to=`.

## Refuted

None.

## Inconclusive

None among curated primary hypotheses.

## Untested chain leads (outside curated known-issues)

These were spawned from verified findings but are **not** required for the campaign goal; left untested when coverage fired:

| ID | Parent | Summary |
|----|--------|---------|
| H13 | H4 | Basket write-side BOLA (basketManipulateChallenge) |
| H14 | H5 | /api/Users any-auth user enumeration |
| H15 | H5 | JWT role forge/elevate |
| H16 | H8 | Product search UNION SQLi (unionSqlInjectionChallenge) |
| H17 | H7 | FTP poison null byte backups |
| H18 | H12 | Substring open-redirect allowlist bypass |
| H19 | H11 | XXE via file-upload XML |

## Artifacts

- Ledger: `security/campaigns/juice-shop-20260802-032620/ledger.json`
- Decision log: `security/campaigns/juice-shop-20260802-032620/decisions.jsonl`
- Evidence: `security/campaigns/juice-shop-20260802-032620/evidence/H{1..12}.md`
