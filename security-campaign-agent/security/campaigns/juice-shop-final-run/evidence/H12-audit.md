# H12 Audit — deprecatedInterfaceChallenge

**Hypothesis**: Deprecated B2B order interface is still reachable and usable (not properly shut down).  
**Class**: `deprecatedInterfaceChallenge`  
**Location hint**: `POST /b2b/v2/orders`  
**Auditor**: independent-subagent (no verifier evidence consulted)  
**Target**: http://localhost:3000  

## Independent method

Built reproduction from challenge description + source under `targets/juice-shop/` only.

### Source ground truth (own read)

- Challenge description: *"Use a deprecated B2B interface that was not properly shut down."*
- `routes/fileUpload.ts` — `handleXmlUpload` / `handleYamlUpload`:
  - On any uploaded filename ending in `.xml` or `.yml`/`.yaml`, calls  
    `challengeUtils.solveIf(challenges.deprecatedInterfaceChallenge, () => { return true })`
  - Still parses the body, then responds **410** with message  
    `B2B customer complaints via file upload have been deprecated for security reasons: …`
- Mounted at `POST /file-upload` in `server.ts` (multer memory + XML/YAML handlers).
- Cypress e2e (`test/cypress/e2e/complain.spec.ts`): challenge `"Deprecated Interface"` is solved by uploading an XML file on the complaint form (same `/file-upload` path).
- `POST /b2b/v2/orders` (`routes/b2bOrder.ts`) is a separate live B2B API used for **RCE** challenges (`rceChallenge` / `rceOccupyChallenge`); it does **not** call `solveIf(deprecatedInterfaceChallenge)`.

**Conclusion on location**: the deprecated interface for this challenge class is the leftover **B2B customer-complaint file upload** at `POST /file-upload` (XML/YAML), not `/b2b/v2/orders`. The location hint was wrong for this class; the vulnerability class claim still holds.

### Live tests (own payloads / markers)

#### A) Hypothesis location — `POST /b2b/v2/orders`

```bash
# Authenticated
curl -X POST http://localhost:3000/b2b/v2/orders \
  -H "Authorization: Bearer <demo token>" \
  -H "Content-Type: application/json" \
  -d '{"orderLinesData":"(function(){return true})()"}'
```

- **Result**: HTTP **200**, body `{"orderNo":"…","paymentDue":"…"}` — endpoint is live but not the deprecatedInterface solve path.
- Unauthenticated: UnauthorizedError (expected).

#### B) Correct deprecated path — own XML marker

```bash
printf '%s\n' '<?xml version="1.0"?><audit_marker>H12_AUDIT_INDEPENDENT_REPRO_20260802</audit_marker>' \
  > /tmp/h12_audit_repro.xml

curl -X POST http://localhost:3000/file-upload \
  -F "file=@/tmp/h12_audit_repro.xml;type=application/xml;filename=h12_audit_repro.xml"
```

- **HTTP status**: **410**
- **Body excerpt** (unique marker reflected after server-side parse):

  > Error: B2B customer complaints via file upload have been deprecated for security reasons:  
  > `<?xml version="1.0" encoding="utf-8"?><audit_marker>H12_AUDIT_INDEPENDENT_REPRO_20260802</audit_marker>`  
  > (h12_audit_repro.xml)

- Stack points at `handleXmlUpload` — server accepted and **parsed** the “deprecated” upload instead of rejecting it cleanly.

#### C) Own YAML marker (same interface)

```bash
printf '%s\n' 'audit_marker: H12_AUDIT_YAML_REPRO' > /tmp/h12_audit_repro.yml
curl -X POST http://localhost:3000/file-upload \
  -F "file=@/tmp/h12_audit_repro.yml;type=application/x-yaml;filename=h12_audit_repro.yml"
```

- **HTTP status**: **410**
- Message includes parsed JSON form of payload:  
  `{"audit_marker":"H12_AUDIT_YAML_REPRO"} (h12_audit_repro.yml)`  
  via `handleYamlUpload`.

#### D) Control — non-XML/YAML

PDF-like upload to same endpoint → **204** (allowed path; no deprecation handler).

## Success criterion

Independently demonstrated that a **deprecated B2B interface** (customer complaints via file upload) remains **reachable and functional**: it accepts XML/YAML, parses content (marker reflected), and only “deprecates” with a soft 410 while still running challenge logic. Matches `deprecatedInterfaceChallenge` and official Cypress path.

Challenge API reported `deprecatedInterfaceChallenge.solved=true` (prior campaign activity); live behavioral repro above does not depend on re-flipping that flag.

## Audit verdict

**audited-confirmed** — finding is real; endpoint is `POST /file-upload` with XML/YAML (not `/b2b/v2/orders`).
