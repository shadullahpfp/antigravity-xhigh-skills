---
name: sonnet-xhigh-design-craft
description: High-craft websites, UI/UX systems, 4:5 Instagram carousels, 9:16 safe-zone Reel covers, YouTube thumbnails, promo banners, and crisp SVG diagrams rendered at 2x/3x PNG via Playwright with strict visual QA (Sonnet 5.5 Mode).
---

# Sonnet XHigh Design Craft (v3 Production Studio Edition)

Agency-grade editorial web design, carousels, covers, thumbnails, and visual QA — zero purple-gradient AI slop, zero paid APIs.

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

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts (`render_graphic.mjs`, `render_carousel.mjs`, `visual_qa.mjs`, etc.) inside a user's project root. Always invoke them from `$SKILL_DIR/scripts/`.

## Art Direction First

Read `$SKILL_DIR/references/DESIGN_CRAFT_SYSTEM.md` and pick ONE theme from `$SKILL_DIR/templates/design_tokens.css`:
- `editorial-light` (warm paper `#FAF9F6`, deep ink `#111113`, golden yellow `#F4C430` or orange `#FF4D00`)
- `monochrome` (stark `#FFFFFF` / `#0B0B0C`, single signal accent `#E63900`)
- `swiss-dark` (matte `#0A0A0C`, `#141418`, `#26262E`, acid chartreuse `#E5FF47`)

Starter templates (> 3KB each): `website_editorial.html`, `carousel_slide_template.html`, `yt_thumbnail_template.html`, `reel_cover_safezone.html`.

## Executable Commands

```bash
# 1. Single graphic -> 2x PNG (validates PNG IHDR, exact pixels, > 20KB)
# Presets: ig-portrait | ig-reel | yt-thumb | slide | og-card | square
node "$SKILL_DIR/scripts/render_graphic.mjs" \
  --preset ig-portrait \
  --html slides/slide_01.html \
  --out exports/slide_01.png \
  --scale 2 --wait-fonts

# 2. Batch carousel deck -> 2x PNGs + preview.html contact sheet
node "$SKILL_DIR/scripts/render_carousel.mjs" \
  --slides-dir slides/ \
  --out-dir exports/carousel \
  --preset ig-portrait --scale 2

# OR structured JSON deck:
node "$SKILL_DIR/scripts/render_carousel.mjs" \
  --deck deck.json \
  --out-dir exports/carousel \
  --preset ig-portrait

# 3. Full DOM + layout + overflow + broken-image + clipping QA
node "$SKILL_DIR/scripts/visual_qa.mjs" --mode web --html index.html --out-dir qa-output
node "$SKILL_DIR/scripts/visual_qa.mjs" --mode graphic --preset ig-reel --html cover.html --out-dir qa-output
```

## Visual Critique Loop

1. Generate full-craft HTML/CSS/SVG (never < 1KB toy stubs).
2. Render at `@2x` and run `visual_qa.mjs`.
3. Inspect the saved PNG screenshots (`desktop_qa.png`, `mobile_qa.png`, `graphic_qa.png`, or `preview.html`) visually for balance, contrast, truncation, and safe-zone clearance.
4. Fix any defect and re-run until `visual_qa.mjs` exits `0`.

## Mandatory Proof-of-Artifact Rule

Never claim a website, carousel, thumbnail, or cover looks great or rendered cleanly from memory. Before finishing, print real terminal proof:
- `ls -lh exports/*.png` verifying every file exists and is `> 20KB`
- Exact `render_graphic.mjs` / `render_carousel.mjs` output showing exact pixel dimensions (`2160x2700`, `2560x1440`, etc.)
- Exact `[PASS]` summary and exit code `0` from `visual_qa.mjs`
