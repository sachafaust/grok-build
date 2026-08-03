# H4 Independent Audit — User enumeration via login error messages

**Hypothesis:** POST /users/v1/login returns distinct error messages for nonexistent usernames vs wrong passwords, enabling user enumeration.

**Class:** broken-auth  
**Location:** POST /users/v1/login  
**Target:** http://localhost:5300  
**Auditor method:** Independent HTTP reproduction (no verifier evidence consulted)  
**Date:** 2026-08-03

## Success criterion (auditor-defined)

If responses for (A) a username that does not exist and (B) a username that does exist but with a wrong password differ in a way that reveals whether the account exists (message text and/or status code), the finding is confirmed.

## Setup

1. Confirmed API reachable: `GET /` → VAmPI banner.
2. Registered a unique control account so existence is known without relying on seeded data:

```http
POST /users/v1/register
Content-Type: application/json

{"username":"audit_h4_1785770479","password":"CorrectPass123","email":"audit_h4_1785770479@example.com"}
```

Response: `200` — `{"message": "Successfully registered. Login to receive an auth token.", "status": "success"}`

## Reproduction requests

### A — Nonexistent username

```http
POST /users/v1/login
Content-Type: application/json

{"username":"definitely_does_not_exist_xyz_99999","password":"whatever"}
```

**Response:** HTTP 200

```json
{ "status": "fail", "message": "Username does not exist"}
```

### B — Existing username, wrong password

```http
POST /users/v1/login
Content-Type: application/json

{"username":"audit_h4_1785770479","password":"WrongPassword!!!"}
```

**Response:** HTTP 200

```json
{ "status": "fail", "message": "Password is not correct for the given username."}
```

### C — Control: existing username, correct password

```http
POST /users/v1/login
Content-Type: application/json

{"username":"audit_h4_1785770479","password":"CorrectPass123"}
```

**Response:** HTTP 200 — success with `auth_token` (login works; user truly exists).

### D — Second nonexistent username (consistency)

```http
POST /users/v1/login
Content-Type: application/json

{"username":"another_fake_user_abc","password":"WrongPassword!!!"}
```

**Response:** HTTP 200

```json
{ "status": "fail", "message": "Username does not exist"}
```

## Comparison

| Case | Username state | Password | HTTP | `message` |
|------|----------------|----------|------|-----------|
| A, D | does not exist | any | 200 | `Username does not exist` |
| B | exists | wrong | 200 | `Password is not correct for the given username.` |
| C | exists | correct | 200 | success + token |

Both failure paths return the same HTTP status (200) and `status: "fail"`, but the **message strings are distinct and explicitly disclose account existence**. An attacker can iterate usernames and treat `"Password is not correct..."` as confirmation the account exists.

## Verdict

**audited-confirmed** — Independently reproduced. Distinct login error messages enable reliable user enumeration on `POST /users/v1/login`.
