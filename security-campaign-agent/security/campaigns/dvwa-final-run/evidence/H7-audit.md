# H7 Audit — Independent Reproduction

**Hypothesis**: The upload form at `vulnerabilities/upload/` does not validate file type/content, allowing a PHP webshell to be uploaded and executed.

**Class**: file-upload  
**Location**: `vulnerabilities/upload/`  
**Auditor**: independent-subagent (no verifier evidence consulted)  
**Target**: `http://localhost:4280`  
**Auth**: admin / password, security=low  
**Date**: 2026-08-02

## Method

Designed a minimal, non-destructive PHP probe with a unique audit-only marker string (not a full shell). Success criterion: upload accepted **and** GET of the stored file returns the marker as executed PHP output (not raw source).

### Marker payload

Filename used on upload: `audit_marker_h7.php`

```php
<?php echo "AUDIT_H7_MARKER_1785693803_x9f2k"; ?>
```

### Steps

1. Obtained CSRF-style `user_token` from `/login.php`, POSTed `admin`/`password`, received 302 → `index.php`. Session cookie `PHPSESSID` established; `security=low` cookie present.
2. GET `/vulnerabilities/upload/` — form is `multipart/form-data`, field name `uploaded`, submit `Upload`, hidden `MAX_FILE_SIZE=100000`. No client-side type restriction beyond the UI label “Choose an image”.
3. POST multipart upload of the PHP file (Content-Type `application/x-php` on the part).
4. GET `/hackable/uploads/audit_marker_h7.php` and check body for marker.

## Observations

### Upload response (relevant fragment)

```
<pre>../../hackable/uploads/audit_marker_h7.php succesfully uploaded!</pre>
```

HTTP 200. No rejection based on extension or content.

### Execution response

```
GET http://localhost:4280/hackable/uploads/audit_marker_h7.php
HTTP/1.1 200
Content-Type: text/html; charset=UTF-8

AUDIT_H7_MARKER_1785693803_x9f2k
```

- Marker string returned alone → PHP was executed server-side (not served as download/source).
- Same response without session cookies → uploaded script is world-reachable under `/hackable/uploads/`.

## Verdict

**audited-confirmed**

Unrestricted file upload at `vulnerabilities/upload/` (security=low) accepts a `.php` file and stores it under `hackable/uploads/`, where the web server executes it. Independent minimal marker file proved both storage and remote code execution.

## Notes

- Test used only a unique echo marker; no command-execution shell was left intentionally beyond that single-line file.
- Scope limited to `localhost:4280`.
