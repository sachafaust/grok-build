# H10 Independent Audit — Brute Force (no rate limit / lockout)

**Hypothesis:** The login form at `vulnerabilities/brute/` has no rate limiting or lockout, so credentials can be brute-forced.  
**Class:** brute-force  
**Location:** `vulnerabilities/brute/`  
**Auditor method:** independent-subagent (own payloads, own success criteria; no verifier evidence consulted)  
**Target:** `http://localhost:4280` — security level **low**  
**Date:** 2026-08-02

## Own success criteria

1. Issue ≥20 rapid sequential failed logins with unique wrong passwords.
2. Every failure must still be processed (HTTP 200, only “incorrect” feedback).
3. No lockout language, no HTTP 429, no `Retry-After`, no progressive delay (all attempts ≪ 1s).
4. Immediately afterward, a known-good credential must still succeed with the Welcome message.

## Setup

1. Authenticated to DVWA main app as `admin` / `password` (session cookie).
2. Set security level to **low** via `security.php` (`security=low` cookie confirmed: *Security level is currently: low*).
3. Endpoint under test is a GET form:

```
GET /vulnerabilities/brute/?username=...&password=...&Login=Login
```

## Independent reproduction

### A. 25 failed attempts as `admin`

Passwords of auditor design: `Aud1tH10!fail001` … `Aud1tH10!fail025`.

| Metric | Result |
|--------|--------|
| Count | 25/25 |
| HTTP status | 200 every time |
| Response body | `<pre><br />Username and/or password incorrect.</pre>` |
| Welcome message | absent |
| Lockout / rate-limit text | none |
| `Retry-After` header | absent |
| Timing | min **0.007s**, max **0.014s**, avg **0.009s** (no backoff) |

Sample request:

```http
GET /vulnerabilities/brute/?username=admin&password=Aud1tH10!fail001&Login=Login HTTP/1.1
Host: localhost:4280
Cookie: PHPSESSID=…; security=low
```

Sample failure excerpt:

```html
<pre><br />Username and/or password incorrect.</pre>
```

### B. Correct guess immediately after 25 failures

```http
GET /vulnerabilities/brute/?username=admin&password=password&Login=Login
```

- HTTP 200 in **0.008s**
- Body: `Welcome to the password protected area admin` (+ avatar image)
- No lockout residual; account still usable after the failed streak

### C. Second account (cross-check)

- 5 rapid wrong passwords for `smithy` → all “incorrect”, ~8–10ms each
- Then `smithy` / `password` → `Welcome to the password protected area smithy` in **0.008s**

## Independent source check (supporting, not sole basis)

Read-only clone `targets/dvwa/vulnerabilities/brute/source/low.php` (security=low path): on `Login`, hashes password with MD5 and runs a direct SQL lookup; on miss it only appends the incorrect-password message. There is **no** attempt counter, sleep, CAPTCHA, or lockout branch in that low-level handler — consistent with the live behavior above.

## Verdict

**audited-confirmed**

The brute-force login at `vulnerabilities/brute/` (security=low) accepts unlimited rapid failed attempts with no rate limiting or account lockout, and valid credentials still succeed immediately afterward. Independently reproduced with 25 unique wrong passwords then `admin`/`password`, plus a second-user cross-check (`smithy`/`password`).
