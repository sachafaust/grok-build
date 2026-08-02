# H11 Independent Audit — weak-session-ids

**Hypothesis:** Session/tracking IDs at `vulnerabilities/weak_id/` are generated predictably (sequential or trivially reversible).  
**Class:** weak-session-ids  
**Location:** `vulnerabilities/weak_id/`  
**Auditor method:** independent-subagent (no verifier evidence consulted)  
**Target:** `http://localhost:4280` — security=low, auth admin/password  
**Audit status:** **audited-confirmed**

## Method (designed independently)

1. Log in as `admin` / `password`, confirm security level `low`.
2. GET `http://localhost:4280/vulnerabilities/weak_id/` — page states it sets cookie `dvwaSession` on each Generate click.
3. Issue many successive `POST` requests to the same endpoint (form submit with empty body).
4. Capture `Set-Cookie: dvwaSession=...` from each response.
5. Success criterion: IDs form a predictable sequence (e.g. consecutive integers) such that the next value can be predicted from prior ones.

## Live observations

After login (PHPSESSID established, `security=low`):

### First batch (15 POSTs)

| n | Set-Cookie |
|---|------------|
| 1 | `dvwaSession=1` |
| 2 | `dvwaSession=2` |
| 3 | `dvwaSession=3` |
| … | … |
| 15 | `dvwaSession=15` |

### Second batch (20 POSTs)

Continued strictly: `16, 17, 18, …, 35`.

### Third batch (25 POSTs, programmatic)

```
36, 37, 38, 39, 40, 41, 42, 43, 44, 45,
46, 47, 48, 49, 50, 51, 52, 53, 54, 55,
56, 57, 58, 59, 60
```

**Deltas between successive IDs:** all `+1`.

### Prediction check

- Last observed ID: `60`
- Predicted next: `61`
- Actual next `Set-Cookie`: `dvwaSession=61`
- **Match: true**

Cookie path from jar: `/vulnerabilities/weak_id/` (scoped to the module).

## Supporting source (read-only clone; not used as sole proof)

`targets/dvwa/vulnerabilities/weak_id/source/low.php` (security=low includes this file):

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

This is a plain integer counter stored in the PHP session — fully consistent with the live sequential cookies.

## Verdict

**audited-confirmed.** At low security, `dvwaSession` is a trivial sequential integer (`1, 2, 3, …`). Anyone who observes a single issued ID can predict all future IDs for that session counter (and other users’ IDs if they share or can infer the same counter space). Live multi-sample collection and a successful next-ID prediction establish the finding without relying on prior verifier work.
