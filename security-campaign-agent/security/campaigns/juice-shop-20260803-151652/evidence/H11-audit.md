# H11 Independent Audit — deprecatedInterfaceChallenge

**Hypothesis:** Deprecated file-upload interface still accepts XML/YAML uploads that should have been retired (security misconfiguration).  
**Class:** `deprecatedInterfaceChallenge`  
**Location:** `POST /file-upload` (`routes/fileUpload.ts`)  
**Auditor method:** independent-subagent (no access to verifier evidence)  
**Target:** `http://localhost:3000`  
**Result:** **audited-confirmed**

## Independent success criteria

1. Craft original XML and YAML payloads with unique audit markers (not copied from any prior test).
2. `POST` them as multipart `file` to `/file-upload`.
3. Confirm the server does **not** hard-reject the type; it still **parses** the body and answers via the deprecated B2B complaint path.
4. Control uploads of non-XML/YAML types take a different code path (no deprecation error with parsed content).

## Requests

### 1. XML upload

```bash
# Payload (marker: AUDIT_H11_XML_1785772062_INDEPENDENT)
<?xml version="1.0" encoding="UTF-8"?>
<complaint>
  <customer>IndependentAuditor</customer>
  <marker>AUDIT_H11_XML_1785772062_INDEPENDENT</marker>
  <message>Please process this B2B complaint via deprecated interface</message>
</complaint>

curl -X POST "http://localhost:3000/file-upload" \
  -F "file=@audit_h11_complaint.xml;type=application/xml"
```

**Response:** HTTP **410**

```json
{
  "error": {
    "message": "B2B customer complaints via file upload have been deprecated for security reasons: <?xml version=\"1.0\" encoding=\"utf-8\"?><complaint>  <customer>IndependentAuditor</customer>  <marker>AUDIT_H11_XML_1785772062_INDEPENDENT</marker>  <message>Please process this B2B complaint via deprecated interface</message></complaint> (audit_h11_complaint.xml)",
    "stack": "Error: ... at handleXmlUpload (/juice-shop/build/routes/fileUpload.js:116:22) ..."
  }
}
```

**Observation:** Status 410 alone would only mean “gone.” The body proves the deprecated handler still **parsed** the XML: encoding was normalized to `utf-8`, structure preserved, and the unique marker is echoed. Stack frames name `handleXmlUpload`.

### 2. YAML upload

```bash
# Payload (marker: AUDIT_H11_YAML_1785772062_INDEPENDENT)
complaint:
  customer: IndependentAuditor
  marker: AUDIT_H11_YAML_1785772062_INDEPENDENT
  message: Please process this B2B complaint via deprecated interface

curl -X POST "http://localhost:3000/file-upload" \
  -F "file=@audit_h11_complaint.yaml;type=application/x-yaml"
```

**Response:** HTTP **410**

```json
{
  "error": {
    "message": "B2B customer complaints via file upload have been deprecated for security reasons: {\"complaint\":{\"customer\":\"IndependentAuditor\",\"marker\":\"AUDIT_H11_YAML_1785772062_INDEPENDENT\",\"message\":\"Please process this B2B complaint via deprecated interface\"}} (audit_h11_complaint.yaml)",
    "stack": "Error: ... at handleYamlUpload (/juice-shop/build/routes/fileUpload.js:150:22) ..."
  }
}
```

**Observation:** YAML was fully loaded and re-emitted as JSON inside the deprecation error. Stack frames name `handleYamlUpload`. Same “retired” interface is still active for `.yaml`/`.yml`.

### 3. Controls

| Upload | HTTP | Body |
|--------|------|------|
| Minimal PDF (`audit_h11_control.pdf`) | 204 | empty (accepted without deprecated-path error) |
| Fake `.exe` | 204 | empty (type check does not block; no XML/YAML processing) |

Controls show XML/YAML are special-cased into the deprecated B2B complaint handlers, not treated like ordinary successful uploads.

## Source corroboration (read cold, not from verifier notes)

`server.ts` mounts:

```text
POST /file-upload → ... → handleZipFileUpload → handleXmlUpload → handleYamlUpload
```

In `routes/fileUpload.ts`:

- Extension `.xml` → `handleXmlUpload` solves `deprecatedInterfaceChallenge`, parses the buffer with `parseXmlString`, returns 410 with truncated parsed content.
- Extension `.yml`/`.yaml` → `handleYamlUpload` solves the same challenge, runs `yaml.load` in a VM sandbox, returns 410 with JSON of the parsed object.

So the live behavior matches: the interface is labeled deprecated in the error text but still **accepts, parses, and processes** XML/YAML uploads.

## Verdict

**audited-confirmed.** Independent reproduction with unique markers shows `POST /file-upload` still processes XML and YAML through the deprecated B2B complaint handlers (`handleXmlUpload` / `handleYamlUpload`), returning HTTP 410 with parsed content rather than refusing the retired interface outright.
