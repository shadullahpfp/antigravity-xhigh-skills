# Pre-Deploy Security Audit Protocol (Carbon XHigh v4.0)

Mandatory pre-merge & pre-deploy security verification before declaring any full-stack web app or API done.

## 1. Server-Side Authentication on Every Mutating Route
- Every `POST`, `PUT`, `PATCH`, and `DELETE` route handler / Server Action MUST authenticate the caller server-side (`auth()`, session cookie check, or JWT verification).
- Enforce record/tenant ownership (`WHERE id = $1 AND org_id = $2` or `user_id = sessionUserId`) — NEVER trust client-supplied `userId`, `orgId`, or `role` in request payloads.
- Verify protected mutation endpoints live via unauthenticated probe:
  ```bash
  bash "$SKILL_DIR/../scripts/security_probe.sh" http://127.0.0.1:3000/api/projects
  ```
  Expect HTTP `401` or `403` and `[PASS]`.

## 2. Input Validation & XSS Sanitization
- Validate all incoming JSON bodies, query params, and URL params with strict schemas (`zod` / `pydantic`) and explicit max lengths.
- Ban raw `dangerouslySetInnerHTML`, unescaped `.innerHTML`, `eval()`, `exec()`, and `subprocess(..., shell=True)`.
- Parameterize all SQL queries; validate any user-controlled redirect URL against same-origin / allowlist.

## 3. Baseline Rate Limiting & Security Headers
- Protect auth, AI inference, webhook, upload, and billing routes with rate limiting (IP + user key) and bounded payload size limits.
- Set HTTP security headers in `next.config.*` / middleware (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, and strict CSP where practical).

## 4. `.env` & Secret Leak Gate
- Run static scanner before every commit and release:
  ```bash
  python3 "$SKILL_DIR/scripts/security_audit.py" .
  ```
- Confirm `.env`, `.env.local`, and private keys are ignored in `.gitignore`, `.env.example` contains variable names only, and zero tokens appear in source, logs, or JSON configs.
