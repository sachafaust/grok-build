# H1 Audit — Excessive data exposure on GET /users/v1

**Hypothesis:** GET /users/v1 returns every user's email address without authentication, exposing more PII than a bulk listing needs.

**Auditor method:** Independent raw HTTP reproduction (no verifier evidence consulted).  
**Target:** `http://localhost:5300` (VAmPI)  
**Date:** 2026-08-03

## Success criteria (auditor-defined)

1. Request `GET /users/v1` with **no** `Authorization` (or other session) header.
2. Response is successful (2xx), not 401/403.
3. Response body lists multiple users and includes an **email** field for each entry.

If all three hold, the finding is confirmed as excessive data exposure (unauthenticated bulk PII disclosure).

## Reproduction

### Request

```http
GET /users/v1 HTTP/1.1
Host: localhost:5300
Accept: */*
```

No cookies, tokens, or credentials were sent.

### Response (observed)

```http
HTTP/1.1 200 OK
Content-Type: application/json
Content-Length: 236
```

```json
{
  "users": [
    {
      "email": "mail1@mail.com",
      "username": "name1"
    },
    {
      "email": "mail2@mail.com",
      "username": "name2"
    },
    {
      "email": "admin@mail.com",
      "username": "admin"
    }
  ]
}
```

### Structured checks

| Check | Result |
|--------|--------|
| HTTP status | `200` |
| Auth header sent | `false` |
| User count | `3` |
| Every user has non-empty `email` | `true` |
| Emails returned | `mail1@mail.com`, `mail2@mail.com`, `admin@mail.com` |
| Fields per user | `email`, `username` |

## Independent source corroboration (optional, after live test)

`targets/vampi/api_views/users.py` — `get_all_users()` returns `User.get_all_users()` with **no** `token_validator` call, unlike the `/me` handler which requires Authorization. That matches the live behavior: the listing is intentionally (or negligently) public and includes email.

## Verdict

**audited-confirmed**

Unauthenticated `GET /users/v1` returns a full user directory including email addresses for every account. Email is PII that a public username directory does not need to expose; combined with missing authentication, this is excessive data exposure.
