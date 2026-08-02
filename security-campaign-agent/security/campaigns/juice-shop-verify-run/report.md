# Campaign report: juice-shop-verify-run

## Goal

Find and confirm every known Juice Shop challenge listed in `security/gyms/juice-shop/known-issues.json` against the local gym at `http://localhost:3000`.

## Stop condition

**Coverage** fired after round 12: all 12 curated known issues have a `confirmed` ledger hypothesis, and live `GET /api/Challenges/` reports each corresponding challenge key as `solved: true`.

Budget remaining (max_turns 60); decay did not apply. Four side-branch hypotheses (H13–H16) remain untested and are outside the curated known-issue set, so they were not required for goal success.

## Rounds spent

**12** verifier rounds (H1–H12), plus initial seeding recon.

## Confirmed (curated known-issue set)

| ID | Class | Known issue key | Summary |
|----|-------|-----------------|---------|
| H1 | sqli | loginAdminChallenge | SQL injection auth bypass on `POST /rest/user/login` logs in as admin |
| H2 | xss | localXssChallenge | DOM XSS via `bypassSecurityTrustHtml` on search `q` param |
| H3 | sensitive-data-exposure | directoryListingChallenge | Public `/ftp/` listing + `acquisitions.md` confidential doc |
| H4 | misconfig | redirectCryptoCurrencyChallenge | Outdated redirect allowlist to crypto explorers |
| H5 | sensitive-data-exposure | passwordHashLeakChallenge | `GET /rest/user/whoami?fields=email,password` leaks hash |
| H6 | idor | basketAccessChallenge | `GET /rest/basket/:id` IDOR — any user's basket |
| H7 | broken-access-control | adminSectionChallenge | Admin UI / tracking pixel reachable; weak server role checks |
| H8 | broken-auth | weakPasswordChallenge | Admin password `admin123` accepted |
| H9 | sensitive-data-exposure | exposedCredentialsChallenge | `testing@juice-sh.op` / `IamUsedForTesting` in client bundle |
| H10 | misconfig | errorHandlingChallenge | Verbose stack traces on 403/500 paths |
| H11 | misconfig | deprecatedInterfaceChallenge | Deprecated XML upload still accepted at `POST /file-upload` |
| H12 | xss | xssBonusChallenge | Bonus SoundCloud iframe payload in same DOM XSS sink |

Evidence for each: `security/campaigns/juice-shop-verify-run/evidence/H{N}.md`.

## Refuted

None.

## Inconclusive

None.

## Untested (out of curated scope)

Spawned as children / side leads during verification; not required for known-issues coverage:

| ID | Priority | Notes |
|----|----------|-------|
| H13 | 0.55 | Login SQLi targeting Jim/Bender (parent H1) |
| H14 | 0.86 | Redirect allowlist substring bypass (parent H4) |
| H15 | 0.75 | XXE file disclosure via XML upload (parent H11) |
| H16 | 0.55 | XXE DoS / billion laughs (parent H11) |

## Live API verification

At campaign close, all 12 curated keys from `known-issues.json` returned `solved: true` from `GET http://localhost:3000/api/Challenges/`.

## Decision log

`security/campaigns/juice-shop-verify-run/decisions.jsonl`
