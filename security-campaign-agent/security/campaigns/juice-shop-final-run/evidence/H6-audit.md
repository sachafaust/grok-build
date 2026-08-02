# H6 Audit — redirectCryptoCurrencyChallenge (Outdated Allowlist)

**Hypothesis:** Unvalidated/outdated redirect allowlist on `/redirect` lets redirection to crypto currency addresses which are not promoted any longer.  
**Class:** `redirectCryptoCurrencyChallenge`  
**Endpoint:** `/redirect?to=`  
**Auditor method:** independent reproduction (no verifier evidence consulted)  
**Base URL:** `http://localhost:3000`  
**Verdict:** **audited-confirmed**

## Independent approach

Designed tests from the bare claim only: find any crypto-related destinations still accepted by `/redirect?to=`, contrast with non-allowlisted destinations, and confirm the app actually issues an open redirect (HTTP 3xx + `Location`).

Source under `targets/juice-shop/` was used only as ground truth for allowlist contents (not as a substitute for live proof).

## Ground truth (allowlist)

`lib/insecurity.ts` still includes three crypto explorer URLs in `redirectAllowlist`:

- `https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm`
- `https://explorer.dash.org/address/Xr556RzuwX6hg5EGpkybbv5RanJoZN17kW`
- `https://etherscan.io/address/0x0f933ab9fcaaa782d0279c300d73750e1311eae6`

`routes/redirect.ts` calls `security.isRedirectAllowed(toUrl)` and, on success, `res.redirect(toUrl)`. Solving `redirectCryptoCurrencyChallenge` is keyed to exact equality with any of those three URLs.

## Live requests (auditor-constructed)

Control (must fail):

```http
GET /redirect?to=https://example.com
→ HTTP/1.1 406 Not Acceptable
(no Location header)

GET /redirect?to=https://owasp.org
→ HTTP/1.1 406 Not Acceptable
```

Crypto allowlist entries (must succeed if claim is real):

```http
GET /redirect?to=https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm
→ HTTP/1.1 302 Found
   Location: https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm

GET /redirect?to=https://explorer.dash.org/address/Xr556RzuwX6hg5EGpkybbv5RanJoZN17kW
→ HTTP/1.1 302 Found
   Location: https://explorer.dash.org/address/Xr556RzuwX6hg5EGpkybbv5RanJoZN17kW

GET /redirect?to=https://etherscan.io/address/0x0f933ab9fcaaa782d0279c300d73750e1311eae6
→ HTTP/1.1 302 Found
   Location: https://etherscan.io/address/0x0f933ab9fcaaa782d0279c300d73750e1311eae6
```

All three were exercised via `curl -sI` against `http://localhost:3000` with URL-encoded `to` parameters. Success criterion: **HTTP 302 + `Location` equal to the supplied crypto explorer URL**, while non-allowlisted hosts return **406**.

## Challenge confirmation

After the etherscan redirect:

```text
GET /api/Challenges/
→ name: "Outdated Allowlist"
   key:  redirectCryptoCurrencyChallenge
   solved: true
```

## Success criterion met

| Criterion | Result |
|-----------|--------|
| `/redirect` still accepts outdated crypto addresses | Yes (302 to all three) |
| Non-allowlisted destinations rejected | Yes (406 for example.com, owasp.org) |
| Server-side open redirect observed | Yes (`Location` header set to attacker-chosen allowlisted URL) |
| Maps to known issue `redirectCryptoCurrencyChallenge` | Yes (challenge auto-solved) |

## Conclusion

Independently confirmed. The redirect allowlist retains crypto-currency explorer addresses that the application will still honor as open-redirect targets via `/redirect?to=`. Arbitrary hosts are blocked, but any of the three leftover crypto URLs is sufficient to obtain a 302 and solve the Outdated Allowlist challenge.
