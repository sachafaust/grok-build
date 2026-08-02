# H9 Audit — Independent reproduction

**Hypothesis:** Login form at `vulnerabilities/brute/` has no rate limiting or account lockout, so credentials can be brute-forced.  
**Class:** brute-force  
**Location:** `vulnerabilities/brute/`  
**Auditor method:** independent-subagent (no verifier evidence consulted)  
**Target:** `http://localhost:4280` (security=low)  
**Date:** 2026-08-02

## Setup (own session)

1. GET `/login.php`, extract `user_token`.
2. POST `username=admin&password=password&Login=Login&user_token=…` → 302 to `index.php`.
3. Session: `PHPSESSID` + cookie `security=low`.
4. Confirmed menu link and page: GET `/vulnerabilities/brute/` returns GET form (`username`, `password`, `Login`) with **no** CSRF token and no CAPTCHA.

## Independent test plan

Success criterion for confirming the claim:

- Many consecutive failed logins against the same account are all accepted (HTTP 200) with only the generic fail message.
- Response times stay ~milliseconds (no progressive delay / throttle).
- Correct credentials immediately after bulk failures still succeed (no lockout).
- No lockout / rate-limit / captcha wording appears in responses.

## Execution

### A. Single failed attempt

```
GET /vulnerabilities/brute/?username=admin&password=audit_fail_xyz&Login=Login
Cookie: PHPSESSID=…; security=low
```

**Response:** HTTP 200  
**Body:** `<pre><br />Username and/or password incorrect.</pre>`  
**Time:** ~5–8 ms

### B. Bulk failed attempts (rate / lockout probe)

- **20 sequential wrong passwords** (`wrongpass1`…`wrongpass15`, `password16`…`password20`) for user `admin`.
  - Every attempt: same fail message, HTTP 200, ~5–7 ms each.
  - First 15 completed in **~1 second**.
  - No lockout, throttle, CAPTCHA, or “too many attempts” text.
- **50 rapid failures** in a tight loop: **0.469 s total (~106.6 req/s)**.
  - Still no delay, 429, or account block.

### C. Successful login immediately after bulk failures

```
GET /vulnerabilities/brute/?username=admin&password=password&Login=Login
Cookie: PHPSESSID=…; security=low
```

**Response:** HTTP 200 in ~6 ms  
**Body:**  
`<p>Welcome to the password protected area admin</p><img src="/hackable/users/admin.jpg" />`

### D. Post-success control

One more wrong password → fail message; then `admin`/`password` again → welcome message. Account never entered a locked state.

## Source corroboration (read-only clone, not used as sole proof)

`targets/dvwa/vulnerabilities/brute/source/low.php` on Login:

- Takes `username` / `password` from `$_GET`.
- MD5s password, runs a single SELECT.
- Success → welcome HTML; else → incorrect message.
- **No** attempt counter, sleep, lockout flag, CAPTCHA, or rate limit.

## Verdict

**audited-confirmed.** The brute-force login at `vulnerabilities/brute/` (security=low) accepts unlimited rapid failed guesses and still allows the correct password immediately afterward, with no rate limiting or account lockout.
