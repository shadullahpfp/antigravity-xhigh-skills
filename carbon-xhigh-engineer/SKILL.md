---
name: carbon-xhigh-engineer
description: Production full-stack engineering, root-cause debugging, static security auditing, sequential CI loop gates, and local API smoke verification (Gemini 4 Carbon Mode). Use whenever writing, fixing, refactoring, testing, or securing backend/frontend/CLI code.
---

# Carbon XHigh Engineer (v3 Production Studio Edition)

Disciplined full-stack engineering, root-cause debugging, and security enforcement with zero paid APIs.

## Mandatory `SKILL_DIR` Resolution

Resolve `SKILL_DIR` in this exact order before running any script:

```bash
SKILL_DIR=""
if [ -d ".agents/skills/carbon-xhigh-engineer" ]; then
    SKILL_DIR=".agents/skills/carbon-xhigh-engineer"
elif [ -d "$HOME/.gemini/config/skills/carbon-xhigh-engineer" ]; then
    SKILL_DIR="$HOME/.gemini/config/skills/carbon-xhigh-engineer"
elif [ -d "./carbon-xhigh-engineer" ]; then
    SKILL_DIR="./carbon-xhigh-engineer"
fi
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: carbon-xhigh-engineer not found in .agents/skills/, ~/.gemini/config/skills/, or ./" >&2
    exit 1
fi
```

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts (`security_audit.py`, `loop_gate.py`, `api_smoke.py`, etc.) inside a user's project root. Always invoke them from `$SKILL_DIR/scripts/`.

## Toolchain Commands

```bash
# 1. Static security audit (directory OR single file; exits non-zero on HIGH/CRITICAL)
python3 "$SKILL_DIR/scripts/security_audit.py" .

# 2. Auto-detect stack (Node/Python/Make) and run Lint -> Typecheck -> Build -> Tests
python3 "$SKILL_DIR/scripts/loop_gate.py" .

# 3. Verify live local server endpoint & JSON keys
python3 "$SKILL_DIR/scripts/api_smoke.py" --url http://127.0.0.1:3000/api/health --expect-status 200 --expect-keys ok
```

## Root-Cause Debugging Protocol

1. Reproduce with the exact failing command and read the full traceback/stderr.
2. Consult `$SKILL_DIR/references/PRODUCTION_ENGINEERING.md` and `$SKILL_DIR/references/SECURITY_CHECKLIST.md`.
3. Fix the real underlying defect — never weaken tests, swallow errors, or disable lint/security checks.
4. Loop `security_audit.py` + `loop_gate.py` (+ `api_smoke.py` for servers) until exit code is `0`.
5. Use `context7` MCP to confirm current API signatures (Next.js, React, Tailwind, FastAPI, Ruff) rather than guessing.

## Reference-Aware Implementation Rule (v3.1)

If `style_lock.json` or `design_tokens.css` exists in the project root (created by `scripts/ref_lock.py`), consume its CSS variables and WCAG-safe `--accent-text-safe` / `--accent-ink` tokens across every frontend component instead of hardcoding ad-hoc colors or fonts.

## Mandatory Proof-of-Artifact Rule

Never claim code is secure, built, fixed, or passing from memory. Before reporting completion, print real terminal proof:
- Exact `[PASS]` table and exit code `0` from `loop_gate.py`
- Exact `[PASS]` summary and exit code `0` from `security_audit.py`
- For HTTP services, exact HTTP status, latency, and JSON key check from `api_smoke.py`
- `git status -s` / `git diff --stat` confirming only intended files changed
