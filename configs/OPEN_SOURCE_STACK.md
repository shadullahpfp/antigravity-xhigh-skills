# Open-Source Production Stack (Zero Paid APIs)

`antigravity-xhigh-skills` v3 wires together 100% open-source, local-first CLI tools and MCP servers so fast/free models (`auto:smart`) produce reproducible, verified frontier-grade deliverables.

## Core Runtime

| Tool | Role | License | Install Hint |
|------|------|---------|--------------|
| `git` | Atomic commits, diff review, branching | GPL-2.0 | `brew install git` / `apt install git` |
| `python3` (3.11+ recommended) | Skill CLIs, AST scanners, FFmpeg orchestration | PSF | `brew install python@3.11` |
| `node` (20+ LTS) & `npm`/`npx` | Playwright renderers, motion graphics, MCP servers | MIT | `brew install node` |
| `ffmpeg` & `ffprobe` | Video editing, loudnorm EBU R128, ASS burn-in, probing, contact sheets | LGPL/GPL | `brew install ffmpeg` / `apt install ffmpeg` |
| `gh` | Optional PR / issue / release CLI automation | MIT | `brew install gh` |

> **FFmpeg required filters:** `ass`, `subtitles`, `loudnorm`, `acompressor`, `sidechaincompress`, `silencedetect`, `blackdetect`, `volumedetect`, `overlay`, `zoompan`. Run `python3 scripts/check_setup.py --fix-hints` to verify your build.

## Design & Graphic Rendering Stack (`sonnet-xhigh-design-craft`)

| Tool / Package | Role | Install Hint |
|----------------|------|--------------|
| `playwright` + Chromium | 2x/3x pixel-accurate HTML/CSS/SVG rendering, batch carousels, desktop+mobile visual QA | `bash scripts/bootstrap.sh --design` |
| `@resvg/resvg-js` (optional) | Fast standalone Rust/WASM SVG-to-PNG rasterizer | `npm install --no-save @resvg/resvg-js` |

Installed once in the skill repo's `node_modules/`. Portable installs write `.agents/skills/.xhigh_origin` so any fresh project reuses that Playwright install without downloading Chromium per project.

## Broadcast Video & Motion Stack (`neon-xhigh-media-video`)

| Tool / Package | Role | Install Hint |
|----------------|------|--------------|
| `faster-whisper` (CTranslate2) | Offline word-level speech transcription for anti-repetition `.ass` captions | `bash scripts/bootstrap.sh --media` |
| `auto-editor` | Optional automated jump-cut silence/motion trimming | `bash scripts/bootstrap.sh --media` |
| `PySceneDetect` (`scenedetect[opencv]`) | Shot boundary / scene-cut detection for B-roll and EDL snapping | `bash scripts/bootstrap.sh --media` |
| `hyperframes` (preferred) | Open-source HTML-to-video motion graphics engine | `bash scripts/bootstrap.sh --motion` |
| `remotion` (fallback #1) | React-based programmatic video composition framework | `npx create-video@latest` |
| `playwright-ffmpeg` (built-in fallback #2) | Zero-extra-install HTML/CSS/SVG keyframe renderer piped into FFmpeg H.264 | Included out-of-the-box with `--design` + `ffmpeg` |

Media Python packages install inside the isolated `<repo>/.venv` (preferring Python 3.11/3.12/3.13 for wheel compatibility on macOS Intel and Apple Silicon) so global Python is never polluted.

## Code Quality & Security Stack (`carbon-xhigh-engineer`)

| Tool | Role | Install Hint |
|------|------|--------------|
| `ruff` | Fast Python linter & formatter | `pipx install ruff` or `brew install ruff` |
| `pytest` | Python unit & integration test runner | `pipx install pytest` or project `.venv` |
| `eslint` | JavaScript / TypeScript static linting | `npm install -D eslint` (per project) |
| `tsc` | TypeScript strict typecheck | Included in project `devDependencies` |

## Open-Source MCP Server Pack (`configs/recommended-mcp.json`)

| MCP Server | Package | Purpose |
|------------|---------|---------|
| `playwright` | `@playwright/mcp@latest` | Live browser DOM inspection, clicks, screenshots, visual QA |
| `context7` | `@upstash/context7-mcp@latest` | Current docs for Next.js, Tailwind, FFmpeg, Playwright, Remotion, Hyperframes |
| `filesystem` | `@modelcontextprotocol/server-filesystem` | Scoped file read/write inside the active project directory |
| `fetch` | `@modelcontextprotocol/server-fetch` | Read-only fetch of public docs & API specifications |
| `github` | `@modelcontextprotocol/server-github` | GitHub repos/issues/PRs using `${GITHUB_PERSONAL_ACCESS_TOKEN}` env var |

Safely merge into your workspace MCP config without overwriting existing entries:

```bash
bash scripts/bootstrap.sh --plugins
```

For GitHub MCP, export `GITHUB_PERSONAL_ACCESS_TOKEN` in your shell profile — never commit tokens into JSON or Markdown files.
