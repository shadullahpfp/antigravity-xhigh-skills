# antigravity-xhigh-skills

**Executable Agent Skills repository** — four specialized skill toolchains for architecture, engineering, design, and media/video pipelines. Built for Antigravity with zero paid APIs, 100% open-source local tooling.

## Quick Install

```bash
# One-command project install
git clone https://github.com/shadullahpfp/antigravity-xhigh-skills.git
bash antigravity-xhigh-skills/install.sh --project /path/to/your-project
```

This installs all 4 skills + helpers into `your-project/.agents/skills/`.

### Global Install (optional)

```bash
bash antigravity-xhigh-skills/install.sh --global
# Symlinks skills into ~/.gemini/config/skills for shared access
```

## Environment Setup & Plugin/MCP Auto-Detect

```bash
# Run preflight check (JSON report)
python3 scripts/check_setup.py --json

# Install media deps (faster-whisper, auto-editor)
bash scripts/bootstrap.sh --media

# Install Playwright Chromium (design/video rendering)
bash scripts/bootstrap.sh --design

# Copy recommended MCP config if none exists
bash scripts/bootstrap.sh --plugins
```

The check detects:
- Core binaries: `git`, `python3`, `node`, `npm`, `ffmpeg`, `ffprobe`
- Optional: `playwright` (Chromium), `faster-whisper`, `auto-editor`, `gh`
- Antigravity/Workspace MCP plugin configs

## Gatekeeper (Runs All Checks)

```bash
# Phase 1 scaffold verification
python3 scripts/gate_check.py --phase 1

# Individual skill smoke test
python3 scripts/gate_check.py --skill opus-xhigh-architect
python3 scripts/gate_check.py --skill carbon-xhigh-engineer
python3 scripts/gate_check.py --skill sonnet-xhigh-design-craft
python3 scripts/gate_check.py --skill neon-xhigh-media-video

# Full end-to-end smoke tests (creates /tmp/xhigh_smoke)
python3 scripts/gate_check.py --all
```

---

## Skill Toolchains

### Opus XHigh Architect — Architecture & Specs
**Path:** `opus-xhigh-architect/`

```bash
# Map any repository to JSON/MD architecture tree
python3 scripts/repo_mapper.py [--format json|md] [--out FILE] [--max-depth N]

# Validate PLAN.md spec (Goals, Architecture, ≥5 Failure Modes, Verification Contract)
python3 scripts/spec_linter.py PLAN.md
```

**Template:** `templates/PLAN_TEMPLATE.md` — reusable xhigh architectural spec.

---

### Carbon XHigh Engineer — Security & Loop Gates
**Path:** `carbon-xhigh-engineer/`

```bash
# Static security audit (secrets, shell=True, raw SQL f-strings, eval/exec, .env in .gitignore)
python3 scripts/security_audit.py [PATH] [--json]

# Auto-detect stack (Python/Node/Go) and run lint + typecheck + build + tests
python3 scripts/loop_gate.py [PROJECT_DIR] [--json]
```

**Reference:** `references/SECURITY_CHECKLIST.md` — production hardening guide.

---

### Sonnet XHigh Design Craft — Graphic Design QA
**Path:** `sonnet-xhigh-design-craft/`

```bash
# Render HTML/CSS to 2x PNG via Playwright (presets: ig-portrait|ig-reel|yt-thumb|slide)
node scripts/render_graphic.mjs <preset> <input.html> <output.png>

# Visual QA: desktop (1440x900) + mobile (390x844) screenshots, console errors, overflow check
node scripts/visual_qa.mjs <url-or-file.html>
```

**Templates:**
- `templates/design_tokens.css` — WCAG contrast colors, safe-zone padding
- `templates/sample_card.html` — editorial starter card

---

### Neon XHigh Media Video — AI Video Pipeline
**Path:** `neon-xhigh-media-video/`

```bash
# Probe media metadata (resolution, fps, codec, pix_fmt, duration, audio)
python3 scripts/probe_media.py input.mp4 [--json]

# Transcribe offline (faster-whisper) → word-level JSON + styled .ass safe-zone subs
python3 scripts/transcribe_captions.py input.mp4 --out ./out

# Auto-edit: EDL-driven cuts OR auto-trim silences + EBU R128 -14 LUFS loudnorm
# Output: H.264 libx264 crf 17 yuv420p AAC 192k +faststart (1080x1920 or 1920x1080)
python3 scripts/auto_edit.py input.mp4 --out output.mp4 [--edl edl.json] [--resolution 1080x1920]

# 4x3 contact sheet PNG + volumedetect audio verification
python3 scripts/make_qa_sheet.py input.mp4 [--out contact.png]
```

**Template:** `templates/edl_schema.json` — Edit Decision List with motion overlay hooks.

---

## Slash-Command Workflows

| Workflow | Command | Description |
|----------|---------|-------------|
| **Website (Next.js + AI)** | `/plan` → `/boost` | Scaffold site, add AI SDK + Vercel AI Gateway, deploy |
| **Graphic Design** | `/plan` → `sonnet` skill | Spec brand system → render_card → visual_qa |
| **AI Raw Video Editing** | `/plan` → `neon` skill | Raw footage → probe → transcribe → auto_edit → qa_sheet |
| **Full-Stack SaaS** | `/plan` → `/boost` + `carbon` + `opus` | Auth (Clerk) + DB + API + security audit + loop_gate CI |

---

## Repository Structure

```
antigravity-xhigh-skills/
├── scripts/
│   ├── check_setup.py       # Environment & plugin doctor
│   ├── bootstrap.sh         # Idempotent installer (--media, --design, --plugins)
│   ├── gate_check.py        # Master verifier (--phase, --skill, --all)
│   ├── auto_edit.py         # Neon: video pipeline
│   ├── loop_gate.py         # Carbon: CI gate runner
│   ├── make_qa_sheet.py     # Neon: contact sheet
│   ├── probe_media.py       # Neon: ffprobe wrapper
│   ├── security_audit.py    # Carbon: static scanner
│   └── transcribe_captions.py # Neon: faster-whisper
├── configs/
│   └── recommended-mcp.json # Standard MCP servers (Playwright, Fetch, FS, Git)
├── install.sh               # Project/global installer
├── .gitignore
├── opus-xhigh-architect/
│   ├── scripts/repo_mapper.py
│   ├── scripts/spec_linter.py
│   ├── templates/PLAN_TEMPLATE.md
│   └── SKILL.md
├── carbon-xhigh-engineer/
│   ├── scripts/security_audit.py
│   ├── scripts/loop_gate.py
│   ├── references/SECURITY_CHECKLIST.md
│   └── SKILL.md
├── sonnet-xhigh-design-craft/
│   ├── scripts/render_graphic.mjs
│   ├── scripts/visual_qa.mjs
│   ├── templates/design_tokens.css
│   ├── templates/sample_card.html
│   └── SKILL.md
└── neon-xhigh-media-video/
    ├── scripts/probe_media.py
    ├── scripts/transcribe_captions.py
    ├── scripts/auto_edit.py
    ├── scripts/make_qa_sheet.py
    ├── templates/edl_schema.json
    └── SKILL.md
```

---

## Zero Paid APIs

Every script uses only:
- Python stdlib / Node.js
- FFmpeg / ffprobe
- Playwright (Chromium)
- faster-whisper (local CPU inference)
- auto-editor
- Standard linters: ruff, mypy, eslint, tsc, golangci-lint

No cloud API keys required.

---

## License

MIT