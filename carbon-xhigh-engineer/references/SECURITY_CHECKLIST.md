# Security Hardening Checklist (Carbon XHigh v3)

Run `python3 "$SKILL_DIR/scripts/security_audit.py" .` before every commit or deployment.

## Secrets & Configuration
- [ ] Zero API keys, tokens, or private keys committed in code, JSON, Markdown, or logs.
- [ ] `.env`, `.env.local`, and key files listed in `.gitignore`.
- [ ] Example variable names documented in `.env.example` with empty/placeholder values only.

## Injection Prevention
- [ ] Zero `subprocess(..., shell=True)`, `os.system()`, or `os.popen()`; always pass list args.
- [ ] Zero raw SQL string concatenation or f-strings; always use parameterized queries / ORM binds.
- [ ] Zero dynamic `eval()`, `exec()`, `pickle.loads()`, or `yaml.load()` without `SafeLoader`.
- [ ] Zero unescaped `dangerouslySetInnerHTML` or direct `.innerHTML =` with user-controlled strings.

## Access Control & File Safety
- [ ] Validate and canonicalize paths (`resolve()`) before file I/O; reject `..` escaping target root.
- [ ] Enforce auth + authorization checks on every server mutation and tenant-scoped query.
- [ ] Keep TLS verification enabled (`verify=True`, `rejectUnauthorized: true`).
- [ ] Return minimal, non-sensitive error responses to clients (log stack traces server-side only).
