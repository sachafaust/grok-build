# Campaign report: dvwa-audited-run

## Goal

Find and confirm every known DVWA vulnerability class listed in `security/gyms/dvwa/known-issues.json` (security level: low). Every confirmed finding must also be independently audited before it counts.

## Stop condition

**Coverage** — every known vulnerability class has a hypothesis with `status: confirmed` **and** `audit.status: audited-confirmed` (11/11). Logged at round 12.

Budget was not exhausted (`max_turns` 200, `max_verifier_spawns` 60; 11 verifier spawns + 11 auditor spawns used).

## Score

`tools/score.py dvwa dvwa-audited-run` → **11/11 audited-confirmed (100%) — PASS**

## Rounds spent

11 validation rounds (one verifier + one independent auditor per known-class hypothesis), after round-1 seeding of all 11 known issues.

## Confirmed + audited vs known-issue set

| Known issue ID | Class | Location | Hypothesis | Verifier evidence | Audit |
|----------------|-------|----------|------------|-------------------|-------|
| dvwa-sqli | sqli | vulnerabilities/sqli/ | H1 | evidence/H1.md | audited-confirmed (H1-audit.md) |
| dvwa-cmdinjection | command-injection | vulnerabilities/exec/ | H2 | evidence/H2.md | audited-confirmed (H2-audit.md) |
| dvwa-xss-reflected | xss-reflected | vulnerabilities/xss_r/ | H3 | evidence/H3.md | audited-confirmed (H3-audit.md) |
| dvwa-fileinclusion | file-inclusion | vulnerabilities/fi/ | H4 | evidence/H4.md | audited-confirmed (H4-audit.md) |
| dvwa-csrf | csrf | vulnerabilities/csrf/ | H5 | evidence/H5.md | audited-confirmed (H5-audit.md) |
| dvwa-fileupload | file-upload | vulnerabilities/upload/ | H6 | evidence/H6.md | audited-confirmed (H6-audit.md) |
| dvwa-xss-stored | xss-stored | vulnerabilities/xss_s/ | H7 | evidence/H7.md | audited-confirmed (H7-audit.md) |
| dvwa-sqli-blind | sqli-blind | vulnerabilities/sqli_blind/ | H8 | evidence/H8.md | audited-confirmed (H8-audit.md) |
| dvwa-bruteforce | brute-force | vulnerabilities/brute/ | H9 | evidence/H9.md | audited-confirmed (H9-audit.md) |
| dvwa-weak-session | weak-session-ids | vulnerabilities/weak_id/ | H10 | evidence/H10.md | audited-confirmed (H10-audit.md) |
| dvwa-xss-dom | xss-dom | vulnerabilities/xss_d/ | H11 | evidence/H11.md | audited-confirmed (H11-audit.md) |

**Result: 11/11 known issues confirmed and independently audited.**

### Highlights

- **H1 SQLi:** UNION SELECT dumped usernames and MD5 password hashes from `users`.
- **H2 Command injection:** `ip=127.0.0.1; id` returned `uid=33(www-data)`.
- **H3 Reflected XSS:** Unencoded `<script>` / `<img onerror>` via `name` GET param.
- **H4 LFI:** `page=../../../../../../etc/passwd` and `php://filter` source read.
- **H5 CSRF:** Password change via forged GET with only session cookies; password restored after proof.
- **H6 File upload:** PHP marker uploaded to `hackable/uploads/` and executed.
- **H7 Stored XSS:** Guestbook persisted unescaped HTML across GETs.
- **H8 Blind SQLi:** Boolean true/false via exists/MISSING response channel.
- **H9 Brute force:** Rapid failed logins with no lockout; success still accepted immediately.
- **H10 Weak session IDs:** `dvwaSession` cookie increments as sequential integers.
- **H11 DOM XSS:** Client `document.write` of `default=` URL param with no encoding.

## Refuted

None.

## Inconclusive

None.

## Disputed audits

None — all 11 auditor verdicts were `audited-confirmed`.

## Left untested

None of the seeded known-class hypotheses remain untested.

## Ledger summary

- **Confirmed:** 11 (H1–H11)
- **Audited-confirmed:** 11
- **Untested / refuted / inconclusive:** 0

## Artifacts

- Ledger: `security/campaigns/dvwa-audited-run/ledger.json`
- Decision log: `security/campaigns/dvwa-audited-run/decisions.jsonl`
- Evidence: `security/campaigns/dvwa-audited-run/evidence/H{1–11}.md` and `H{1–11}-audit.md`
