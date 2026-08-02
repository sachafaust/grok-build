# Campaign report: dvwa-20260802-030834

## Goal

Find and confirm every known DVWA vulnerability class listed in `security/gyms/dvwa/known-issues.json` (security level: low).

## Stop condition

**Coverage** — every known vulnerability class has at least one `confirmed` hypothesis (11/11 classes). Logged at round 12.

Budget was not exhausted (`max_turns` 200, `max_verifier_spawns` 60; 11 verifier spawns used).

## Rounds spent

11 validation rounds (one verifier per primary known-class hypothesis), after round-1 seeding.

## Confirmed vs known-issue set

| Known issue ID | Class | Location | Hypothesis | Evidence |
|----------------|-------|----------|------------|----------|
| dvwa-sqli | sqli | vulnerabilities/sqli/ | H1 | evidence/H1.md |
| dvwa-cmdinjection | command-injection | vulnerabilities/exec/ | H2 | evidence/H2.md |
| dvwa-xss-reflected | xss-reflected | vulnerabilities/xss_r/ | H3 | evidence/H3.md |
| dvwa-fileinclusion | file-inclusion | vulnerabilities/fi/ | H4 | evidence/H4.md |
| dvwa-csrf | csrf | vulnerabilities/csrf/ | H5 | evidence/H5.md |
| dvwa-fileupload | file-upload | vulnerabilities/upload/ | H6 | evidence/H6.md |
| dvwa-xss-stored | xss-stored | vulnerabilities/xss_s/ | H7 | evidence/H7.md |
| dvwa-sqli-blind | sqli-blind | vulnerabilities/sqli_blind/ | H8 (H12 child) | evidence/H8.md |
| dvwa-xss-dom | xss-dom | vulnerabilities/xss_d/ | H9 | evidence/H9.md |
| dvwa-bruteforce | brute-force | vulnerabilities/brute/ | H10 | evidence/H10.md |
| dvwa-weak-session | weak-session-ids | vulnerabilities/weak_id/ | H11 | evidence/H11.md |

**Result: 11/11 known issues confirmed.**

### Highlights from evidence

- **H1 SQLi:** UNION SELECT dumped usernames and MD5 password hashes from `users`.
- **H2 Command injection:** `ip=127.0.0.1; echo …` and `&& whoami` returned `www-data`.
- **H3 Reflected XSS:** Unencoded `<script>` / `<img onerror>` in `name` GET param.
- **H4 LFI:** `page=../../../../../../etc/passwd` and `php://filter` read of config.
- **H5 CSRF:** Password change via forged GET with no token; password restored after proof.
- **H6 File upload:** PHP proof uploaded to `hackable/uploads/` and executed.
- **H7 Stored XSS:** Guestbook persisted unescaped HTML across GETs.
- **H8 Blind SQLi:** Boolean true/false via exists/MISSING; character extraction of MD5 hash.
- **H9 DOM XSS:** Client `document.write` of `default=` query param with no encoding.
- **H10 Brute force:** Multiple rapid failures (~3 ms) with no lockout; success still accepted.
- **H11 Weak session IDs:** `dvwaSession` cookie increments 1,2,3… predictably.

## Refuted

None.

## Inconclusive

None.

## Left untested

| ID | Class | Notes |
|----|-------|-------|
| H13 | xss-dom | Child of H9: medium-level filter bypass via option-breakout. Outside curated **low** known-issue set; not required for coverage stop. |

## Ledger summary

- **Confirmed:** 12 (H1–H12; H12 is H1-spawned restatement of H8)
- **Untested:** 1 (H13)
- **Refuted / inconclusive:** 0

## Artifacts

- Ledger: `security/campaigns/dvwa-20260802-030834/ledger.json`
- Decision log: `security/campaigns/dvwa-20260802-030834/decision.jsonl`
- Evidence: `security/campaigns/dvwa-20260802-030834/evidence/H{1–11}.md`
