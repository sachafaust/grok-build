# H4 Audit — Independent Reproduction

**Hypothesis**: Provoking an unhandled/inconsistently handled error (e.g. malformed request) reveals stack traces or non-graceful error pages.  
**Class**: `errorHandlingChallenge`  
**Auditor**: independent subagent (did not read verifier evidence `H4.md`)  
**Target**: `http://localhost:3000`  
**Date**: 2026-08-02

## Method

Designed a simple malformed-JSON POST against a documented API endpoint. Success criterion: HTTP 5xx **and** response body contains an HTML error page with a `#stacktrace` / stack frames exposing application paths (not a generic client-safe JSON error).

No verifier payloads or evidence were consulted. Secondary probes used alternate endpoints and body shapes for corroboration only.

## Primary request

```http
POST /rest/user/login HTTP/1.1
Host: localhost:3000
Content-Type: application/json

{"email":
```

(Body is deliberately truncated JSON — incomplete object after `"email":`.)

## Primary response (observed)

**Status**: `500 Internal Server Error`  
**Content-Type**: `text/html; charset=utf-8`

Key body markers (all present):

| Marker | Observed |
|--------|----------|
| Error page title | `SyntaxError: Unexpected end of JSON input` |
| App/framework banner | `OWASP Juice Shop (Express ^4.22.1)` |
| Status in page | `<em>500</em>` + SyntaxError message |
| Stack container | `<ul id="stacktrace">` with **15** `<li>` frames |

Sample stack frames returned to the client:

```
at JSON.parse (<anonymous>)
at jsonParser (/juice-shop/build/server.js:329:33)
at Layer.handle [as handle_request] (/juice-shop/node_modules/express/lib/router/layer.js:95:5)
at trim_prefix (/juice-shop/node_modules/express/lib/router/index.js:328:13)
...
at /juice-shop/node_modules/body-parser/lib/read.js:137:5
at invokeCallback (/juice-shop/node_modules/raw-body/index.js:238:16)
```

This exposes internal filesystem layout (`/juice-shop/build/...`, `node_modules` paths), Express/errorhandler behavior in production-like mode, and the exact exception class/message.

## Corroborating probes (same class of leak)

1. **Invalid JSON body** `not-json-at-all` → same style HTML 500 with `SyntaxError: Unexpected token 'o'...` and full `#stacktrace`.
2. **Unrecognized REST path** `GET /rest/products/undefined` → HTML 500 `Error: Unexpected path: /rest/products/undefined` with stack frames under `/juice-shop/build/routes/angular.js`.
3. **Contrast (graceful)**: POST valid JSON number body `42` → `401` plain text `Invalid email or password.` (no stack page). Empty `{}` to `/api/Users` → normal `201` JSON.

So the application is inconsistent: some errors are handled as clean API responses; parse/unhandled path errors fall through to the Express `errorhandler` HTML page with stack dumps.

## Verdict

**audited-confirmed**

Independently reproduced: a single malformed JSON POST to `/rest/user/login` yields a non-graceful HTML 500 error page that dumps a full Node/Express stack trace and internal paths. That matches `errorHandlingChallenge` / security misconfiguration (verbose errors in production).

## Independence note

Reproduction used auditor-chosen payload `{"email":` and success criteria defined before any verifier artifact was opened. Verifier evidence file was not read.
