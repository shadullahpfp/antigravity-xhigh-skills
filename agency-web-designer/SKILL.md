---
name: agency-web-designer
description: "Senior agency web designer skill with awesome-design-md/uipro brand token extraction, Anti-AI-Slop standards (impeccable + vercel-labs), multi-viewport responsiveness (1440/768/390), and Playwright/Chrome DevTools QA self-healing loops."
---

# Agency Web Designer (v4.0 Dedicated Web Craft Pillar)

Build editorial websites and product web apps backed by verified brand tokens, disciplined visual hierarchy, and automated multi-viewport browser QA.

## Mandatory `SKILL_DIR` Resolution

Resolve `SKILL_DIR` in this exact order before running any script:

```bash
SKILL_DIR=""
if [ -d ".agents/skills/agency-web-designer" ]; then
    SKILL_DIR=".agents/skills/agency-web-designer"
elif [ -d "$HOME/.gemini/config/skills/agency-web-designer" ]; then
    SKILL_DIR="$HOME/.gemini/config/skills/agency-web-designer"
elif [ -d "./agency-web-designer" ]; then
    SKILL_DIR="./agency-web-designer"
fi
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: agency-web-designer not found in .agents/skills/, ~/.gemini/config/skills/, or ./" >&2
    exit 1
fi
```

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts (`web_responsive_qa.mjs`, `ref_lock.py`, etc.) inside a user project root. Always invoke them from `$SKILL_DIR/scripts/` or `$SKILL_DIR/../scripts/`.

## 4-Phase Agency Web Designer Pipeline

### Phase 0 — Discovery & Reference Lock
Read locked `docs/PRD.md`, `docs/UI_UX.md`, and `docs/DESIGN_SYSTEM.md` (or run the structured interview via `opus-xhigh-architect/references/INTAKE_WEB_APP.md` first). Never guess brand palette or page structure without a locked reference.

### Phase 1 — Brand Token & Reference Extraction
Read `$SKILL_DIR/references/BRAND_TOKEN_WORKFLOW.md`.
- Extract real brand tokens from `.agents/references/awesome-design-md/` (Stripe, Linear, Notion, Vercel, Threads, X) or extract from a screenshot/URL via:
  ```bash
  python3 "$SKILL_DIR/../scripts/ref_lock.py" --ref "<image|url|html>" --out style_lock.json --emit-css design_tokens.css
  ```
- Query `uipro` (`ui-ux-pro-max-skill`) heuristics when installed; lock `--bg-canvas`, `--bg-surface`, `--ink-primary`, `--ink-muted`, `--accent`, `--border-hairline`, display/body/mono fonts, 8px spacing scale, and WCAG `>= 4.5:1` contrast.

### Phase 2 — Anti-AI-Slop Web Build Rules
Read `$SKILL_DIR/references/ANTI_SLOP_STANDARDS.md` before editing UI code:
- Strictly ban purple/indigo-pink AI mesh gradients, glow blobs, generic 3-circle SaaS cards, `"Lorem ipsum"`, and cliché AI headlines.
- Enforce crisp `1px` hairline borders, editorial whitespace, keyboard focus states, domain-specific copy, and responsive layouts at `1440px`, `768px`, and `390px` (clean mobile nav/bottom bar, touch targets `>= 44px`).

### Phase 3 — Automated Visual Browser QA & Self-Healing Loop
Inspect the live server (`http://localhost:3000`) with **Chrome DevTools MCP** AND BOTH Playwright verification scripts:
```bash
node "$SKILL_DIR/scripts/web_responsive_qa.mjs" --url http://127.0.0.1:3000 --viewports 1440x900,768x1024,390x844 --out-dir qa-output
node "$SKILL_DIR/../sonnet-xhigh-design-craft/scripts/visual_qa.mjs" --mode web --url http://127.0.0.1:3000 --out-dir qa-output
```
Verify across desktop (`1440x900`) + mobile (`390x844`): `0` console/page errors, `0` WCAG AA contrast failures (`>= 4.5:1`), `scrollWidth <= innerWidth`, visible `<h1>`, non-empty content, hero-vs-content surface separation, and `img.complete && img.naturalWidth > 0`. Visually inspect `qa_desktop.png`, `qa_tablet.png`, and `qa_mobile.png` before claiming completion.
- **`lean` mode:** max `2` polish loops fixing layout breaks, overflow, contrast, and spacing.
- **`xhigh` mode:** full agency critique (typography rhythm, density, micro-states, empty/loading states).

## External Ecosystem Hooks (Lazy-Load Only During Web UI Phase)

| Hook | Path | When Loaded |
|---|---|---|
| `impeccable` | `.agents/ecosystem/ui-design/impeccable/` | Anti-slop critique & craft floor before UI edits |
| `vercel-agent-skills` | `.agents/ecosystem/ui-design/vercel-agent-skills/` | React / Next.js Web Interface guidelines |
| `awesome-design-md` | `.agents/ecosystem/ui-design/awesome-design-md/` | Brand reference `DESIGN.md` extraction |
| `ui-ux-pro-max-skill` | `.agents/ecosystem/ui-design/ui-ux-pro-max-skill/` | Offline palette, font pairing & UI style lookup |

## Mandatory Proof-of-Artifact Rule

Never claim UI or responsiveness passes from memory. Print real terminal proof before reporting done: `web_responsive_qa.mjs` exit `0` across all 3 viewports (`qa_desktop.png`, `qa_tablet.png`, `qa_mobile.png` verified via `ls -lh`) and zero console/overflow errors.
