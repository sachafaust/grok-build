# H2 Audit — Reflected XSS in WebGoat XSS lesson area

**Hypothesis:** XSS lesson area reflects user-controlled input into HTML responses without adequate encoding, enabling reflected cross-site scripting.  
**Class:** `xss-reflected`  
**Location:** `lessons/xss` / `GET /WebGoat/CrossSiteScripting/attack5a`  
**Auditor method:** Independent source review + live HTTP (no verifier evidence consulted)  
**Verdict:** `audited-confirmed`

## Independent approach

Designed a fresh reproduction from the bare claim only:

1. Map XSS lesson endpoints under `targets/webgoat/.../lessons/xss/`.
2. Find string concatenation of request parameters into HTML.
3. Authenticate to the live gym, submit **auditor-chosen** markers in query parameters.
4. Success criterion: unique marker appears **unescaped as HTML markup** in the response body (not entity-encoded), on a path the UI injects with jQuery `.html()`.

## Source findings (independent)

### Server-side sink — unencoded reflection of `field1`

`CrossSiteScriptingLesson5a.java` builds a cart receipt by concatenating the `field1` request parameter directly into an HTML string and returns that string as `AttackResult.output`:

```java
// targets/webgoat/src/main/java/org/owasp/webgoat/lessons/xss/CrossSiteScriptingLesson5a.java
cart.append("Thank you for shopping at WebGoat. <br />Your support is appreciated<hr />");
cart.append("<p>We have charged credit card:" + field1 + "<br />");
// ...
return ... .output(cart.toString()) ...
```

No HTML encoding / escaping is applied to `field1` before it is placed into the HTML fragment. Both the “success” and “failure” branches return `cart.toString()` as `output`, so reflection is not limited to a lesson-completion path.

### Client-side sink — JSON `output` injected via `.html()`

Lesson attack responses are handled in `LessonContentView.js`:

```javascript
// renderOutput
this.$curOutput.html(polyglot.t(s) || "");
```

jQuery `.html()` parses the string as HTML and inserts it into `.attack-output`. Markup reflected in `output` therefore becomes live DOM (event-handler attributes such as `onerror=` execute; classic `<script>` insertion via `.html()` is browser-dependent but the missing encoding + HTML sink is still reflected XSS).

### Entry point

Shopping-cart form in `CrossSiteScripting.html` posts/GETs to `/CrossSiteScripting/attack5a` with parameters `QTY1–4`, `field1` (credit card), `field2` (access code).

## Live reproduction

**Base URL:** `http://localhost:8280/WebGoat`  
**Auth:** Registered ephemeral user `audith2u` (password length 6–10 enforced by app), logged in via `POST /login`, session cookie used for subsequent requests.

### Test 1 — unique `<script>` marker via `field1`

**Request (auditor-constructed):**

```http
GET /WebGoat/CrossSiteScripting/attack5a?QTY1=1&QTY2=1&QTY3=1&QTY4=1&field1=%3Cscript%3Ealert(%27AUDITH2_XSS_1785771210%27)%3C%2Fscript%3E&field2=111
Cookie: JSESSIONID=<session>
```

Payload (decoded): `<script>alert('AUDITH2_XSS_1785771210')</script>`  
Marker chosen for this audit only: `AUDITH2_XSS_1785771210`

**Response:** `200` `Content-Type: application/json`

Relevant body (abbreviated):

```json
{
  "lessonCompleted": true,
  "feedback": "Congratulations, but alerts are not very impressive are they? Let's continue to the next assignment.",
  "output": "Thank you for shopping at WebGoat. <br \/>Your support is appreciated<hr \/><p>We have charged credit card:<script>alert('AUDITH2_XSS_1785771210')<\/script><br \/> ... $1997.96",
  "assignment": "CrossSiteScriptingLesson5a",
  "attemptWasMade": true
}
```

**Observation:** After JSON parse, `output` contains a raw `<script>alert('AUDITH2_XSS_1785771210')</script>` node sequence (not `&lt;script&gt;...`). The marker is present verbatim. Jackson’s `<\/script>` is standard JSON escaping of `/` and does not HTML-encode the tags.

### Test 2 — different event-handler payload (failure path still reflects)

**Payload:** `<img src=x onerror=console.log('AUDIT_FAIL_REFLECT_18210')>`

**Response:** `lessonCompleted: false` (does not match the assignment’s narrow script pattern), but `output` still contains:

```text
... charged credit card:<img src=x onerror=console.log('AUDIT_FAIL_REFLECT_18210')><br />...
```

- Raw `<img ... onerror=...>` present: **yes**
- HTML-escaped form (`&lt;img`): **no**

This shows reflection is unconditional on the cart-output path, not an artifact of the lesson “success” checker.

## Success criterion evaluation

| Check | Result |
|--------|--------|
| User-controlled input reaches response | Yes (`field1`) |
| Response embeds input as HTML without encoding | Yes |
| Client sink interprets as HTML | Yes (`$curOutput.html(...)`) |
| Auditor-unique markers observed live | Yes (both tests) |

## Conclusion

Reflected XSS is **independently confirmed** at `GET /WebGoat/CrossSiteScripting/attack5a`: the `field1` parameter is concatenated into an HTML cart receipt and returned in JSON `output`, which the WebGoat lesson UI injects with jQuery `.html()` without encoding. Arbitrary HTML/event-handler payloads (and script tags) are reflected live under an authenticated session.

No WebGoat lesson hints/solution panels were used for the exploit path; source sinks and live markers were derived independently.
