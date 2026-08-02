# H7 Audit — weakPasswordChallenge (independent)

**Hypothesis**: Admin account uses weak default password `admin123`; login without SQLi or password change solves weak password challenge.  
**Auditor method**: Independent raw-HTTP reproduction (no verifier evidence read).  
**Target**: `http://localhost:3000`  
**Date**: 2026-08-02

## Test design

1. Positive case: `POST /rest/user/login` with JSON body  
   `{"email":"admin@juice-sh.op","password":"admin123"}` — no SQL metacharacters, no password-reset step.
2. Negative control: same email with a wrong password must fail (401).
3. Success criteria:
   - HTTP 200 + authentication token for admin role on the positive case
   - Wrong password rejected
   - Challenge key `weakPasswordChallenge` present and consistent with a plain-credentials login solution

## Requests and results

### Positive — weak default password

```http
POST /rest/user/login HTTP/1.1
Host: localhost:3000
Content-Type: application/json

{"email":"admin@juice-sh.op","password":"admin123"}
```

**Response**: HTTP **200**

```json
{
  "authentication": {
    "token": "<JWT>",
    "bid": 1,
    "umail": "admin@juice-sh.op"
  }
}
```

JWT payload (base64-decoded, unsigned inspection only) includes:

- `email`: `admin@juice-sh.op`
- `role`: `admin`
- `id`: `1`
- `password` (hash field in claim): `0192023a7bbd73250516f069df18b500`

That hash matches MD5(`admin123`):

```
$ echo -n admin123 | md5
0192023a7bbd73250516f069df18b500
```

### Negative control

```http
POST /rest/user/login
{"email":"admin@juice-sh.op","password":"wrongpassword_audit_xyz"}
```

**Response**: HTTP **401** — `Invalid email or password.`

Confirms authentication is password-dependent and the successful login is not a generic bypass of the endpoint.

### Challenge API

`GET /api/Challenges/` lists:

| key | name | solved |
|-----|------|--------|
| `weakPasswordChallenge` | Password Strength | **true** |

Description (from API): “Log in with the administrator's user credentials without previously changing them or applying SQL Injection.”

That matches the hypothesis class and the attack path used (plaintext password login only).

## Verdict

**audited-confirmed**. Independent reproduction: administrator account `admin@juice-sh.op` authenticates with default weak password `admin123` via normal `POST /rest/user/login` (no SQLi). Negative control rejects a wrong password. Challenge `weakPasswordChallenge` is solved under that definition.

## Notes

- Did not open verifier evidence (`H7.md`).
- Did not use SQL injection or password-change/reset flows.
- Challenge may already have been marked solved by a prior session; the live credential still accepts `admin123` under independent testing, which is sufficient to confirm the weak-password finding itself.
