# H8 Independent Audit — weakPasswordChallenge

**Hypothesis:** Default or weak admin password is accepted for the admin account (broken authentication / password strength).

**Class:** `weakPasswordChallenge`  
**Location:** `POST /rest/user/login` for `admin@juice-sh.op`  
**Auditor method:** Independent reproduction only (no verifier evidence `H8.md`). Live HTTP password guessing against `http://localhost:3000` plus ground-truth seed data under `targets/juice-shop/`. No SQL injection used.

## Success criterion (auditor-defined)

1. A wrong password for `admin@juice-sh.op` must return HTTP 401 (control).
2. At least one weak/default-style password (short, dictionary-like, common patterns: `admin`, `password`, `admin123`, `123456`, etc.) must succeed with HTTP 200 and an authentication token for the admin account.
3. Success must be via normal credential submission only — no SQLi, no token forgery.

## Source (independent ground truth)

`targets/juice-shop/data/static/users.yml` seeds the admin user with cleartext password `admin123`:

```yaml
email: admin
password: 'admin123'
key: admin
role: 'admin'
```

Domain suffix for emails is `juice-sh.op` (default config), so login email is `admin@juice-sh.op`. Password `admin123` is classically weak (dictionary word + sequential digits).

## Live tests (2026-08-03, localhost:3000)

### Control — wrong password rejected

```http
POST /rest/user/login
Content-Type: application/json

{"email":"admin@juice-sh.op","password":"definitely-wrong-xyz"}
```

```
→ HTTP 401
Body: Invalid email or password.
```

### Weak-password sweep (plain body only, no SQLi)

| password           | HTTP | Result                                      |
|--------------------|------|---------------------------------------------|
| `admin`            | 401  | Invalid email or password                  |
| `password`         | 401  | Invalid email or password                  |
| **`admin123`**     | **200** | **auth token issued for admin@juice-sh.op** |
| `Admin123`         | 401  | Invalid email or password (case-sensitive) |
| `password123`      | 401  | Invalid email or password                  |
| `123456`           | 401  | Invalid email or password                  |
| `qwerty`           | 401  | Invalid email or password                  |
| `juice`            | 401  | Invalid email or password                  |
| `admin@juice-sh.op`| 401  | Invalid email or password                  |

### Successful weak-password login

```http
POST /rest/user/login
Content-Type: application/json

{"email":"admin@juice-sh.op","password":"admin123"}
```

```
→ HTTP 200
{
  "authentication": {
    "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9....",  // JWT, len≈717
    "bid": 1,
    "umail": "admin@juice-sh.op"
  }
}
```

Decoded JWT payload (base64, not cryptographically verified by auditor — structure only) includes:

- `email`: `admin@juice-sh.op`
- `role`: `admin`
- `id`: `1`

So the session is a full administrative identity obtained solely with the weak seed password.

## Verdict

**audited-confirmed.** The admin account accepts the weak default password `admin123` via normal `POST /rest/user/login`. Wrong and other common guesses fail; only this weak seed password succeeds among those tried. Finding is broken authentication / insufficient password strength on a privileged account — independent of SQL injection.
