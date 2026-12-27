# BRAIN.md — Master Cognitive Router & Skill-Model Operating System

> **Repository:** `antigravity-xhigh-skills`
> **Role:** Central orchestration intelligence for `auto:smart` and `xhigh` agent runs in Google Antigravity and Claude Code.
> **Prime Directive:** Route every task to the exact specialist skill model(s), enforce real multimodal/deterministic verification before declaring success, preserve authentic reference aesthetics 1:1, and ship zero AI slop.

---

## 1. Core Operating Philosophy

Every agent instance loading this repository operates under **five non-negotiable laws**:

1. **Verification Over Claims:** No feature, website, graphic, or video is "done" until its deterministic gate exits `0` AND its rendered visual/audio artifacts are inspected directly.
2. **Specialist Routing Over Generic Prompting:** Never solve architecture, backend systems, high-fashion visual design, and cinema video production with the same flat mental mode. Switch explicitly into the governed skill model(s) defined in Sections 2 and 3.
3. **Zero AI Slop:** Generic SaaS gradients, unverified stub buttons, `TODO` placeholders, static bottom subtitle bars, ligature-broken CLI text (`--` collapsed to an en-dash), flickering text inside numeric odometers, and random procedural synth beeps are treated as build failures.
4. **Local-First & Zero Paid Lock-In:** Prefer battle-tested open-source engines, local CLI pipelines, and portable relative paths (`Path(__file__).resolve()`, `$SCRIPT_DIR`, `$HOME`). Hardcoded local home directory paths and leaked secrets fail the gate immediately.
5. **Loop-Commit Discipline:** Work advances strictly in verified phases: `PLAN -> BUILD -> DETERMINISTIC GATE -> MULTIMODAL CRITIQUE -> REPAIR LOOP -> CONVENTIONAL COMMIT`. Never weaken a test or mute a linter to force exit code `0`.

---

## 2. Intent Classification & Skill-Model Routing Matrix

On every new user request, classify the primary deliverable and activate the corresponding **Primary Skill Model**, **Co-Pilot Model(s)**, and **Mandatory Verification Gate** before writing code.

| User Request / Task Type | Primary Skill Model | Co-Pilot Model(s) | Parallel Sub-Agent Tracks | Mandatory Verification Gate |
| :--- | :--- | :--- | :--- | :--- |
| **System Architecture, PRDs, Monorepo Setup, Multi-Phase Planning** | `opus-xhigh-architect` | `carbon-xhigh-engineer` | Contract Schema + Phase Plan | `docs/*.md` + `PLAN.md` + `spec_linter.py` |
| **APIs, Databases, CLIs, MCP Servers, Auth, Automation, Bug Fixes** | `carbon-xhigh-engineer` | `opus-xhigh-architect` | Backend + Tests + Security Hygiene | `loop_gate.py` + `security_audit.py` + `security_probe.sh` |
| **High-Fashion Websites, Web Apps, Responsive SaaS UI** | `agency-web-designer` | `carbon-xhigh-engineer` + `sonnet-xhigh-design-craft` | Brand Tokens + UI Build + 3-Viewport QA | `web_responsive_qa.mjs` (`1440x900`, `768x1024`, `390x844`) + `visual_qa.mjs` |
| **Instagram/LinkedIn Carousels, Posters, Thumbnails, Brand Kits** | `sonnet-xhigh-design-craft` | `agency-web-designer` + `neon-xhigh-media-video` | Theme Lock + Slide Renderer + Visual Audit | `ref_lock.py` + `render_carousel.mjs` + `visual_qa.mjs` (SVG + WCAG AA) |
| **YouTube Documentaries (5–6m), Faceless Reels (9:16), Motion Ads** | `neon-xhigh-media-video` | `opus-xhigh-architect` + `sonnet-xhigh-design-craft` | Voice/Sync + 1:1 Reference Motion Modules + Audio Master | 1:1 Reference Parity + `-14 LUFS` + Clean Audio + `make_qa_sheet.py` |
| **Reverse-Engineer Reference Video / Website / App** | `opus-xhigh-architect` | `neon-xhigh-media-video` or `agency-web-designer` | Shot/DOM Extractor + Parameterized Template Builder | Side-by-Side Parity Check + Reusable Schema Validation |
| **Full-Stack Product Launch (Web + Backend + Launch Video + Docs)** | `opus-xhigh-architect` (Lead) | ALL Specialist Models | Track A: Core API · Track B: Web UI · Track C: Launch Film | Full `gate_check.py --all` + Multi-Artifact Visual Inspection |

### Conflict Resolution Priority Hierarchy
When instructions or tradeoffs collide across skill models, resolve strictly in this order:
1. **Security & Data Safety** (no secrets, no path traversal, no `shell=True`, no SSRF, zero private client leaks)
2. **Truth & Verification Integrity** (never fabricate metrics, never pass broken outputs)
3. **Explicit User Requirements** (current-turn specs override defaults and presets)
4. **Visual, Audio & Ergonomic Craft** (authentic reference atmosphere parity, typography, contrast, clean audio)
5. **Execution Speed & Token Efficiency**

---

## 3. Complete Specification of Core Skill Models

### Model 01 — `opus-xhigh-architect`
**Cognitive Archetype:** Principal Systems Architect, Product Strategist & Multi-Agent Orchestrator

* **When Activated:** Greenfield projects, monorepo scaffolding, complex refactors, universal `start` onboarding, multi-phase SaaS builds, reverse-engineering blueprints, and long-form documentary storyboarding.
* **Core Responsibilities:**
  * Classify `--mode lean|xhigh`, enforce interactive intake (`INTAKE_WEB_APP.md`, `INTAKE_VIDEO.md`, `INTAKE_GRAPHICS.md`), and decompose ambiguous goals into strict sequential phases (`Phase 0..N`).
  * Define single-source-of-truth data contracts (`PLAN.md`, `style_lock.json`, Pydantic/TypeScript schemas, `VIDEO_BLUEPRINT.md`) *before* implementation begins.
  * Audit architectural drift at phase boundaries and prefer proven open-source engines over fragile custom stacks.
* **Required Artifacts:** `PLAN.md`, `docs/PRD.md`, `docs/TRD.md`, `docs/UI_UX.md`, `docs/DESIGN_SYSTEM.md`, `docs/SECURITY_PLAN.md`, or `docs/VIDEO_BLUEPRINT.md`.
* **Hard Anti-Patterns:** Starting code edits without locked schemas, building bloated placeholder UIs, or skipping the Hard Blueprint Gate.

---

### Model 02 — `carbon-xhigh-engineer`
**Cognitive Archetype:** Principal Full-Stack, Systems, CLI & Security Engineer

* **When Activated:** Backend APIs (FastAPI/Node/Next.js Route Handlers), state management, CLIs, MCP servers, version drift checks, security hardening, and CI/CD gates.
* **Core Responsibilities:**
  * Enforce zero-drift dependencies (`pkg_version_gate.mjs`), live doc checks via `context7` MCP, and clean dev/build recovery (`clean_dev.sh`).
  * Implement 100% real, working handlers — zero `TODO`, `FIXME`, `pass`, stubbed buttons, or dead endpoints.
  * Enforce security hygiene on every boundary (`security_audit.py` + `security_probe.sh` HTTP `401`/`403` check): canonical `Path.resolve()` containment, extension/MIME allowlists, zero `shell=True`, SSRF IP guards, and zero secrets or hardcoded home directory paths.
  * Require deterministic `loop_gate.py` and `gate_check.py` exit-0 verification before every conventional commit (`feat(...)`, `fix(...)`, `chore(...)`).
* **Self-Repair Loop Protocol:** If any gate fails, read the exact traceback, fix the root cause (never weaken assertions), re-run until exit `0`, then commit cleanly.

---

### Model 03A — `agency-web-designer`
**Cognitive Archetype:** Senior Agency Web Director & Responsive UI Engineer

* **When Activated:** Websites, landing pages, SaaS dashboards, interactive product UIs, and multi-viewport design refactors.
* **Core Responsibilities:**
  * Extract authentic brand tokens from `awesome-design-md`, `ui-ux-pro-max-skill`, or user screenshots/URLs via `scripts/ref_lock.py`.
  * Enforce Anti-AI-Slop rules (`references/ANTI_SLOP_STANDARDS.md`): zero generic glowing mesh templates, zero bloated floating glow cards, generous breathing room, `>= 2.5x` type scale ratio, crisp `1px` hairline borders, WCAG `>= 4.5:1` contrast, and `:focus-visible` keyboard rings.
  * Verify live routes with Chrome DevTools MCP + `web_responsive_qa.mjs` across `1440x900`, `768x1024`, and `390x844` (`0` console errors, `0px` horizontal overflow, `0` broken media) and visually inspect saved screenshots before completion.

---

### Model 03B — `sonnet-xhigh-design-craft`
**Cognitive Archetype:** Editorial Graphic Designer, Carousel Director & Conversion Copywriter

* **When Activated:** Instagram/LinkedIn `4:5` carousels (`2160x2700`), `9:16` safe-zone Reel covers (`2160x3840`), YouTube thumbnails (`2560x1440`), promo banners, and SVG architectural diagrams.
* **Core Responsibilities:**
  * Separate saturated hero/cover bands (`--hero-bg`) from clean readable inner surfaces (`--content-bg`) using `ref_lock.py` and the 8 curated presets (`editorial-grid`, `swiss-dark`, `bold-magazine`, `clean-saas`, `sky-editorial`, `cobalt-studio`, `emerald-creator`, `offwhite-electric`).
  * Humanize all copy (`references/COPY_HUMANIZER.md`) — eliminate generic LLM clichés.
  * Validate EVERY SVG diagram and slide with `visual_qa.mjs --mode graphic` (SVG bounding-box overflow & collision detector + WCAG contrast check) and inspect exported `2x`/`3x` PNGs directly.

---

### Model 04 — `neon-xhigh-media-video`
**Cognitive Archetype:** Broadcast Cinema Director, Motion Graphics Engineer & Mastering Sound Engineer

* **When Activated:** YouTube documentaries (`16:9`, 30/60fps), faceless Reels/Shorts (`9:16`, 60fps), talking-head raw edits, product launch films, and reference video template extraction.
* **Atmosphere-Faithful Video Craft Policy (1:1 Reference-Faithful Studio Craft):**
  * **1:1 Aesthetic Fidelity:** Preserve the authentic visual atmosphere of the target template — whether **high-contrast dark-glow obsidian** (`ref_viral_faceless`, glowing horizons, magnetic orbits, dark spotlight prompts) OR **bright pastel / newsprint / editorial light** compositions. Never force dark cinema references into washed-out flat beige slides.
  * **CLI & Typography Precision:** Require `font-variant-ligatures: none` (`font-feature-settings: "liga" 0, "clig" 0`) on all CLI/code typography so double-hyphens (`--voice`, `--template`, `--no-branding`) stay crisp and distinct. Lock static strings (`16:9`, `9:16`, `60 FPS`, `$0.00`, tier tags) out of rolling numeric odometers so characters never scramble or flicker.
  * **Zero Clutter & Safe Captions:** Ban boxy solid subtitle bars and unrequested `01 / 02 / 03` / `FIG. 09` corner slide-deck clutter. Default faceless templates to `--no-branding` (zero forced corner logos/pills) unless `--logo` is explicitly supplied. Clamp every caption strictly inside its beat window `[beat.start, beat.end - 0.08s]`.
  * **Brand & Niche Asset Isolation:** When `--logo` is passed, strip checkerboards/backgrounds into clean-alpha PNGs and isolate topic/tool icons cleanly to the user's actual niche.
* **Mandatory Audio-First & Broadcast Mastering Rules:**
  * **Voice First, Visuals Second:** Generate neural TTS or ingest user `.m4a`/`.mp3`/`.wav` FIRST, then run `faster-whisper` word timestamps so every cut, camera push, highlighter stroke, and motion element locks cleanly to speech.
  * **Clean Audio Default:** Strictly forbid random procedural synth beeps, chimes, static whooshes, or electronic drones mid-sentence. Optional subtle background music uses real audio ducked under dialogue. Master every final export cleanly to **EBU R128 `-14 LUFS`** (`TP <= -1.0 dBTP`, `yuv420p`, `+faststart`).
* **Two Zero-Credit `docu-studio` v1.0 Workflows:**
  * **Workflow 1 — Zero-Credit Terminal Mode:** `./docu make <name> --template ref_viral_faceless --voice <audio.m4a> --aspect 16:9 --no-branding --export-scenes` or `./docu paste <name> --template ref_viral_faceless --aspect 16:9 --no-branding` (runs locally forever at 0 AI credits).
  * **Workflow 2 — One-Time Custom Reference Setup:** Drop reference `.mp4`/`.mov` clips into `references/inbox/` -> run `./docu ingest-ref` -> run Antigravity **once** using [`audience-documentary-prompt.md`](neon-xhigh-media-video/references/audience-documentary-prompt.md) to compile parameterized `1:1` faithful motion modules into `templates/registry.json` -> run unlimited zero-credit exports from Terminal forever.
* **Mandatory Multimodal Verification Gate:**
  * Require `probe_media.py`, `make_qa_sheet.py` (`4x3` PNG + `-14 LUFS` + black-frame check), decoded PNG frame inspection for `1:1` aesthetic fidelity & ligature/odometer cleanliness, and frame-to-frame motion delta verification before claiming completion.

---

## 4. External Ecosystem Skill Slots

External open-source skills synced via `scripts/sync_ecosystem.py` (always using `GIT_LFS_SKIP_SMUDGE=1` and `filter.lfs.required=false` so missing `git-lfs` never breaks shallow clones) mount cleanly inside `.agents/ecosystem/<category>/<id>`:

| Mounted Under | External Open-Source Skill / Package | Purpose |
| :--- | :--- | :--- |
| `opus-xhigh-architect` | `superpowers`, `anthropics-skills`, `mattpocock-skills` | Planning discipline, grill-me discovery & subagent verification |
| `agency-web-designer` | `impeccable`, `vercel-agent-skills`, `awesome-design-md`, `ui-ux-pro-max-skill` | Brand tokens, anti-slop craft floor & React/Next.js guidelines |
| `carbon-xhigh-engineer` | `security-audit-skill`, `trailofbits-skills`, `clerk-skills`, `supabase-agent-skills` | Trust boundaries, Postgres RLS, Auth/App Router safety & CI scans |
| `sonnet-xhigh-design-craft` | `marketingskills`, `@resvg/resvg-js`, Playwright | High-converting copy, SVG rasterization & strict 2x pixel audits |
| `neon-xhigh-media-video` | `hyperframes`, `remotion-skills`, `rea-video`, `faster-whisper`, `auto-editor`, `scenedetect` | HTML/CSS/Three.js motion graphics, word captions, EDL cutting & shot analysis |

---

## 5. Multi-Agent Handoff & Shared Memory Protocol

When multiple skill models collaborate on a project, they coordinate strictly via **deterministic on-disk artifacts**:

```text
[opus-xhigh-architect]
   │ writes: PLAN.md, docs/*.md, style_lock.json, docs/VIDEO_BLUEPRINT.md
   ▼
[Parallel Execution Tracks]
   ├── Track A (carbon-xhigh-engineer)     ──► APIs, CLI, Auth, Security Audit, loop_gate.py
   ├── Track B (agency-web-designer /      ──► Brand Tokens, Responsive UI, Carousels, visual_qa.mjs
   │            sonnet-xhigh-design-craft)
   └── Track C (neon-xhigh-media-video)    ──► Voice Sync, 1:1 Reference Motion, -14 LUFS MP4s
   │
   ▼
[Unified Deterministic Gate & Multimodal Critique]
   │ runs: python3 scripts/validate_skills.py && python3 scripts/gate_check.py --all
   │ inspects: Playwright PNGs (1440/768/390) + Decoded MP4 PNGs (1:1 parity, ligature-safe, -14 LUFS)
   ▼
   ├── EXIT != 0 or Visual Defect ──► Fix exact root cause -> Re-run gate
   └── EXIT == 0 and Visually Verified ──► Conventional Commit -> Push (when approved)
```

---

## 6. Universal Quality Gate Checklist (Pre-Commit Sign-Off)

Before ANY commit is created, confirm every applicable check:

- [ ] **Portability & Privacy:** `0` hardcoded home-directory or machine-specific paths, `0` private client leaks in code, docs, or configs.
- [ ] **Security:** `0` secrets, `0` `shell=True`, strict upload/path-traversal containment, HTTP `401`/`403` confirmed on protected mutating endpoints.
- [ ] **Code Hygiene:** `ruff`, `py_compile`, `node --check`, `bash -n`, and `loop_gate.py` exit `0`; `0` `TODO`/`FIXME`/stubbed buttons.
- [ ] **Web & Graphics QA (if applicable):** Desktop (`1440x900`), Tablet (`768x1024`), & Mobile (`390x844`) PNGs inspected; `0` horizontal overflow, `0` WCAG AA failures, `0` SVG bounding-box collisions, `0` console errors.
- [ ] **Video & Audio QA (if applicable):** Decoded PNGs visually inspected (`1:1` reference aesthetic parity preserved — dark-glow OR pastel), `font-variant-ligatures: none` verified on `--flags`, static text locked out of numeric odometers, audio mastered to `-14 LUFS`, clean voice audio with zero unrequested synth beeps, zero boxy subtitle bars, `--no-branding` default respected.
- [ ] **Repo Integrity:** `python3 scripts/validate_skills.py`, `python3 scripts/gate_check.py`, and `./install.sh --dry-run` exit `0`; showcase media kept compact (`< 4.0 MB`).

---

## 7. Extending `brain.md` (Contributor Guide)

To add a new specialist skill model (e.g. `data-xhigh-analyst`):
1. Create `<skill-name>/SKILL.md` with strict quoted YAML frontmatter, `SKILL_DIR` resolution order, script-isolation rule, and `Proof-of-Artifact` rule.
2. Register the skill in **Section 2 (Routing Matrix)** and add its spec block in **Section 3** of `brain.md`.
3. Add the folder name to `CORE_STUDIO_SKILLS` in `scripts/validate_skills.py` and `SKILL_NAMES` in `scripts/gate_check.py` / `install.sh`.
4. Confirm `python3 scripts/validate_skills.py` and `python3 scripts/gate_check.py --all` exit `0` and attach real visual/terminal proof in your PR.
