# H4 Independent Audit — User enumeration via login error messages

**Hypothesis:** POST /users/v1/login returns distinct error messages for nonexistent usernames vs wrong passwords, enabling user enumeration.  
**Class:** broken-auth  
**Endpoint:** `POST http://localhost:5300/users/v1/login`  
**Auditor method:** independent raw HTTP (no verifier evidence consulted)  
**Date:** 2026-08-02

## Independent test design

Success criterion: for the same password field value shape, the API returns **different, identity-revealing** `message` strings when the username is known to exist vs when it does not.

1. Discover at least one real username without using login (public user list if available).
2. Login with a synthetic nonexistent username + arbitrary password → record body.
3. Login with a known username + wrong password → record body.
4. Repeat across multiple usernames to rule out one-off behavior.

## Observations

### A. Public users (used only to pick real usernames for the wrong-password arm)

```http
GET /users/v1
```

Response (excerpt): usernames `name1`, `name2`, `admin` are listed.

### B. Nonexistent username

```bash
curl -sS -i -X POST http://localhost:5300/users/v1/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"__audit_nonexistent_user_xyz_999__","password":"wrongpass"}'
```

```
HTTP/1.1 200 OK
Content-Type: application/json

{ "status": "fail", "message": "Username does not exist"}
```

Second nonexistent probe (`doesnotexist_audit_42`) produced the same message.

### C. Existing username, wrong password

```bash
curl -sS -i -X POST http://localhost:5300/users/v1/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"name1","password":"__audit_wrong_password_abc123__"}'
```

```
HTTP/1.1 200 OK
Content-Type: application/json

{ "status": "fail", "message": "Password is not correct for the given username."}
```

Same distinct message for `admin` and `name2` with wrong passwords.

## Comparison

| Case | HTTP | `message` |
|------|------|-----------|
| Username not registered | 200 | `Username does not exist` |
| Username registered, password wrong | 200 | `Password is not correct for the given username.` |

Both arms return `status: fail` and HTTP 200; **only the message text differs**. An attacker can therefore probe candidate usernames and learn which accounts exist without ever authenticating.

## Verdict

**audited-confirmed.** Independently reproduced: login error responses enumerate valid usernames via distinct failure messages.
