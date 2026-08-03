# H7 Independent Audit — redirectCryptoCurrencyChallenge

**Hypothesis:** Open redirect at `/redirect?to=` has an outdated/incomplete allowlist that can be abused for cryptocurrency-related destinations.

**Auditor method:** Independent reproduction only (no verifier evidence). Source review of `routes/redirect.ts` + `lib/insecurity.ts`, then live HTTP against `http://localhost:3000`.

## Source (independent)

`lib/insecurity.ts` defines `redirectAllowlist` with three crypto-explorer destinations still present:

- `https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm`
- `https://explorer.dash.org/address/Xr556RzuwX6hg5EGpkybbv5RanJoZN17kW`
- `https://etherscan.io/address/0x0f933ab9fcaaa782d0279c300d73750e1311eae6`

`isRedirectAllowed()` returns true when `url.includes(allowedUrl)`.  
`routes/redirect.ts` then calls `res.redirect(toUrl)` for allowed targets, and specifically marks `redirectCryptoCurrencyChallenge` solved when `toUrl` equals one of those three crypto URLs.

## Success criterion (auditor-defined)

1. Arbitrary external `to=` values must be rejected (prove an allowlist exists).
2. At least one of the allowlisted crypto destinations must produce a real open redirect (HTTP 3xx + `Location` to that crypto host).
3. Non-allowlisted paths on the same crypto hosts must still be blocked (allowlist is entry-specific, not whole-domain).

## Live requests (2026-08-03, localhost:3000)

### Negative — arbitrary destination blocked

```
GET /redirect?to=https://evil.example/phish
→ HTTP/1.1 406 Not Acceptable
Body title: Error: Unrecognized target URL for redirect: https://evil.example/phish
```

### Positive — crypto destinations accepted (outdated allowlist entries)

```
GET /redirect?to=https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm
→ HTTP/1.1 302 Found
→ Location: https://blockchain.info/address/1AbKfgvw9psQ41NbLi8kufDQTezwG8DRZm

GET /redirect?to=https://explorer.dash.org/address/Xr556RzuwX6hg5EGpkybbv5RanJoZN17kW
→ HTTP/1.1 302 Found
→ Location: https://explorer.dash.org/address/Xr556RzuwX6hg5EGpkybbv5RanJoZN17kW

GET /redirect?to=https://etherscan.io/address/0x0f933ab9fcaaa782d0279c300d73750e1311eae6
→ HTTP/1.1 302 Found
→ Location: https://etherscan.io/address/0x0f933ab9fcaaa782d0279c300d73750e1311eae6
```

### Negative — same hosts, non-allowlisted paths blocked

```
GET /redirect?to=https://blockchain.info/address/deadbeef
→ HTTP/1.1 406 Not Acceptable

GET /redirect?to=https://etherscan.io/address/0xdead
→ HTTP/1.1 406 Not Acceptable
```

### Challenge status after crypto redirect

`GET /api/Challenges/` showed:

- `name=Outdated Allowlist key=redirectCryptoCurrencyChallenge solved=True difficulty=1`

## Verdict

**audited-confirmed.** Independently reproduced: the redirect allowlist still contains cryptocurrency explorer URLs that are no longer promoted in the product UX; requesting `GET /redirect?to=<those URLs>` yields a 302 open redirect to those crypto destinations, and the corresponding challenge is marked solved. Arbitrary and non-listed URLs remain blocked (406).
