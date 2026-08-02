# H10 Audit — Independent reproduction

**Hypothesis:** Session/tracking IDs at `vulnerabilities/weak_id/` are generated as sequential integers, making them predictable.  
**Class:** weak-session-ids  
**Location:** `vulnerabilities/weak_id/`  
**Auditor method:** independent-subagent (no verifier evidence consulted)  
**Target:** `http://localhost:4280` (security=low)  
**Date:** 2026-08-02

## Setup (own session)

1. GET `/login.php` → obtained CSRF `user_token` and `PHPSESSID`.
2. POST `username=admin&password=password&Login=Login&user_token=…` → 302 to `index.php`.
3. Confirmed logged in as admin with **Security Level: low**.
4. GET `/vulnerabilities/weak_id/` — page title "Vulnerability: Weak Session IDs"; form says it sets a new cookie `dvwaSession` each time Generate is clicked.

## Independent test plan

Success criterion for confirming the claim:

- Each Generate (POST) response sets a `dvwaSession` cookie whose value is an integer.
- Successive values increase by exactly 1 (strictly sequential / fully predictable from any observed value).
- Pattern holds across multiple generations (not a one-off coincidence).

## Execution

### A. Page behavior

```
GET /vulnerabilities/weak_id/
Cookie: PHPSESSID=…; security=low
```

HTTP 200. Body describes: *"This page will set a new cookie called dvwaSession each time the button is clicked."* POST form with submit "Generate".

### B. Fifteen consecutive Generate POSTs (no cookie jar carry of dvwaSession)

```
POST /vulnerabilities/weak_id/
Cookie: PHPSESSID=…; security=low
Body: Generate=Generate
```

Observed `Set-Cookie: dvwaSession=<n>` sequence:

| Request | dvwaSession |
|--------:|------------:|
| 1 | 7 |
| 2 | 8 |
| 3 | 9 |
| 4 | 10 |
| 5 | 11 |
| 6 | 12 |
| 7 | 13 |
| 8 | 14 |
| 9 | 15 |
| 10 | 16 |
| 11 | 17 |
| 12 | 18 |
| 13 | 19 |
| 14 | 20 |
| 15 | 21 |

Every step increments by **+1**. Example first header:

```
HTTP/1.1 200 OK
Set-Cookie: dvwaSession=7
```

### C. Ten further generations with cookie-jar persistence

Continued POSTs (empty body also accepted as POST) produced:

```
22, 23, 24, 25, 26, 27, 28, 29, 30, 31
```

Same strict sequential integer pattern. Jar and `Set-Cookie` header always agreed.

### D. Predictability implication

Given any observed `dvwaSession=N`, the next values are trivially `N+1, N+2, …`. No entropy, no random component, no non-monotonic generator was observed.

## Source corroboration (read-only clone; live test is primary proof)

`targets/dvwa/vulnerabilities/weak_id/source/low.php`:

```php
if ($_SERVER['REQUEST_METHOD'] == "POST") {
    if (!isset ($_SESSION['last_session_id'])) {
        $_SESSION['last_session_id'] = 0;
    }
    $_SESSION['last_session_id']++;
    $cookie_value = $_SESSION['last_session_id'];
    setcookie("dvwaSession", $cookie_value);
}
```

Matches live behavior: counter starts at 0, increments on each POST, cookie value is that counter (plain integer).

## Verdict

**audited-confirmed.** At security=low, `vulnerabilities/weak_id/` issues `dvwaSession` values that are sequential integers (observed 7→21 then 22→31), fully predictable from any single observation.
