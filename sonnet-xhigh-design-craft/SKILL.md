---
name: sonnet-xhigh-design-craft
description: "Agency web designer, 3-viewport responsive QA (1440/768/390), human copywriter, and 2x/3x PNG carousel/graphic engine with 8 presets and Universal Reference Lock."
---

# Sonnet XHigh Design Craft (v4.0 Agency & Creator Studio)

High-craft editorial web design, 4:5 Instagram carousels, 9:16 safe-zone Reel covers, YouTube thumbnails, human conversion copy, Universal Reference Lock, and 3-viewport responsive QA — zero purple-gradient AI slop.

## Mandatory `SKILL_DIR` Resolution

Resolve `SKILL_DIR` in this exact order before running any script:

```bash
SKILL_DIR=""
if [ -d ".agents/skills/sonnet-xhigh-design-craft" ]; then
    SKILL_DIR=".agents/skills/sonnet-xhigh-design-craft"
elif [ -d "$HOME/.gemini/config/skills/sonnet-xhigh-design-craft" ]; then
    SKILL_DIR="$HOME/.gemini/config/skills/sonnet-xhigh-design-craft"
elif [ -d "./sonnet-xhigh-design-craft" ]; then
    SKILL_DIR="./sonnet-xhigh-design-craft"
fi
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: sonnet-xhigh-design-craft not found in .agents/skills/, ~/.gemini/config/skills/, or ./" >&2
    exit 1
fi
```

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts inside a user project root. Always invoke them from `$SKILL_DIR/scripts/`.

## Reference-First & Agency Design Rules

- Before authoring HTML/CSS/React UI: read `$SKILL_DIR/references/AGENCY_WEB_DESIGN.md` and `$SKILL_DIR/references/COPY_HUMANIZER.md`.
- Always run `ref_lock.py` FIRST on any user reference image/URL/HTML or preset name:
  ```bash
  python3 "$SKILL_DIR/../scripts/ref_lock.py" --template sky-editorial --out style_lock.json --emit-css design_tokens.css
  ```
- Inspect any provided reference image directly before coding; enforce WCAG `>= 4.5:1` text contrast (never raw light yellow on white) and Smart Surface Separation (`--hero-bg` for cover bands/pills, `--content-bg` for dense inner slides/tables).

## 8 Built-In Preset Kits (`$SKILL_DIR/templates/presets/`)

- **Creator Signature Pack:** `sky-editorial`, `cobalt-studio`, `emerald-creator`, `offwhite-electric` (condensed `Anton`/`Oswald` masthead + `Plus Jakarta Sans` two-color `<span class="accent-word">` headlines + cover & clean inner table layouts)
- **Foundations:** `editorial-grid`, `swiss-dark`, `bold-magazine`, `clean-saas`

## External Ecosystem Hooks (Lazy-Load Only During Carousel/Copy/Brand Pack Phase)

| Hook | Path | Purpose |
|---|---|---|
| `marketingskills` | `.agents/ecosystem/marketing/marketingskills/` | High-converting landing copy, CRO hooks & launch positioning |
| `awesome-design-md` | `.agents/ecosystem/ui-design/awesome-design-md/` | Brand reference `DESIGN.md` extraction |
| `impeccable` | `.agents/ecosystem/ui-design/impeccable/` | Design craft critique & anti-slop polish |
| `resvg-js` | `.agents/ecosystem/marketing/resvg-js/` | High-DPI SVG diagram rasterization |

## Executable Commands

```bash
# Single graphic -> 2x PNG + IHDR proof
node "$SKILL_DIR/scripts/render_graphic.mjs" --preset ig-portrait --template sky-editorial --html slides/slide_01.html --out exports/slide_01.png --scale 2 --wait-fonts

# Batch carousel deck -> 2x PNGs + preview.html contact sheet
node "$SKILL_DIR/scripts/render_carousel.mjs" --deck deck.json --ref style_lock.json --out-dir exports/carousel --preset ig-portrait --scale 2

# Strict SVG/WCAG/Overflow QA + 3-Viewport Responsive QA (1440/768/390)
node "$SKILL_DIR/scripts/visual_qa.mjs" --mode web --html index.html --out-dir qa-output
node "$SKILL_DIR/scripts/web_responsive_qa.mjs" --url http://127.0.0.1:3000 --out-dir qa-output
```

## Mandatory Proof-of-Artifact Rule

Never claim UI, responsive layout, or graphics look clean from memory. Before claiming completion, print real terminal proof (`ls -lh`, `PNG > 20KB`, exact `2x` pixel dimensions, WCAG AA `>= 4.5:1`, hero-vs-content surface separation, `visual_qa.mjs` exit `0` with `svg=0`, `wcag=0`, `coll=0`, `overflow=0px`, and `web_responsive_qa.mjs` desktop `1440x900` + mobile `390x844` screenshots) AND visually inspect every captured PNG.
