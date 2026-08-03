# H3 Independent Audit — Stored XSS (CrossSiteScriptingStored)

**Hypothesis:** XSS stored lesson path accepts and persists user comments/input later rendered without adequate encoding.  
**Class:** xss-stored  
**Location:** lessons/xss (`/CrossSiteScriptingStored/stored-xss`)  
**Auditor:** independent-subagent (no verifier evidence consulted)  
**Target:** `http://localhost:8280/WebGoat`

## Method

1. Located endpoints in `targets/webgoat/.../xss/stored/StoredXssComments.java`:
   - `POST /CrossSiteScriptingStored/stored-xss` stores `@RequestBody` JSON as a comment with no sanitization.
   - `GET` same path returns the list as JSON (`Comment.text` as-is).
2. Registered a fresh user (password length 6–10, lowercase username): `audith3374bbb`.
3. Posted an independent marker payload (not a copy of any prior test string):
   ```
   {"text":"<img src=x onerror=console.log('AUDITH3_aec2bb8a_XSS')>"}
   ```
4. Retrieved comments twice; checked that the marker returned raw (not HTML-encoded).

## Observed results

**POST** ` /WebGoat/CrossSiteScriptingStored/stored-xss` → HTTP 200 (assignment feedback failed only because payload was not the lesson’s specific `phoneHome` string — storage still succeeded).

**GET** `#1` and `#2` returned JSON including:

```json
{
  "user": "audith3374bbb",
  "dateTime": "2026-08-03, 17:43:25",
  "text": "<img src=x onerror=console.log('AUDITH3_aec2bb8a_XSS')>"
}
```

- Marker `AUDITH3_aec2bb8a_XSS` present on both reads → **stored**.
- Angle brackets and `onerror=` present literally; no `&lt;` / entity encoding → **unencoded sink material**.
- Seed data also returns raw script: `"<script>console.warn('unit test me')</script>..."` confirming the API never encodes comment text.

## Verdict

**audited-confirmed.** Independent reproduction shows user-controlled comment HTML is accepted, persisted per-user, and returned without encoding — classic stored XSS at the lesson’s comment API.
