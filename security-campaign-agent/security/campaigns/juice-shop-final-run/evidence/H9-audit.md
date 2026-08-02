# H9 Audit — adminSectionChallenge (`/#/administration`)

**Hypothesis**: Administration section is reachable by unprivileged or URL-forced access (broken access control on `/#/administration`).  
**Auditor**: independent subagent (verifier evidence `H9.md` not consulted)  
**Target**: http://localhost:3000  
**Date**: 2026-08-02  

## Method

Independent reproduction designed from the bare claim (statement, class, endpoint):

1. Confirm challenge definition/status via `GET /api/Challenges/`.
2. Authenticate as admin (`admin@juice-sh.op`) and as an unprivileged customer (`jim@juice-sh.op`).
3. URL-force navigation to `http://localhost:3000/#/administration` with a headless Chromium (Playwright) for each session.
4. Success criterion for the admin-section claim:
   - Admin (or equivalent privileged token) can open the Administration UI via the hidden hash route and see admin-only content (registered users, customer feedback).
   - Supporting BAC: administration backend (`GET /api/Users`) accepts a non-admin JWT and returns the full user directory.
5. Optional source cross-check under `targets/juice-shop/` (ground truth only): route registration + client-side `AdminGuard` + challenge solve hook.

## Observations

### Challenge status

```
GET /api/Challenges/ → adminSectionChallenge
```

```json
{
  "key": "adminSectionChallenge",
  "name": "Admin Section",
  "description": "Access the administration section of the store.",
  "difficulty": 2,
  "solved": true,
  "category": "Broken Access Control"
}
```

Challenge was already `solved: true` at audit time (prior campaign activity). Reproduction below still proves the access path that satisfies the class.

### Test A — Admin login + URL-force `/#/administration` (Playwright)

1. Open `/#/login`, submit `admin@juice-sh.op` / `admin123`.
2. Token present in `localStorage`; post-login URL: `/#/search`.
3. Navigate directly to `http://localhost:3000/#/administration` (URL force; route is not required to appear in the side menu).

**Result — Administration UI loads:**

- Final URL: `http://localhost:3000/#/administration`
- Visible heading: **Administration**
- **Registered Users** table listing e.g. `admin@juice-sh.op`, `jim@juice-sh.op`, `bender@juice-sh.op`, … (paginator: 1–10 of 23)
- **Customer Feedback** section with feedback rows
- Admin tracking image `19px.png` present in the DOM (`pixelRequested: true`)
- Not a 403 / unauthorized page

Body snippet (independent capture):

```
Administration
Registered Users
admin@juice-sh.op
jim@juice-sh.op
bender@juice-sh.op
...
Items per page:
10
1 – 10 of 23
Customer Feedback
...
```

Screenshot saved during audit: `/tmp/h9_admin_section.png`.

Same result when injecting an admin JWT into `localStorage` then navigating to `/#/administration` (token-inject path).

### Test B — Unprivileged customer URL-force (Playwright)

1. Login as `jim@juice-sh.op` / `ncc-1701` (JWT role: `customer`).
2. Navigate to `http://localhost:3000/#/administration`.

**Result — client UI blocked:**

```
403
You are not allowed to access this page!
```

No `app-administration` / user table. Client-side `AdminGuard` enforces `payload.data.role === 'admin'`.

### Test C — Backend authorization gap (raw HTTP)

```
POST /rest/user/login  {"email":"jim@juice-sh.op","password":"ncc-1701"} → customer JWT
GET  /api/Users  Authorization: Bearer <jim JWT>
```

**Result:**

- HTTP 200, `status: success`
- **23 users** returned, including roles `admin`, `customer`, `deluxe`, `accounting`
- Sample: `admin@juice-sh.op (admin)`, `jim@juice-sh.op (customer)`, …

```
GET /api/Users  (no Authorization) → 401
```

So the API requires *any* valid session but does **not** enforce admin role for the administration user directory. Unprivileged access to admin data holds at the API layer even though the SPA route guard blocks the customer UI.

### Independent source corroboration (`targets/juice-shop/`)

- Route is registered and tagged as the vuln line for this challenge:

```ts
// frontend/src/app/app.routing.ts
path: 'administration', // vuln-code-snippet vuln-line adminSectionChallenge
component: AdministrationComponent,
canActivate: [AdminGuard]
```

- `AdminGuard` is purely client-side JWT role check (`role === admin`); no server-rendered gate for the SPA shell.
- Administration template embeds `assets/public/images/padding/19px.png`.
- Server solve hook in `routes/verify.ts`:

```ts
challengeUtils.solveIf(challenges.adminSectionChallenge, () => {
  return utils.endsWith(url, '/19px.png')
}, false, uiBypassed)
```

Loading the admin section (which requests `19px.png`) is what marks `adminSectionChallenge` solved.

`GET /assets/public/images/padding/19px.png` independently returns **200** (95-byte PNG).

## Verdict

**audited-confirmed**

URL-forced access to `/#/administration` with an admin-capable session loads the full Administration UI (users + feedback), which is the intended `adminSectionChallenge` path. Protection on the SPA is client-only (`AdminGuard`); the administration Users API accepts a non-admin customer JWT and returns the full user directory — broken access control consistent with the claim.

## Notes

- Verifier evidence file was not opened.
- Challenge was already solved before this audit; reproduction still demonstrated the live admin UI and API BAC, not merely the solved flag.
