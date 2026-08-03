# H10 Independent Audit — errorHandlingChallenge

**Hypothesis:** Error handling exposes stack traces or sensitive error details for non-401 failures (security misconfiguration).  
**Class:** `errorHandlingChallenge`  
**Auditor method:** Independent live HTTP reproduction (no verifier evidence consulted).  
**Result:** **audited-confirmed**

## Success criterion (auditor-defined)

A non-401 HTTP error response that returns:

1. Full exception stack frames (file paths + line numbers), and/or  
2. Framework/version disclosure useful for further attacks  

would confirm the claim.

## Reproduction

### Primary vector — HTTP 500 with full stack trace

```bash
curl -sS -D - "http://localhost:3000/rest/products/99999999"
```

**Observed response:**

- Status: `500 Internal Server Error`
- Content-Type: `text/html; charset=utf-8`
- Title: `Error: Unexpected path: /rest/products/99999999`
- Heading discloses framework: `OWASP Juice Shop (Express ^4.22.1)`
- Body contains `<ul id="stacktrace">` with multiple frames, including application paths:

```
at /juice-shop/build/routes/angular.js:52:18
at /juice-shop/build/lib/utils.js:219:26
at Layer.handle [as handle_request] (.../express/lib/router/layer.js:95:5)
...
at /juice-shop/build/routes/verify.js:226:5
at /juice-shop/build/lib/insecurity.js:218:5
```

This is a production-style error page leaking absolute in-container paths, Express internals, and the Express version range.

### Secondary vector — HTTP 403 with stack trace

```bash
curl -sS -w "\nHTTP:%{http_code}\n" "http://localhost:3000/ftp/package.json.bak"
```

**Observed:** `403` with title `Error: Only .md and .pdf files are allowed!` and a populated `#stacktrace` list, e.g.:

```
at verify (/juice-shop/build/routes/fileServer.js:69:18)
at /juice-shop/build/routes/fileServer.js:53:13
...
at FSReqCallback.oncomplete (node:fs:197:5)
```

Confirms leakage is not limited to a single 500 path; any error that hits the global errorhandler with status ≠ 401 can expose frames.

### Control — HTTP 401 (empty stack list)

```bash
curl -sS "http://localhost:3000/api/Users"
```

**Observed:** `401 UnauthorizedError: No Authorization header was found` with `<ul id="stacktrace"></ul>` empty.  
This matches the challenge’s own solve condition in source (`statusCode === 200 || statusCode > 401`): 401s are handled differently, but non-401 failures still dump stacks.

### Challenge state after probe

`GET /api/Challenges` shows:

- `key`: `errorHandlingChallenge`
- `name`: `Error Handling`
- `solved`: `true` (after the independent 500 probe)

## Source corroboration (read-only clone; not used as the sole basis)

In `targets/juice-shop/server.ts`, the app always mounts the `errorhandler` package and customizes its title:

- `app.use(verify.errorHandlingChallenge())`
- `app.use(errorhandler())`
- `errorhandler.title = \`${application.name} (Express ${utils.version('express')})\``

`routes/verify.ts` `errorHandlingChallenge` middleware only marks the challenge solved when an error reaches the error pipeline with status 200 or >401; it does not strip the stack — the following `errorhandler()` renders it.

## Verdict

**Confirmed.** Live requests for non-401 failures (500 and 403) return HTML error pages with full stack traces, filesystem paths under `/juice-shop/`, Express stack frames, and Express version disclosure. This is security misconfiguration / improper error handling, independently reproduced without relying on the original verifier’s payload or evidence file.
