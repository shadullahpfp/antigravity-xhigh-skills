---
name: sonnet-xhigh-design-craft
description: High-craft websites, UI/UX systems, 4:5 Instagram carousels, 9:16 safe-zone Reel covers, YouTube thumbnails, promo banners, and crisp SVG diagrams rendered at 2x/3x PNG via Playwright with Universal Reference Lock and strict SVG/WCAG visual QA (Sonnet 5.5 Mode).
---

# Sonnet XHigh Design Craft (v3.1 Production Studio Edition)

Agency-grade editorial web design, carousels, covers, thumbnails, Universal Reference Locking (`--ref` / `--template`), and strict visual QA — zero purple-gradient AI slop, zero paid APIs.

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

## Mandatory Reference-First Workflow (v3.1)

Whenever the user supplies a **reference image, carousel slide, HTML/CSS file, website URL, OR template preset name**:
1. Run `ref_lock.py` FIRST to emit `style_lock.json` + WCAG-safe `design_tokens.css`:
   ```bash
   python3 "$SKILL_DIR/../scripts/ref_lock.py" --template editorial-grid --out style_lock.json --emit-css design_tokens.css
   # OR custom reference image / HTML / URL:
   python3 "$SKILL_DIR/../scripts/ref_lock.py" --ref reference.png --out style_lock.json --emit-css design_tokens.css
   ```
2. If `--ref` is an image, **visually inspect it directly** before building layouts so you match font weight, spacing cadence, border thickness, and grid texture.
3. Never use light yellow/bright accent colors as raw text on white backgrounds — always use `--accent` as pill background with `--accent-ink` OR use `--accent-text-safe` (contrast `>= 4.5:1`).
4. Pass `--ref style_lock.json` (or `--template <name>`) to `render_graphic.mjs` and `render_carousel.mjs` so EVERY slide, thumbnail, Reel cover, and banner shares 100% locked DNA.

## Built-In Preset Kits (`$SKILL_DIR/templates/presets/`)

### Foundation Presets
- `editorial-grid` — Warm grid paper `#FAF9F6`, editorial serif, golden pill `#F4C430` + WCAG-safe `#8E6D08` text
- `swiss-dark` — Matte obsidian `#0A0A0C`, 1px hairline grids, acid-lime `#E5FF47`
- `bold-magazine` — High-contrast monochrome `#FFFFFF`/`#0B0B0C`, crimson signal `#C73000`
- `clean-saas` — Pure white `#FFFFFF`, slate `#F4F5F7`, deep navy `#0F172A`, blue `#1D4ED8`

### v3.2 Creator Signature Themes Pack (Cover + Clean Inner Content Layout + Two-Color Headlines)
Each preset defines `--font-masthead` (`'Anton', 'Oswald', sans-serif`), `--font-headline` (`'Plus Jakarta Sans', 'Inter', sans-serif` with `<span class="accent-word">`), `--font-mono`, `.floating-badge`, `carousel_slide.html` (Slide 01 cover), and `carousel_inner_slide.html` (readable inner surface — NEVER flat saturated blue/teal behind dense tables):
- `sky-editorial` — Sky Blue `#54A8E8` hero band, white condensed masthead, `#F7F9FC` / `#FFFFFF` inner surface, `#1565D8` two-color headline emphasis
- `cobalt-studio` — Cobalt Blue `#0E46C7` hero band, white condensed masthead, warm cream `#F6F4EE` / `#FFFFFF` inner surface, `#0E46C7` two-color headline emphasis
- `emerald-creator` — Emerald `#159A7D` hero band, white condensed masthead, crisp `#F5F8F7` / `#FFFFFF` inner surface, `#0D7A63` two-color headline emphasis
- `offwhite-electric` — Studio off-white `#F2F1EC` canvas, Electric Blue `#1463FF` condensed masthead, `#FFFFFF` cards + `#111113` dark contrast blocks, `#1463FF` two-color headline emphasis

## Executable Commands

```bash
# 1. Single graphic -> 2x PNG with locked style DNA + IHDR verification
node "$SKILL_DIR/scripts/render_graphic.mjs" \
  --preset ig-portrait \
  --template editorial-grid \
  --html slides/slide_01.html \
  --out exports/slide_01.png \
  --scale 2 --wait-fonts

# 2. Batch carousel deck -> 2x PNGs + preview.html contact sheet
node "$SKILL_DIR/scripts/render_carousel.mjs" \
  --deck deck.json \
  --ref style_lock.json \
  --out-dir exports/carousel \
  --preset ig-portrait --scale 2

# 3. Strict Visual QA (overflow, SVG <text> box overflow & collisions, WCAG 2.1 contrast, text overlap)
node "$SKILL_DIR/scripts/visual_qa.mjs" --mode web --html index.html --out-dir qa-output
node "$SKILL_DIR/scripts/visual_qa.mjs" --mode graphic --preset ig-portrait --html slide.html --out-dir qa-output
```

## Mandatory Proof-of-Artifact Rule

Never claim a website, carousel, thumbnail, or cover looks clean from memory. Before finishing, print real terminal proof:
- `ls -lh exports/*.png` verifying every file exists and is `> 20KB`
- Exact `render_graphic.mjs` / `render_carousel.mjs` output showing exact pixel dimensions (`2160x2700`, `2560x1440`, etc.)
- Exact `[PASS]` summary and exit code `0` from `visual_qa.mjs` (`svg=0`, `wcag=0`, `coll=0`, `overflow=0px`)
