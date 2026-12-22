# antigravity-xhigh-skills — v3.2 Production Studio Edition

**Zero-paid-API, 100% open-source executable Agent Skills engine with Universal Reference Locking (`--ref` / `--template`) and Creator Signature Themes.** Designed so fast/free models (`auto:smart`) consistently ship cohesive, frontier-grade work matching **Claude Opus 5.5, Gemini 4 Carbon, Claude Sonnet 5.5, and Gemini 4 Neon** across:

1. **Production Code & Full-Stack Architecture** (`opus-xhigh-architect` + `carbon-xhigh-engineer`)
2. **High-Craft Websites & UI/UX** (`sonnet-xhigh-design-craft` — 8 preset kits + custom `--ref` lock)
3. **Agency-Grade Carousels, Covers & Thumbnails** (4:5 IG carousels, 9:16 safe-zone Reel covers, YouTube thumbnails, SVG diagrams with strict bounding-box & WCAG contrast QA)
4. **Broadcast-Grade AI Video Editing & Motion Studio** (`neon-xhigh-media-video` — dead-air removal, `--style-lock` synced captions & motion scenes, `-14 LUFS`, strict 4×3 visual/audio QA)

---

## Universal Reference Lock (`--ref` / `--template`) & Smart Surface Separation

Lock ONE visual DNA across **every carousel slide, website, thumbnail, Reel cover, caption file, and motion video**:

```bash
# Option A: Use one of 8 built-in presets (including 4 v3.2 Creator Signature Themes)
python3 scripts/ref_lock.py --template sky-editorial --out style_lock.json --emit-css design_tokens.css

# Option B: Extract palette, hero/content split & WCAG-safe tokens from ANY image, HTML, CSS, URL, or repo
python3 scripts/ref_lock.py --ref reference_cover.png --out style_lock.json --emit-css design_tokens.css
python3 scripts/ref_lock.py --ref https://example.com --out style_lock.json --emit-css design_tokens.css

# Propagate across ALL 4 skills:
node sonnet-xhigh-design-craft/scripts/render_carousel.mjs --deck deck.json --ref style_lock.json --out-dir exports/carousel
node sonnet-xhigh-design-craft/scripts/render_graphic.mjs --preset yt-thumb --ref style_lock.json --html thumb.html --out exports/thumb.png
python3 neon-xhigh-media-video/scripts/transcribe_captions.py raw.mp4 --out-dir build --aspect 9:16 --style-lock style_lock.json
node neon-xhigh-media-video/scripts/motion_render.mjs --scenes scenes.json --style-lock style_lock.json --out exports/motion.mp4
python3 opus-xhigh-architect/scripts/task_router.py --task "edit raw video and make IG carousel" --ref style_lock.json
```

> **Smart Hero/Content Surface Separation + WCAG Guard (v3.2):** Extracting colors from saturated magazine covers (e.g. Sky Blue `#54A8E8`, Cobalt `#0E46C7`, Emerald `#159A7D`) maps the saturated color strictly to `--hero-bg` / `--masthead-pill-bg` while keeping `--content-bg` / `--bg-canvas` on crisp neutral surfaces (`#F7F9FC`, `#F6F4EE`, `#F5F8F7`) so inner slides and comparison tables are never flooded in flat saturated color. Any low-contrast accent (e.g., `#F4C430` on `#FAF9F6`) sets `raw_accent_text_allowed: false` and derives WCAG-safe `--accent-text-safe`.

### Curated Preset Library (8 Studio Kits)

| Preset | Hero / Accent | Inner Surface | Two-Color Emphasis | Best For |
|--------|---------------|---------------|--------------------|----------|
| `sky-editorial` *(v3.2)* | `#54A8E8` (`#1565D8` masthead plate) | `#F7F9FC` / `#FFFFFF` | `#1565D8` | Creator playbooks, AI workflows |
| `cobalt-studio` *(v3.2)* | `#0E46C7` + white Anton masthead | `#F6F4EE` cream / `#FFFFFF` | `#0E46C7` | Agency decks, tech breakdowns |
| `emerald-creator` *(v3.2)* | `#159A7D` + white Anton masthead | `#F5F8F7` / `#FFFFFF` | `#0D7A63` | Growth frameworks, systems |
| `offwhite-electric` *(v3.2)* | `#1463FF` masthead on `#F2F1EC` | `#FFFFFF` + `#111113` blocks | `#1463FF` | Editorial carousels, minimal explainers |
| `editorial-grid` | `#F4C430` golden pill | `#FAF9F6` warm grid paper | `#8E6D08` | Guides, SaaS case studies |
| `swiss-dark` | `#E5FF47` acid-lime | `#0A0A0C` obsidian matte | `#E5FF47` | AI studios, devtools, reels |
| `bold-magazine` | `#C73000` crimson signal | `#FFFFFF` / `#0B0B0C` | `#C73000` | Manifestos, press layouts |
| `clean-saas` | `#1D4ED8` royal blue | `#FFFFFF` / `#F4F5F7` | `#1D4ED8` | Product landing pages |

Every `v3.2` Creator Signature preset ships `--font-masthead` (`Anton` / `Oswald`), `--font-headline` (`Plus Jakarta Sans` / `Inter` with `<span class="accent-word">`), `.floating-badge` cards, Slide 01 cover (`carousel_slide.html`), and clean inner content slide (`carousel_inner_slide.html`) — working cleanly without portrait photos.

---

## 1-Command Install

### Install into any new project (recommended)

```bash
git clone https://github.com/shadullahpfp/antigravity-xhigh-skills.git
bash antigravity-xhigh-skills/install.sh --project /path/to/your-project
```

What this sets up inside `your-project/.agents/skills/`:
- All 4 skills (`opus-xhigh-architect`, `carbon-xhigh-engineer`, `sonnet-xhigh-design-craft`, `neon-xhigh-media-video`)
- `scripts/` and `configs/`
- `.xhigh_origin` pointer so fresh projects **automatically reuse** pre-installed Playwright & Python `.venv` without re-downloading Chromium or wheels per project
- `XHIGH_ORCHESTRATOR.md` master routing sheet teaching `auto:smart` how to chain all 4 skills and enforce Proof-of-Artifact rules

### Global install (optional)

```bash
bash antigravity-xhigh-skills/install.sh --global
```

Symlinks all 4 skills into `~/.gemini/config/skills/` and writes `.xhigh_origin` + `XHIGH_ORCHESTRATOR.md`.

---

## Open-Source Stack & MCP Setup

See [`configs/OPEN_SOURCE_STACK.md`](configs/OPEN_SOURCE_STACK.md) for the complete license & dependency map.

```bash
# 1. Inspect your environment & get exact one-line install commands
python3 scripts/check_setup.py --fix-hints

# 2. Install Playwright + Chromium once (shared across all projects via .xhigh_origin)
bash scripts/bootstrap.sh --design

# 3. Install isolated Video Studio Python .venv (faster-whisper, auto-editor, scenedetect[opencv])
bash scripts/bootstrap.sh --media

# 4. Verify optional Hyperframes / Remotion motion engines (+ built-in playwright-ffmpeg fallback)
bash scripts/bootstrap.sh --motion

# 5. Safely merge open-source MCP servers (Playwright, Context7, Filesystem, Fetch, GitHub)
bash scripts/bootstrap.sh --plugins
```

To enable the GitHub MCP server, export `GITHUB_PERSONAL_ACCESS_TOKEN` in your shell profile — **zero secrets are ever hardcoded**.

---

## Verify Everything (Real E2E Gatekeeper)

```bash
python3 scripts/gate_check.py --phase 1                        # Root engine, MCP pack, installer, syntax
python3 scripts/gate_check.py --skill opus-xhigh-architect     # Single skill validation + --help + anti-stub
python3 scripts/gate_check.py --all                            # Full E2E code, design, carousel, video, motion & portability suite
```

---

## The 4 Studio Toolchains

| Skill | Mode | Key Executables | Proof Gate |
|-------|------|-----------------|------------|
| `opus-xhigh-architect` | Opus 5.5 Mode | `repo_mapper.py`, `spec_linter.py`, `task_router.py` | `spec_linter.py PLAN.md` exit `0` |
| `carbon-xhigh-engineer` | Gemini 4 Carbon Mode | `security_audit.py`, `loop_gate.py`, `api_smoke.py` | `security_audit.py` + `loop_gate.py` exit `0` |
| `sonnet-xhigh-design-craft` | Sonnet 5.5 Mode | `render_graphic.mjs`, `render_carousel.mjs`, `visual_qa.mjs` | PNG > 20KB, exact 2x px, 0 overflow, 0 broken images |
| `neon-xhigh-media-video` | Gemini 4 Neon Mode | `probe_media.py`, `transcribe_captions.py`, `smart_cut_edl.py`, `auto_edit.py`, `motion_render.mjs`, `make_qa_sheet.py` | `yuv420p`, non-silent audio (`> -60 dB`), `<35%` black frames, 4×3 QA sheet > 20KB |

### Non-Negotiable Anti-Cheat Rules Built into Every `SKILL.md`
1. **Mandatory `SKILL_DIR` Resolution**: `.agents/skills/<name>` → `~/.gemini/config/skills/<name>` → `./<name>`. Skill scripts are never duplicated or stubbed into a user's project root.
2. **Proof-of-Artifact Rule**: Agents may never report "done" without printing real terminal proof (`ls -lh`, PNG dimensions, `ffprobe` streams, `make_qa_sheet.py` exit `0`, or `loop_gate.py` exit `0`).

---

## Copy-Paste Prompts for `auto:smart`

### 1. High-Grade Website (Preset or Custom Reference)
> Run `ref_lock.py --template editorial-grid --out style_lock.json --emit-css design_tokens.css` (or `--ref <url|image>`). Use `opus-xhigh-architect` and `sonnet-xhigh-design-craft`: create and lint `PLAN.md` (`spec_linter.py` exit 0), build a responsive landing page for **[YOUR PRODUCT]** consuming `design_tokens.css`, run `visual_qa.mjs --mode web --html index.html --out-dir qa-output` (checking overflow, SVG text collisions, and WCAG contrast >= 4.5:1), and loop until exit 0. Print `ls -lh qa-output/*.png` and the final `[PASS]` summary.

### 2. Multi-Slide Carousel Pack (4:5 IG + Cover)
> Run `ref_lock.py --template sky-editorial --out style_lock.json --emit-css design_tokens.css` (or `--template cobalt-studio|emerald-creator|offwhite-electric|editorial-grid|swiss-dark` or `--ref reference.png`). Inspect any reference image directly, author a 7-slide `deck.json` using Slide 01 cover + clean inner content slides, render at 2x PNG via `render_carousel.mjs --deck deck.json --ref style_lock.json --out-dir exports/carousel --preset ig-portrait`, plus a 9:16 safe-zone Reel cover via `render_graphic.mjs --preset ig-reel --ref style_lock.json`. Pass `visual_qa.mjs --mode graphic` with `svg=0`, `wcag=0`, `coll=0`.

### 3. Raw-Footage AI Video Editor (Style-Locked Captions)
> Run `ref_lock.py --template swiss-dark --out style_lock.json`. Use `neon-xhigh-media-video` to edit `raw.mp4` into a 9:16 Reel (`exports/reel_final.mp4`): `probe_media.py` → `transcribe_captions.py --aspect 9:16 --style-lock style_lock.json` → `smart_cut_edl.py` → `auto_edit.py` (`-14 LUFS`, `yuv420p`, `crf 17`, `+faststart`) → `make_qa_sheet.py`. Print `probe_media.py --json` and `[PASS]` QA output.

### 4. Faceless Motion / Explainer Video (Style-Locked Scenes)
> Use `sonnet-xhigh-design-craft` and `neon-xhigh-media-video`. Lock style via `ref_lock.py --template editorial-grid --out style_lock.json` (or `--ref <image>`), write a 5-scene `scenes.json` (omit per-scene `theme` so `style_lock.json` drives every frame), render via `motion_render.mjs --scenes scenes.json --style-lock style_lock.json --aspect 9:16 --out exports/explainer.mp4`, and verify with `probe_media.py --json` + `make_qa_sheet.py`.

### 5. Full-Stack App (Code + Security + CI Loop)
> Use `opus-xhigh-architect` and `carbon-xhigh-engineer`. Map this repo (`repo_mapper.py`), write and lint `PLAN.md` (`spec_linter.py` exit 0), implement **[FEATURE]**, verify the running server with `api_smoke.py`, and loop `security_audit.py .` + `loop_gate.py .` until both exit `0` with zero HIGH/CRITICAL findings.

---

## Repository Structure

```text
antigravity-xhigh-skills/
├── configs/
│   ├── recommended-mcp.json          # Playwright, Context7, Filesystem, Fetch, GitHub MCP pack
│   └── OPEN_SOURCE_STACK.md          # Complete zero-API open-source tool matrix
├── scripts/
│   ├── check_setup.py                # Environment, FFmpeg filter, Playwright, venv & MCP doctor
│   ├── bootstrap.sh                  # Idempotent installer (--design, --media, --motion, --plugins, --all)
│   └── gate_check.py                 # Strict validator & full E2E stress suite (--phase, --skill, --all)
├── install.sh                        # Portable --project / --global installer + .xhigh_origin + router
├── package.json                      # Local shared Playwright manifest
├── opus-xhigh-architect/             # Deep planning, repo mapping, spec linter & task router
├── carbon-xhigh-engineer/            # Security scanner, CI loop gate & HTTP API smoke verifier
├── sonnet-xhigh-design-craft/        # Design tokens, 4 studio HTML templates, 2x graphic/carousel/QA tools
└── neon-xhigh-media-video/           # Probe, Whisper captions, smart-cut EDL, auto-edit, motion & 4x3 QA
```

## License

MIT
