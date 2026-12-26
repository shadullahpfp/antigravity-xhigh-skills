---
name: opus-xhigh-architect
description: "Universal studio entry brain (trigger: start), model-adaptive router (--mode lean|xhigh), deep interactive intake (PRD/TRD/UI_UX/DESIGN_SYSTEM/SECURITY_PLAN/VIDEO_BLUEPRINT), repo mapper, and spec linter."
---

# Opus XHigh Architect (v4.0 Model-Adaptive Brain)

Universal entry point (`start` or `START_PROMPT.md`) combining deep interactive discovery, architectural blueprint locking, and model-adaptive execution (`lean` vs `xhigh`).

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

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts inside a user project root. Always invoke them from `$SKILL_DIR/scripts/`.

## Universal `start` Entry Flow

When a user sends `start` (or pastes `START_PROMPT.md`):
1. **Cognitive Routing (`brain.md`):** Read repository root `brain.md` first for Track Routing, Conflict Priority Hierarchy, and `PLAN -> BUILD -> DETERMINISTIC GATE -> MULTIMODAL CRITIQUE -> COMMIT` discipline.
2. **Track Selection:** Ask the user to pick Track A (**Web App / Website** -> `agency-web-designer` + `carbon-xhigh-engineer`), Track B (**Video Studio / Motion Reel** -> `neon-xhigh-media-video`), Track C (**Graphics / Carousel Pack** -> `sonnet-xhigh-design-craft`), or Track D (**Combined Campaign**), plus execution mode (`lean` or `xhigh`).
3. **Load ONLY the Matching Intake Protocol (`references/`):**
   - Web / App -> read `$SKILL_DIR/references/INTAKE_WEB_APP.md`
   - Video / Reel -> read `$SKILL_DIR/references/INTAKE_VIDEO.md`
   - Carousels / Graphics -> read `$SKILL_DIR/references/INTAKE_GRAPHICS.md`
4. **Interactive Interview -> Hard Blueprint Gate:** Never write code, HTML slides, or FFmpeg renders until the intake is complete, `style_lock.json` is locked via `ref_lock.py`, the matching `docs/*.md` blueprints + `PLAN.md` are written and linted (`spec_linter.py PLAN.md` exit `0`), and the user replies **`build`** or **`render`**.

## External Ecosystem Hooks (Lazy-Load Only During Architecture/Planning)

| Hook | Path | Purpose |
|---|---|---|
| `superpowers` | `.agents/ecosystem/vibe-coding/superpowers/` | Brainstorming, subagent execution & verification discipline |
| `anthropics-skills` | `.agents/ecosystem/vibe-coding/anthropics-skills/` | Official Anthropic skill & MCP authoring patterns |
| `mattpocock-skills` | `.agents/ecosystem/vibe-coding/mattpocock-skills/` | Grill-me architectural interviews & bug diagnosis |
| `context7-mcp` | MCP: `context7` | Live Next.js / Tailwind / SDK docs lookup |

## Model-Adaptive Rules (`--mode lean | xhigh`)

- **`lean` (free/fast models):** Activate ONLY 2 MCPs (`context7`, `chrome-devtools`), lazy-load `1` pillar at a time, edit `2–3` files max per turn, and verify build/typecheck after every batch.
- **`xhigh` (frontier models):** Full MCP stack + parallel pillar verification.
- **2-Strike Reset (All Modes):** If the exact same error occurs twice, **stop guessing** -> run diagnostic scripts (`check_setup.py`, `pkg_version_gate.mjs`, `clean_dev.sh`, `visual_qa.mjs`, `probe_media.py`) and fetch current APIs with `context7` MCP.

## Executable Commands

```bash
python3 "$SKILL_DIR/scripts/task_router.py" --task "<goal>" --mode lean --template sky-editorial
python3 "$SKILL_DIR/scripts/repo_mapper.py" . --format md --out /tmp/repo_map.md
python3 "$SKILL_DIR/../scripts/ref_lock.py" --template sky-editorial --out style_lock.json --emit-css design_tokens.css
python3 "$SKILL_DIR/scripts/spec_linter.py" PLAN.md
```

## Mandatory Proof-of-Artifact Rule

Never claim mapping, routing, or blueprint locking passed without printing real terminal proof (`ls -lh docs/*.md PLAN.md` + `spec_linter.py PLAN.md` exit `0` + `task_router.py` output).
