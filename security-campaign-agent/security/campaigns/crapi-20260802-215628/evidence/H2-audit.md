# H2 Audit — Independent Reproduction

**Hypothesis:** POST `/identity/api/auth/v2/check-otp` for password-reset OTP verification lacks effective rate limiting or attempt constraints, allowing OTP brute-force / guessing against a reset flow.

**Auditor method:** Independent live probes against `http://localhost:8888` with a self-created account; supporting source review of identity service OTP paths. Did **not** read verifier evidence `H2.md`.

**Verdict:** `audited-confirmed`

---

## Setup (own test account)

1. Registered user `a2f12396@example.com` via `POST /identity/api/auth/signup`.
2. Triggered password-reset OTP via `POST /identity/api/auth/forget-password` with that email → HTTP 200, OTP emailed.
3. Read OTP from local MailHog (`localhost:8025`) only to later prove the *correct* code still works after many failures (not used to “cheat” the failure path). Observed OTP: `3755` (4 digits).

OTP generation is 4 numeric digits (`OTPGenerator.generateRandom(4)`), so the search space is 10 000 codes.

---

## Live test A — no lockout on v2 after many wrong guesses

Fired **50 consecutive wrong OTPs** (0001–0050, skipping the real code) to:

```
POST /identity/api/auth/v2/check-otp
Content-Type: application/json
{"email":"a2f12396@example.com","otp":"<wrong>","password":"HackedPass1!"}
```

**Observed for all 50:**

- HTTP **500**
- Body: `{"message":"Invalid OTP! Please try again..","status":500}`
- **Never** returned attempt-exceeded / 503 / lockout messaging
- No progressive delay or HTTP 429

**Timing:** 50 requests completed in **~0.45 s** (~9 ms/req). Extrapolated full 4-digit space (~10 000 guesses) ≈ **~90 seconds** at this rate — practical offline-style online brute force.

**Then submitted the real OTP** (`3755`) on the same endpoint with a new password:

```
POST /identity/api/auth/v2/check-otp
{"email":"a2f12396@example.com","otp":"3755","password":"HackedPass1!"}
```

- HTTP **200**
- Body: `{"message":"OTP verified","status":200}`

**Login with attacker-chosen password:**

```
POST /identity/api/auth/login
{"email":"a2f12396@example.com","password":"HackedPass1!"}
```

- HTTP **200**, Bearer JWT issued, message `"Login successful"`.

Same pattern reproduced earlier with account `a2otp12365@example.com`: 30 wrong guesses, then correct OTP `6728` → password change + successful login.

---

## Live test B — control: v3 *does* enforce attempt limits

Separate account; 12 wrong OTPs to `POST /identity/api/auth/v3/check-otp`:

| Attempt | HTTP | Message |
|--------|------|---------|
| 1–9 | 500 | Invalid OTP! Please try again.. |
| 10 | **503** | **You've exceeded the number of attempts.** |
| 11–12 | 500 | ERROR.. |

Confirms the product *can* constrain OTP attempts (v3 path), but **v2 does not**.

---

## Independent source corroboration

`AuthController` documents v2 as allowing unbounded invalid OTP entry and routes it to `otpService.validateOtp`:

- `POST /v2/check-otp` → `validateOtp` (no attempt cap in controller)
- `POST /v3/check-otp` → `secureValidateOtp` (10-attempt invalidation)

In `OtpServiceImpl.validateOtp` (v2): on mismatch, `otp.setCount(count+1)` and return `INVALID_OTP` only — **no** branch that invalidates OTP or returns exceed-attempts based on `count`.

In `OtpServiceImpl.secureValidateOtp` (v3): when `count == 9` / `> 9`, OTP is invalidated and exceed / error responses are returned.

---

## Success criterion (auditor-defined)

Finding is real if, after **more failures than any reasonable OTP attempt budget** (here 50 ≫ 10), the same OTP remains redeemable and password reset succeeds with no rate-limit signal. **Met.**

Brute-force feasibility further supported by 4-digit OTP entropy and measured request throughput (~full space in under two minutes).

---

## Notes / scope

- Target: crAPI gym only (`localhost:8888`).
- No full 10 000-guess run was required; 50 failures + successful correct OTP + timing estimate is sufficient to establish missing constraints and practicality.
- Tokens redacted in this write-up where not needed.
