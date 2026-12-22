---
name: opus-xhigh-architect
description: Deep reasoning, repository mapping, PLAN.md architectural spec linting, and deterministic multi-skill task routing (Opus 5.5 Mode). Use before building websites, SaaS apps, graphics/carousels, or video pipelines so execution follows a verified blueprint.
---

# Opus XHigh Architect (v3 Production Studio Edition)

Deep systems architecture, failure-first specification design, and multi-skill orchestration with zero paid APIs.

## Mandatory `SKILL_DIR` Resolution

Resolve `SKILL_DIR` in this exact order before running any script:

```bash
SKILL_DIR=""
if [ -d ".agents/skills/opus-xhigh-architect" ]; then
    SKILL_DIR=".agents/skills/opus-xhigh-architect"
elif [ -d "$HOME/.gemini/config/skills/opus-xhigh-architect" ]; then
    SKILL_DIR="$HOME/.gemini/config/skills/opus-xhigh-architect"
elif [ -d "./opus-xhigh-architect" ]; then
    SKILL_DIR="./opus-xhigh-architect"
fi
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: opus-xhigh-architect not found in .agents/skills/, ~/.gemini/config/skills/, or ./" >&2
    exit 1
fi
```

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts (`repo_mapper.py`, `spec_linter.py`, `task_router.py`, etc.) inside a user's project root. Always invoke them from `$SKILL_DIR/scripts/`.

## Preflight & Tooling

```bash
# 1. Map any codebase cleanly (JSON or Markdown; ignores .git, node_modules, .venv, dist, exports)
python3 "$SKILL_DIR/scripts/repo_mapper.py" . --format md --out /tmp/repo_map.md

# 2. Route a user request (with optional --ref / --template prepending ref_lock.py automatically)
# Presets: editorial-grid | swiss-dark | bold-magazine | clean-saas | sky-editorial | cobalt-studio | emerald-creator | offwhite-electric
python3 "$SKILL_DIR/scripts/task_router.py" --task "<describe the goal>" --template sky-editorial

# 3. Lock universal style DNA when any reference image/HTML/URL/preset is provided
python3 "$SKILL_DIR/../scripts/ref_lock.py" --template sky-editorial --out style_lock.json --emit-css design_tokens.css

# 4. Validate PLAN.md before writing implementation code
python3 "$SKILL_DIR/scripts/spec_linter.py" PLAN.md
```

## Workflow Protocol

1. **Map First:** Run `repo_mapper.py` on existing projects so architecture matches actual frameworks, routes, entrypoints, and env var names.
2. **Route Explicitly:** Run `task_router.py --task "..."` to commit to the right skill chain (`opus` -> `sonnet` / `carbon` / `neon`).
3. **Draft `PLAN.md`:** Copy structure from `$SKILL_DIR/templates/PLAN_TEMPLATE.md` and consult `$SKILL_DIR/references/ARCHITECTURE_PATTERNS.md`. Always include:
   - Goals & Explicit Non-Goals
   - System Architecture & File Tree
   - Visual / Media Contract (whenever UI, design, carousel, cover, thumbnail, audio, or video is involved)
   - >= 5 concrete Failure Modes with Mitigations
   - Executable Verification Contract with expected exit code `0`
4. **Lint Until Green:** Run `spec_linter.py PLAN.md`. Fix every reported `[FAIL]` before starting implementation.
5. **Context Hygiene:** Use `context7` MCP when checking Next.js, Tailwind, FFmpeg, Playwright, Hyperframes, or Remotion APIs so you never hallucinate outdated syntax.

## Mandatory Proof-of-Artifact Rule

Never claim architecture mapping, routing, or spec linting is complete from memory. Before finishing, print real terminal proof in your output:
- `ls -lh PLAN.md` (or generated map file)
- Exact stdout + exit code `0` from `spec_linter.py PLAN.md` and/or `task_router.py`
- Never report `[PASS]` without executing the actual command.
