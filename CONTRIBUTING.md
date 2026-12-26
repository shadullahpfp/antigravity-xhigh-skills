# Contributing to `antigravity-xhigh-skills`

Thank you for helping grow this open-source Agent Skills engine for Google Antigravity and Claude Code. Every contribution must keep `brain.md`, skill validation, cross-platform installers, and real output quality deterministic.

## Repository Layout

```text
antigravity-xhigh-skills/
├── brain.md                    # Master Cognitive Router & Quality Gate contract
├── install.sh                  # Portable --target / --preset / --mode / --uninstall / curl installer
├── opus-xhigh-architect/       # Architecture, universal `start` intake & blueprint linter
├── agency-web-designer/        # Brand token extraction, anti-slop rules & 3-viewport web QA
├── carbon-xhigh-engineer/      # Zero-drift version gate, security probes & loop CI gates
├── sonnet-xhigh-design-craft/  # 8 visual presets, 2x carousels, thumbnails & SVG/WCAG audit
├── neon-xhigh-media-video/     # Broadcast editing, captions, Light-Editorial motion & QA sheets
├── configs/                    # Profiles, ecosystem registry, MCP pack & style_lock schema
└── scripts/                    # Shared CLI tools (validate_skills.py, gate_check.py, ref_lock.py...)
```

## Authoring or Updating a Skill

Every skill under this repository MUST satisfy all contract checks enforced by `scripts/validate_skills.py` and `scripts/gate_check.py`:

1. **Exact `SKILL.md` Filename & Valid YAML Frontmatter:**
   - Must be named uppercase `SKILL.md`.
   - Top YAML block (`---` ... `---`) must define `name` (matching the directory name) and double-quoted `description` (`"..."`) so colons never break strict YAML parsers.
   - Keep root `SKILL.md` under `1400` tokens (`--max-tokens 1400` in CI) by moving deep playbooks and interview scripts into `references/`.
2. **Mandatory `SKILL_DIR` Resolution Block:**
   Resolve scripts in exact order:
   1. `.agents/skills/<skill-name>`
   2. `~/.gemini/config/skills/<skill-name>`
   3. `./<skill-name>`
   Explicitly forbid copying, stubbing, or overwriting skill scripts inside a user's project root.
3. **Mandatory Proof-of-Artifact Rule:**
   Require real terminal output (`ls -lh`, `ffprobe`, `visual_qa.mjs`, `make_qa_sheet.py`, `loop_gate.py`) before claiming any task is complete.
4. **Register in `brain.md`:**
   Add any new core skill directory to Section 2 and Section 3 of `brain.md`, plus `CORE_STUDIO_SKILLS` in `scripts/validate_skills.py`, `SKILL_NAMES` in `scripts/gate_check.py`, and `install.sh`.
5. **No Personal Machine Leaks or Stubs:**
   Zero hardcoded machine-local home paths, zero secrets, zero `TODO`/`pass` script stubs, and zero bloat inside Git. Keep showcase binaries lightweight and web-optimized.

## Local Pre-PR Verification Checklist

Run these exact checks from the repository root before opening a pull request:

```bash
python3 scripts/validate_skills.py
python3 scripts/gate_check.py
bash -n install.sh && ./install.sh --dry-run
```

If you modified Playwright rendering, FFmpeg pipelines, or installer presets, also run the full E2E suite:

```bash
python3 scripts/gate_check.py --all
```

Include real verified output metrics (command exit codes or rendered screenshots) in your pull request description.
