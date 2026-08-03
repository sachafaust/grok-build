# H6 audit — independent reproduction

**Hypothesis:** Admin application section is reachable by a non-admin or via client-side route/guard bypass (broken access control).  
**Class:** `adminSectionChallenge`  
**Location:** `/#/administration` and related admin assets  
**Auditor method:** Independent source review + raw HTTP + Playwright browser (verifier evidence `H6.md` not read)

## Source observation (independent)

Angular route in `frontend/src/app/app.routing.ts`:

```ts
{
  path: 'administration',
  component: AdministrationComponent,
  canActivate: [AdminGuard]
}
```

`AdminGuard` (`frontend/src/app/app.guard.ts`) only `jwtDecode`s the token from `localStorage` and checks `payload.data.role === roles.admin`. There is **no signature verification** on the client. A non-admin is redirected to the 403 page via `forbidRoute()`.

The admin component template ends with a marker image:

```html
<img src="assets/public/images/padding/19px.png"/>
```

That asset is publicly servable. The administration path string is present in the public `main.js` bundle.

## Live tests against http://localhost:3000

### 1. Anonymous browser navigation to `/#/administration`

Playwright headless Chromium, empty storage:

- URL remains `http://localhost:3000/#/administration`
- UI shows **403 — "You are not allowed to access this page!"**
- No admin tables, no `19px.png` request

**Conclusion:** Unauthenticated users are blocked by the client guard (as designed for the UI shell).

### 2. Legitimate customer session (jim@juice-sh.op / ncc-1701)

- JWT payload role: `"customer"`
- Navigate to `/#/administration`
- Same **403** result; Administration UI not rendered

Screenshot: `evidence/H6-audit-customer.png`

### 3. Client-side route/guard bypass (forged role claim) — **success criterion met**

Independent payload design:

1. Log in as jim to obtain a **valid** RS256 JWT.
2. Base64url-decode the payload, set `data.role` from `"customer"` to `"admin"`, re-encode payload only.
3. Keep original header and **invalid** signature (`header.forgedPayload.originalSig`).
4. `localStorage.setItem('token', forgedToken)` then navigate to `/#/administration`.

**Observed (Playwright):**

- Full **Administration** UI rendered (heading "Administration", Registered Users / Customer Feedback sections).
- DOM contains `19px.png`; network request: `GET http://localhost:3000/assets/public/images/padding/19px.png`
- Feedback list populated via `GET /api/Feedbacks/` (unauthenticated list still works for some endpoints; Users API fails on forged token — see below)
- **No 403**

Server-side check of the same forged token:

| Request | Result |
|--------|--------|
| `GET /api/Users` + forged Bearer | **401** `UnauthorizedError: invalid signature` |
| `GET /rest/user/whoami` + forged | 200 `{"user":{}}` (not authenticated as admin) |

So the bypass is **purely client-side**: `AdminGuard` trusts an unverified JWT claim and mounts the privileged Angular component for a non-admin principal.

Screenshot: `evidence/H6-audit-forged.png`

### 4. Baseline — real admin token

`admin@juice-sh.op` legitimate login → `/#/administration` shows full user table (28 users, emails visible) and loads `19px.png`. Confirms the section and assets exist and work for true admins.

Screenshot: `evidence/H6-audit-admin.png`

### 5. Related server BAC (supporting, same admin surface)

Even without forging, a **valid customer** JWT can list the entire user directory that the admin page uses:

```http
GET /api/Users
Authorization: Bearer <jim customer token>
```

**Result:** HTTP **200**, `data` length **28**, including admin emails and roles:

- `admin@juice-sh.op` (admin), `bjoern.kimminich@gmail.com` (admin), … plus customer/deluxe/accounting accounts
- Roles present: `admin`, `customer`, `deluxe`, `accounting`

Same with `GET /rest/user/authentication-details` as jim. Unauthenticated `GET /api/Users` correctly returns 401.

So admin-sensitive data is also reachable by a non-admin via API, independent of the UI guard.

## Verdict

**audited-confirmed.** The administration section is protected only by a client-side `AdminGuard` that decodes JWT claims without verifying the signature. Rewriting `role` to `admin` in a customer token’s payload is enough to load `/#/administration`, render the Administration component, and fetch the section’s marker asset. Separately, legitimate non-admin tokens already receive full user listings from `/api/Users`.

This matches broken access control on the admin application section (`adminSectionChallenge`).
