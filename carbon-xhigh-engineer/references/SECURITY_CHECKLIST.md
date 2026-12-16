# Security Checklist — Production Hardening

## 1. Secrets & Environment
- [ ] Never hardcode API keys, tokens, or passwords in source
- [ ] Store credentials in `.env` (gitignored) or secret manager
- [ ] Rotate leaked keys immediately after discovery
- [ ] CI/CD: never echo secrets to logs

## 2. Code Patterns
- [ ] Avoid `eval()` / `exec()` — prefer explicit parsing
- [ ] Avoid `shell=True` — use argument lists instead
- [ ] Parameterize all SQL queries — no f-string SQL interpolation
- [ ] Sanitize all user input before display or execution

## 3. Supply Chain
- [ ] Pin exact dependency versions in lockfiles
- [ ] Run dependency vulnerability scans (`npm audit`, `pip-audit`)
- [ ] Sign releases / verify checksums

## 4. Access Control
- [ ] Enforce least-privilege for all service accounts
- [ ] Require MFA on admin and deploy accounts
- [ ] Review third-party integration scopes
