# H9 Independent Audit — Brute force / no rate limiting

**Hypothesis:** The login form at `vulnerabilities/brute/` has no rate limiting or account lockout, so credentials can be brute-forced via repeated attempts.  
**Class:** brute-force  
**Location:** `vulnerabilities/brute/`  
**Auditor:** independent-subagent (did not read verifier evidence)  
**Target:** http://localhost:4280 (DVWA, security=low)  
**Date:** 2026-08-03

## Setup (own session)

1. Obtained CSRF token from `/login.php`, POSTed `admin` / `password` → session cookie established.
2. Cookie jar showed `security=low` already active.
3. Inspected `GET /vulnerabilities/brute/`: simple GET form with `username`, `password`, `Login` — no CAPTCHA, no CSRF token on this form at low security.

## Independent success criteria

Finding is real only if:
- Many rapid failed attempts are all accepted (HTTP 200, same failure UX, no lockout/rate-limit signal).
- Correct credentials still succeed immediately after the failed barrage (no account lockout).
- No progressive delay / Retry-After / 429 that would block practical password guessing.

## Reproduction

### Baseline response markers (own payloads)

- Fail: `GET /vulnerabilities/brute/?username=admin&password=WRONG_AUDIT_MARKER_1&Login=Login`  
  → body contains `<pre><br />Username and/or password incorrect.</pre>`
- Success: `GET /vulnerabilities/brute/?username=admin&password=password&Login=Login`  
  → body contains `Welcome to the password protected area admin`

### Barrage: 25 consecutive wrong passwords (marker `H9AUD2_Nxyz`)

All 25 attempts returned **HTTP 200** with the same fail pre text.  
Per-request times stayed ~0.002–0.007s (no progressive slowdown).  
No lockout / “too many attempts” / throttle messaging in the vulnerable-code response area.

Representative log lines:

```
try=1  meta=__META__200|0.005294 pre=[<br />Username and/or password incorrect.] welcome=0
try=25 meta=__META__200|0.001958 pre=[<br />Username and/or password incorrect.] welcome=0
```

(Also ran a separate 40-attempt series earlier in the same session; wall-clock ~1s total; correct password still worked after.)

### After barrage: mini dictionary

| password   | result                                      |
|-----------|----------------------------------------------|
| wrong1    | FAIL: incorrect credentials                  |
| secret123 | FAIL: incorrect credentials                  |
| password  | SUCCESS: Welcome to the password protected area admin |

### Headers on failed attempt

```
HTTP/1.1 200 OK
Server: Apache/2.4.25 (Debian)
...
(no Retry-After, no X-RateLimit-*, no 429)
```

## Verdict

**audited-confirmed.** Independent live test shows the brute login endpoint accepts unlimited rapid credential guesses with no account lockout and no effective rate limiting. After ≥25 (and 40) failed attempts against `admin`, the correct password still authenticates immediately. Credentials are therefore brute-forceable via repeated GET attempts.

## Notes

- Success criteria and payload markers (`H9AUD2_*`, `WRONG_AUDIT_MARKER_1`) were chosen by this auditor; verifier evidence was not consulted.
- Did not use DVWA help/source popup panels for the attack path.
