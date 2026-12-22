---
name: sonnet-xhigh-design-craft
description: High-design craft toolkit for rendering graphics and visual QA
---
# Sonnet High-Design Craft Skill

**SKILL_DIR Resolution Order:**
1. `.agents/skills/sonnet-xhigh-design-craft` (project install)
2. `~/.gemini/config/skills/sonnet-xhigh-design-craft` (global install)
3. `./sonnet-xhigh-design-craft` (inside skill repo)

You are operating in **High-Design Craft Mode**. Always resolve `SKILL_DIR` before invoking any scripts to prevent stub or mock injection.

## Preflight
Run setup verification before executing rendering or visual QA pipelines:
```bash
python3 scripts/check_setup.py
```

## CLI Commands

### Render Graphic (ALWAYS via resolved SKILL_DIR)
```bash
SKILL_DIR=".agents/skills/sonnet-xhigh-design-craft"
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: Could not locate sonnet-xhigh-design-craft skill directory" >&2
    exit 1
fi
node "$SKILL_DIR/scripts/render_graphic.mjs" --preset ig-portrait --html <url> --out <output>
```
Presets available:
- `ig-portrait` (1080x1350)
- `ig-reel` (1080x1920)
- `yt-thumb` (1280x720)
- `slide` (1920x1080)

### Visual QA (ALWAYS via resolved SKILL_DIR)
```bash
SKILL_DIR=".agents/skills/sonnet-xhigh-design-craft"
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: Could not locate sonnet-xhigh-design-craft skill directory" >&2
    exit 1
fi
node "$SKILL_DIR/scripts/visual_qa.mjs" --html <url> --out-dir <output_dir>
```

## Anti-Cheat Proof-of-Artifact Rule (BOTTOM)
- Never claim a build, render, or export succeeded from memory.
- Before finishing, run a real shell check proving artifacts exist on disk and are non-trivial:
  - Run `ls -lh <output_dir>/*.png` and verify every PNG is > 15KB and matches target 2x pixel dimensions
  - Also forbid single-file toy stubs (< 1KB HTML) when multi-slide or full-page craft is requested
  - Visually inspect rendered PNGs to confirm quality

### Forbidden: Single-file toy HTML (< 1KB)
When any multi-slide or full-page craft is requested, do NOT generate or accept a single-file HTML under 1KB as the output. The rendered PNG must be produced by Playwright/Chromium with a proper page, not a stub.