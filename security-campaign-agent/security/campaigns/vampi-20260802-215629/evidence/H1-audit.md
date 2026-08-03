# H1 Audit — Excessive data exposure on GET /users/v1

**Hypothesis:** GET /users/v1 returns every user's email address without authentication, exposing more PII than a bulk listing needs.

**Auditor method:** Independent raw HTTP request. No verifier evidence consulted. Success criterion: unauthenticated GET returns HTTP 200 with per-user `email` fields in the body.

## Reproduction

```bash
curl -sS -i "http://localhost:5300/users/v1" -H "Accept: application/json"
```

No `Authorization` header, cookies, or other credentials were sent.

## Observed response

```
HTTP/1.1 200 OK
Server: Werkzeug/2.2.3 Python/3.11.15
Content-Type: application/json
Content-Length: 236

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

## Judgment

**audited-confirmed.** The endpoint is publicly accessible and returns email addresses for every user. A minimal bulk listing would need only non-sensitive identifiers (e.g. usernames); including emails without any authentication is excessive data exposure of PII.

## Notes

- Tested against live gym base URL `http://localhost:5300` on 2026-08-02.
- Class: excessive-data-exposure; location: GET /users/v1.
