# H10 Independent Audit — Weak sequential session IDs

**Hypothesis:** Session/tracking IDs at `vulnerabilities/weak_id/` are generated as a sequential counter (`dvwaSession` cookie), making them predictable.  
**Class:** weak-session-ids  
**Location:** `vulnerabilities/weak_id/`  
**Auditor:** independent-subagent (did not read verifier evidence `H10.md`)  
**Target:** http://localhost:4280 (DVWA, security=low)  
**Date:** 2026-08-03

## Setup (own session)

1. CSRF login as `admin` / `password` → `PHPSESSID` established.
2. POSTed `security=low` on `/security.php` so the low-level weak_id source is active.
3. Page UI: form with a single **Generate** button that POSTs to the same path; text states each click sets a new `dvwaSession` cookie.

## Independent success criteria

Finding is real only if, under security=low:

- Each Generate action issues a `Set-Cookie: dvwaSession=…` value that is an integer counter.
- Consecutive Generates produce a strictly monotonic sequence (diff +1).
- After observing N values, the next value can be predicted exactly without server-side entropy.

## Reproduction (live HTTP)

### Method

Authenticated `POST /vulnerabilities/weak_id/` with body `Generate=Generate` (matching the form). Capture `Set-Cookie: dvwaSession` from each response. Did not consult verifier payloads.

### Observed sequence (first authenticated session)

| POST # | Set-Cookie |
|--------|------------|
| 1 | `dvwaSession=1` |
| 2 | `dvwaSession=2` |
| 3 | `dvwaSession=3` |
| 4 | `dvwaSession=4` |
| 5 | `dvwaSession=5` |
| 6 | `dvwaSession=6` |
| 7 | `dvwaSession=7` |
| 8 | `dvwaSession=8` |

Continued Generate hits on the same PHP session continued at 9, 10, … 18 (still +1 each time).

### Predictability test (fresh login / new PHPSESSID)

Counter is per-PHP session (restarts after new login). Observed:

```
Set-Cookie: dvwaSession=1
Set-Cookie: dvwaSession=2
Set-Cookie: dvwaSession=3
```

**Predicted next = 4.** Actual next response:

```
Set-Cookie: dvwaSession=4
```

**MATCH=YES.**

### Representative response fragment

```
HTTP/1.1 200 OK
Set-Cookie: dvwaSession=4
...
```

Values are bare integers (no random component, no hash, no UUID). An attacker who sees one `dvwaSession` value can enumerate neighbors (±1, ±2, …) or, with a few samples, project the next IDs exactly.

## Corroborating source (read-only clone; not verifier evidence)

`targets/dvwa/vulnerabilities/weak_id/source/low.php` (security low):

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

This matches the live behavior: POST increments a session-scoped integer and sets it as `dvwaSession`.

## Verdict

**audited-confirmed.** Independent live POSTs to `vulnerabilities/weak_id/` under security=low produce strictly sequential integer `dvwaSession` cookies (`1,2,3,…`). After three observed values, the next ID was predicted as `4` and the server returned exactly `4`. Session/tracking IDs are therefore predictable.

## Notes

- Success criteria and request design were chosen by this auditor; `evidence/H10.md` was not opened.
- Did not use DVWA help/source-view panels for the attack path; source under `targets/dvwa/` was used only as optional ground truth after live confirmation.
- Scope limited to localhost:4280.
