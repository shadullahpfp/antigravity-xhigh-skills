---
name: carbon-xhigh-engineer
description: "Production full-stack engineering, npm live-version & cache guardrails, static/runtime security auditing, sequential CI loop gates, and 2-strike debugging (Carbon Mode)."
---

# Carbon XHigh Engineer (v4.0 Production Zero-Drift Studio)

Disciplined full-stack engineering with live version verification, clean dev recovery, and pre-deploy security hardening.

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

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts inside a user project root. Always invoke them from `$SKILL_DIR/scripts/` or `$SKILL_DIR/../scripts/`.

## Zero-Drift Engineering Protocol

1. **Package Version & Live Docs Gate (Before Installing Auth/Framework SDKs):**
   ```bash
   node "$SKILL_DIR/../scripts/pkg_version_gate.mjs" next react tailwindcss @clerk/nextjs
   ```
   Always fetch live API docs via `context7` MCP before writing Auth/App Router middleware (`proxy.ts`/`middleware.ts`) or providers so you never mix deprecated major versions.
2. **Lean Atomic Coding (`--mode lean`):**
   - Modify at most **2–3 files per batch**, then run typecheck/build (`loop_gate.py .`) before moving to the next batch.
   - **2-Strike Reset:** If the same error occurs twice in a row, **stop guessing** -> inspect exact stderr, run `clean_dev.sh` / `pkg_version_gate.mjs`, and re-verify docs with `context7` MCP.
3. **Clean Dev / `.next` Cache Guard:**
   Whenever switching between `npm run build` and `npm run dev` (or seeing `.next/routes-manifest.json ENOENT`), clear stale ports & cache safely:
   ```bash
   bash "$SKILL_DIR/../scripts/clean_dev.sh" --dir . --ports 3000,3001
   ```
4. **Pre-Deploy Security & Deterministic Gate Loop:** Read `$SKILL_DIR/references/SECURITY_AUDIT_PROTOCOL.md`, implement real working handlers (zero `TODO`, `pass`, or stubbed UI buttons), and verify every change BEFORE conventional commits:
   ```bash
   python3 "$SKILL_DIR/scripts/security_audit.py" .
   python3 "$SKILL_DIR/scripts/loop_gate.py" .
   python3 "$SKILL_DIR/../scripts/gate_check.py"
   python3 "$SKILL_DIR/scripts/api_smoke.py" --url http://127.0.0.1:3000/api/health --expect-status 200 --expect-keys ok
   bash "$SKILL_DIR/../scripts/security_probe.sh" http://127.0.0.1:3000/api/projects
   ```

## Reference-Aware Implementation Rule

If `style_lock.json` or `design_tokens.css` exists, consume its CSS variables and WCAG-safe `--accent-text-safe` / `--headline-accent` tokens across every component.

## External Ecosystem Hooks (Lazy-Load Only During Engineering/Security Phases)

| Hook | Path | Purpose |
|---|---|---|
| `security-audit-skill` | `.agents/ecosystem/security/security-audit-skill/` | Trust-boundary verification & exploit chain checks |
| `trailofbits-skills` | `.agents/ecosystem/security/trailofbits-skills/` | Differential PR security review & workflow hardening |
| `clerk-skills` | `.agents/ecosystem/security/clerk-skills/` | Current Clerk App Router auth, middleware & webhook verification |
| `supabase-agent-skills` | `.agents/ecosystem/vibe-coding/supabase-agent-skills/` | Postgres RLS policies & query performance patterns |
| `semgrep-mcp` / `serena-mcp` | `.agents/ecosystem/security/semgrep-mcp/`, `vibe-coding/serena-mcp/` | Deep AST security scans & headless code indexing |

## Mandatory Proof-of-Artifact Rule

Never claim code is secure, built, or passing from memory. Print real terminal proof before finishing: `loop_gate.py` `[PASS]` exit `0`, `security_audit.py` exit `0`, `security_probe.sh` `HTTP 401/403` rejection proof (for protected APIs), and `git status -s`.
