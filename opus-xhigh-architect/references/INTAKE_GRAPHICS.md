# Deep Interactive Discovery Protocol — Carousels, Covers & Thumbnails

Never batch-render carousel packs or social graphics before locking the slide outline, dimensions, and visual tokens.

---

## Step 1 — Structured Graphics Intake Interview

1. **Deliverable Format & Dimensions**
   - `ig-portrait` (`1080x1350`, exported @2x `2160x2700`) — Instagram / LinkedIn 4:5 Carousel
   - `square` (`1080x1080`, exported @2x `2160x2160`) — 1:1 Social Card
   - `slide` (`1920x1080`, exported @2x `3840x2160`) — Widescreen Deck Slide
   - `ig-reel` (`1080x1920`, exported @2x `2160x3840`) — 9:16 Safe-Zone Reel Cover (centered 4:5 `y:285..1635` safe box)
   - `yt-thumb` (`1280x720`, exported @2x `2560x1440`) — High-impact YouTube Thumbnail (readable at `200px` sidebar width)
2. **Brand & Assets**
   - Brand name, social handle (e.g. `@yourhandle`), optional portrait/product cutout PNG (templates work cleanly WITHOUT photos via diagrams & `.floating-badge` cards).
   - Logo file or instruction to render crisp typographic wordmark/SVG monogram.
3. **Style Lock Reference**
   - Custom reference image/slide (`--ref <path>`) OR one of our 8 presets:
     `sky-editorial`, `cobalt-studio`, `emerald-creator`, `offwhite-electric`, `editorial-grid`, `swiss-dark`, `bold-magazine`, `clean-saas`.
4. **Content Outline**
   - Slide count (typical high-retention IG carousel: `5–8` slides).
   - Topic hook for Slide 01 cover, core points/tables for inner slides, and final CTA slide copy.
   - Apply `sonnet-xhigh-design-craft/references/COPY_HUMANIZER.md` before locking copy.

---

## Step 2 — Lock Tokens & Slide Outline Before Rendering

1. Run `ref_lock.py` to emit `style_lock.json` and `design_tokens.css`.
   - For bold cover colors (`sky-editorial`, `cobalt-studio`, `emerald-creator`, or saturated cover `--ref`), verify Smart Surface Separation keeps Slide 01 cover hero band separated from crisp readable inner slide surfaces.
2. Lock **`docs/GRAPHICS_OUTLINE.md`** (slide-by-slide headline with two-color `<span class="accent-word">` emphasis, body copy, metric/diagram callouts, and safe zones) and review briefly with the user before batch rendering via `render_carousel.mjs` / `render_graphic.mjs`.
3. Run `visual_qa.mjs --mode graphic` on exported HTML/slides (`svg=0`, `wcag=0`, `coll=0`, `overflow=0px`) and print `ls -lh` + pixel dimension proof.
