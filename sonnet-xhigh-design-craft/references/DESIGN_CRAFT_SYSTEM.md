# Design Craft System — Agency-Grade Art Direction (Sonnet XHigh v3)

Strict anti-slop visual system for websites, landing pages, 4:5 Instagram carousels, 9:16 Reel covers, YouTube thumbnails, promo banners, and technical SVG diagrams.

## Explicitly Banned AI-Template Clichés

NEVER ship:
- Generic purple / indigo / neon-pink glowing mesh gradients (`#6366f1 -> #a855f7 -> #ec4899`)
- Repetitive 3-column emoji icon cards with identical rounded boxes and drop-shadow soup
- Cluttered mini-cards, floating blobs, glassmorphism stacked over glassmorphism
- Muddy low-contrast gray text (`#9ca3af` on `#f3f4f6` or `#4b5563` on `#111827`)
- Toy HTML stubs under 1KB or unstyled default browser layouts
- Tiny text illegible on mobile feeds or YouTube sidebar previews (200px width)

## Curated Production Design Systems (Choose ONE per Project)

### 1. Editorial Light (Default for Guides, SaaS, Carousels, Case Studies)
- **Canvas:** `#FFFFFF` / warm paper `#FAF9F6`
- **Surface:** `#F2F0EA`
- **Deep Ink:** `#111113` (contrast > 17:1 on `#FAF9F6`)
- **Muted Ink:** `#4B4B52` (contrast > 7.8:1)
- **Hairline Border:** `1px solid #DEDBD2`
- **Accent (pick 1):** Golden Yellow `#F4C430` (with `#111113` text) OR Signal Orange `#FF4D00`
- **Typography:** Display `Instrument Serif` / `Fraunces` / `Georgia` · Body `Plus Jakarta Sans` / `Inter` / `-apple-system` · Mono `JetBrains Mono` / `SFMono-Regular`

### 2. High-Contrast Monochrome Editorial (Swiss Press / Developer / Manifestos)
- **Canvas:** `#FFFFFF`
- **Invert Band:** `#0B0B0C` (with `#FFFFFF` text, contrast 19.6:1)
- **Hairline Grid:** `1px solid #111111` or `1px solid #D4D4D8`
- **Single Signal Accent:** `#E63900` (used sparingly for badges, numbers, rules — < 8% of canvas area)
- **Typography:** Display `Helvetica Neue` / `Inter` Tight (`-0.04em`) · Mono `JetBrains Mono`

### 3. Refined Swiss Obsidian Dark (AI Studios, Motion Graphics, Video Tools, DevTools)
- **Canvas:** Matte `#0A0A0C` (never bluish slate)
- **Surface:** `#141418`
- **Border:** `1px solid #26262E`
- **Primary Text:** `#F5F5F7` (contrast > 17:1)
- **Muted Text:** `#A1A1AA` (contrast > 7.2:1)
- **Single Crisp Accent:** `#E5FF47` (acid chartreuse with `#0A0A0C` ink) OR `#FF5C1A` (signal ember)
- **Typography:** Display `Space Grotesk` / `Syne` / `Helvetica Neue` · Mono `JetBrains Mono`

### 4. Creator Signature Themes Pack (v3.2 — Cover Impact + Clean Readable Inner Surfaces)
All 4 presets define `--font-masthead` (`'Anton', 'Oswald', sans-serif`), `--font-headline` (`'Plus Jakarta Sans', 'Inter', sans-serif` with `<span class="accent-word">` two-color emphasis), `--font-mono` (`'JetBrains Mono', monospace`), `.floating-badge` elevated cards, a **Slide 01 Cover Layout** (`carousel_slide.html`), and a clean **Inner Content Slide Layout** (`carousel_inner_slide.html`) — keeping saturated brand hero bands out of dense tables/body copy:
- **`sky-editorial`**: Hero band `#54A8E8` + `#1565D8` masthead plate, crisp `#F7F9FC` / `#FFFFFF` content surface, `#111113` ink, `#1565D8` two-color emphasis
- **`cobalt-studio`**: Hero band `#0E46C7` + white masthead, warm cream `#F6F4EE` / `#FFFFFF` content surface, `#111113` ink, `#0E46C7` two-color emphasis
- **`emerald-creator`**: Hero band `#159A7D` + white masthead, crisp `#F5F8F7` / `#FFFFFF` content surface, `#111113` ink, `#0D7A63` two-color emphasis
- **`offwhite-electric`**: Studio off-white `#F2F1EC` canvas, Electric Blue `#1463FF` condensed masthead, `#FFFFFF` cards + `#111113` dark contrast blocks, `#1463FF` two-color emphasis

## Typography, Rhythm & Accessibility Rules
1. **Scale Ratio:** Display-to-body ratio `>= 2.5x` (headlines `56px–96px` on web hero, `76px–112px` on 1080px slides).
2. **Tight Display Tracking:** `-0.03em` to `-0.04em` on headlines; `1.0`–`1.08` line-height.
3. **Editorial Body Measure:** `55–72ch` max-width, `1.55` line-height.
4. **Contrast Floor:** WCAG AA `>= 4.5:1` for body text, `>= 3:1` for display text >= 24px.
5. **Spacing Grid:** Base `8px` unit. Outer margins `>= 64px` on `1080px` canvases; generous whitespace (`>= 30%` breathing room).

## Platform Dimensions & Safe Zones

| Preset | Logical Size | @2x Output PNG | Safe Zone Rules |
|--------|--------------|---------------|-----------------|
| `ig-portrait` | `1080×1350` (4:5) | `2160×2700` | `72px` side margins, `80px` top/bottom; reserve corner for slide counter |
| `ig-reel` | `1080×1920` (9:16) | `2160×3840` | **Critical:** Center `1080×1350` (`y: 285..1635`) for IG 4:5 profile-grid crop; keep bottom `22%` (`420px`) & right `140px` clear of UI chrome |
| `yt-thumb` | `1280×720` (16:9) | `2560×1440` | Max 3–5 giant words, high silhouette contrast, readable shrunk to `200px` wide; keep bottom-right corner free of duration badge |
| `slide` | `1920×1080` (16:9) | `3840×2160` | `96px` margin; one main idea per slide |
| `og-card` | `1200×630` | `2400×1260` | `64px` safe frame; strong logo + 1-line hook |
| `square` | `1080×1080` | `2160×2160` | `72px` margin |

## Mandatory Render & QA Loop
1. Author HTML/CSS/SVG using `templates/design_tokens.css` (zero stub HTML under 1KB).
2. Render at `@2x` via `render_graphic.mjs` or `render_carousel.mjs`. Verify PNG > `20KB` and exact pixel dimensions.
3. Audit via `visual_qa.mjs --mode web` (desktop `1440×900` + mobile `390×844`) or `--mode graphic` (clipping check).
4. Inspect generated screenshots critically; fix typography, overflow, balance, or contrast issues until exit `0`.
