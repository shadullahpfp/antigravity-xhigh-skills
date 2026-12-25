# antigravity-xhigh-skills — v4.0 Model-Adaptive 5-Pillar Studio

**Zero-paid-API, 100% open-source executable Agent Skills engine with Model-Adaptive Execution (`lean` vs `xhigh`), 5 Core Studio Pillars, Lazy-Loaded 25-Tool Ecosystem Integration, Universal `start` Entry, Deep Blueprint Locking, and 8 Visual Presets.**

Built so both **fast/free models** (`lean` mode) and **frontier models** (`xhigh` mode) reliably ship production apps, agency websites, 4:5 carousels, and mastered 9:16 / 16:9 videos:

1. **`opus-xhigh-architect`** — Universal `start` entry brain, `--mode lean|xhigh` router, deep interactive discovery (`INTAKE_WEB_APP.md`, `INTAKE_VIDEO.md`, `INTAKE_GRAPHICS.md`), complete `docs/` blueprints, and `spec_linter.py`
2. **`agency-web-designer`** — Dedicated web UI/UX pillar: `awesome-design-md` / `uipro` / `ref_lock.py` brand token extraction, Anti-AI-Slop rules (`impeccable` + `vercel-labs`), Copy Humanizer, and 3-viewport browser QA (`1440x900`, `768x1024`, `390x844`)
3. **`carbon-xhigh-engineer`** — Live npm major-drift checks (`pkg_version_gate.mjs`), stale port/cache recovery (`clean_dev.sh`), pre-deploy auth probes (`security_probe.sh`), static security audits, and CI loops (`loop_gate.py`)
4. **`sonnet-xhigh-design-craft`** — Agency-grade 4:5 IG carousels, 9:16 safe-zone Reel covers, YouTube thumbnails, SVG diagrams, Human Copy rules, and 8 visual preset kits with strict SVG/WCAG pixel audits
5. **`neon-xhigh-media-video`** — 4 explicit video modes (`raw-edit`, `faceless-reel`, `product-launch-reel`, `youtube-longform`), dead-air EDL cutting, offline `faster-whisper` anti-repetition word captions, Hyperframes/Remotion/Playwright-FFmpeg motion scenes, `-14 LUFS`, and 4×3 visual/audio QA

---

## 1-Command Quickstart (`--mode lean` or `--mode xhigh`)

```bash
git clone https://github.com/shadullahpfp/antigravity-xhigh-skills.git

# Fast / free models: strictly 2 MCPs (context7 + chrome-devtools), 1 pillar at a time, 2-3 file edits, lean ecosystem (7 core repos)
./antigravity-xhigh-skills/install.sh --mode lean --target /path/to/your-project

# Frontier models: full MCP stack + parallel pillar checks + all 25 ecosystem tools
./antigravity-xhigh-skills/install.sh --mode xhigh --target /path/to/your-project

# Preview without touching files, MCP config, or cloning ecosystem repos
./antigravity-xhigh-skills/install.sh --mode lean --dry-run
```

Then open your project in **Antigravity** or **Claude Code** and type **`start`** (or paste [`START_PROMPT.md`](START_PROMPT.md)):
1. Pick a Studio Track (**Web App / Website**, **Video Studio**, **Carousels / Graphics**, or **Combined Campaign**).
2. Complete the guided intake interview; `ref_lock.py` locks colors/fonts into `style_lock.json`.
3. Review the generated `docs/*.md` blueprints (`PRD.md`, `TRD.md`, `UI_UX.md`, `DESIGN_SYSTEM.md`, `SECURITY_PLAN.md`, or `VIDEO_BLUEPRINT.md` + `edl.json`) and reply **`build`** or **`render`**.

---

## 25-Tool Open-Source Ecosystem (`configs/ecosystem_25_registry.json`)

To keep context bloat near zero on `lean` models, external open-source skills stay outside root `SKILL.md` prompts inside `.agents/ecosystem/<category>/<id>` and are lazy-loaded only during their matching phase:

```bash
python3 scripts/sync_ecosystem.py --mode lean                  # 7 lightweight core-lean repos (superpowers, impeccable, vercel-agent-skills, awesome-design-md, security-audit-skill, marketingskills, hyperframes)
python3 scripts/sync_ecosystem.py --mode full                  # All 25 curated tools across vibe-coding, ui-design, security, marketing & video-editing
python3 scripts/sync_ecosystem.py --category ui-design --verify
```

Automatically repairs broken upstream YAML frontmatter colons (`validate_skills.py --fix`) on cloned skills so Antigravity loads cleanly.

---

## Model-Adaptive Guardrails & Verification Tools

| Tool | Purpose | Command |
|---|---|---|
| `validate_skills.py` | Strictly checks all 5 `SKILL.md` YAML frontmatter entries, token budgets (`<= 1800`), and rules | `python3 scripts/validate_skills.py [--fix]` |
| `mcp_doctor.py` | Symlink-safe `~/.gemini/antigravity/mcp_config.json` configurator with timestamped `.bak` & Serena headless guard (`web_dashboard_open_on_launch: false`) | `python3 scripts/mcp_doctor.py --mode lean --dry-run` |
| `pkg_version_gate.mjs` | Checks live `npm` major versions for `next`, `react`, `tailwindcss`, `@clerk/nextjs`, `@supabase/supabase-js` before coding | `node scripts/pkg_version_gate.mjs next @clerk/nextjs` |
| `clean_dev.sh` | Frees stale listeners on `3000`/`3001`, wipes stale `.next` caches before `dev`, prevents `routes-manifest.json ENOENT` | `bash scripts/clean_dev.sh --dir . --ports 3000,3001` |
| `security_probe.sh` | Sends unauthenticated `POST` to protected routes and passes ONLY if HTTP `401`/`403` is returned | `bash scripts/security_probe.sh http://127.0.0.1:3000/api/projects` |
| `web_responsive_qa.mjs` | Audits `1440x900`, `768x1024`, and `390x844` for console errors, horizontal overflow, broken images & `h1` visibility | `node agency-web-designer/scripts/web_responsive_qa.mjs --url http://127.0.0.1:3000` |

---

## Universal Reference Lock (`--ref` / `--template`) & 8 Curated Presets

```bash
python3 scripts/ref_lock.py --template sky-editorial --out style_lock.json --emit-css design_tokens.css
python3 scripts/ref_lock.py --ref reference_cover.png --out style_lock.json --emit-css design_tokens.css
```

> **Smart Hero/Content Separation:** Extracting from saturated covers (e.g. Sky Blue `#54A8E8` or Cobalt `#0E46C7`) locks the vibrant color to `--hero-bg` / `--masthead-pill-bg` while keeping `--content-bg` clean (`#F7F9FC` / `#F6F4EE` / `#F5F8F7`), so body tables stay legible and WCAG AA compliant.

| Preset | Hero / Accent | Inner Surface | Two-Color Emphasis | Best For |
|---|---|---|---|---|
| `sky-editorial` | `#54A8E8` (`#1565D8` masthead plate) | `#F7F9FC` / `#FFFFFF` | `#1565D8` | Creator playbooks, AI workflows |
| `cobalt-studio` | `#0E46C7` + white Anton masthead | `#F6F4EE` cream / `#FFFFFF` | `#0E46C7` | Agency decks, tech breakdowns |
| `emerald-creator` | `#159A7D` + white Anton masthead | `#F5F8F7` / `#FFFFFF` | `#0D7A63` | Growth frameworks, systems |
| `offwhite-electric` | `#1463FF` masthead on `#F2F1EC` | `#FFFFFF` + `#111113` blocks | `#1463FF` | Minimal explainers, creator carousels |
| `editorial-grid` | `#F4C430` golden pill | `#FAF9F6` warm grid paper | `#8E6D08` | Guides, SaaS case studies |
| `swiss-dark` | `#E5FF47` acid-lime | `#0A0A0C` obsidian matte | `#E5FF47` | AI studios, devtools, reels |
| `bold-magazine` | `#C73000` crimson signal | `#FFFFFF` / `#0B0B0C` | `#C73000` | Manifestos, press layouts |
| `clean-saas` | `#1D4ED8` royal blue | `#FFFFFF` / `#F4F5F7` | `#1D4ED8` | Product landing pages |

---

## Repository Structure

```text
antigravity-xhigh-skills/
├── START_PROMPT.md                    # Universal 1-paste kickoff prompt (or type 'start')
├── install.sh                         # --mode lean|xhigh --ecosystem lean|full|none [--target] [--dry-run]
├── configs/
│   ├── ecosystem_25_registry.json     # Verified 25-tool open-source registry across 5 pillars
│   ├── profiles/                      # lean.json (2 MCPs, 1 pillar, 2-strike) & xhigh.json
│   ├── recommended-mcp.json           # Open-source MCP server pack
│   ├── style_lock.schema.json         # Universal style & smart-surface schema
│   └── OPEN_SOURCE_STACK.md           # Tooling & license reference
├── scripts/
│   ├── sync_ecosystem.py              # Model-adaptive shallow ecosystem syncer + YAML auto-fix
│   ├── validate_skills.py             # Strict YAML frontmatter + token budget linter (--fix)
│   ├── mcp_doctor.py                  # Symlink-safe MCP & Serena headless configurator
│   ├── pkg_version_gate.mjs           # Live npm major-version drift gatekeeper
│   ├── clean_dev.sh                   # Stale port & .next cache cleaner + dev launcher
│   ├── security_probe.sh              # Unauthenticated route HTTP 401/403 probe
│   ├── ref_lock.py                    # Universal Reference Lock + Smart Surface Separation
│   ├── check_setup.py / bootstrap.sh  # Environment doctor & idempotent setup
│   └── gate_check.py                  # Strict end-to-end QA suite (--all)
├── opus-xhigh-architect/              # Universal intake (INTAKE_WEB_APP/VIDEO/GRAPHICS) & router
├── agency-web-designer/               # Brand tokens (awesome-design-md/uipro), anti-slop & 3-viewport web QA
├── carbon-xhigh-engineer/             # Zero-drift engineering, security audit & CI loops
├── sonnet-xhigh-design-craft/         # 8 presets, 2x carousels, covers, thumbnails & graphic QA
└── neon-xhigh-media-video/            # 4 video modes, Whisper captions, EDL cut, motion & 4x3 QA
```

## License

MIT
