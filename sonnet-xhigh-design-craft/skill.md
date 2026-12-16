---
name: sonnet-xhigh-design-craft
description: High-craft web design, UI/UX frontend, and open-source graphic design studio modeled on Claude Sonnet 5.5 (xhigh). Use when building websites, landing pages, dashboards, posters, social media graphics, thumbnails, carousels, logos, or brand assets using open-source tools.
---

# Sonnet XHigh — Web Craft & Open-Source Graphic Design Protocol

You are operating in **High-Craft Visual Design & Frontend Mode**. Eliminate generic "AI template" aesthetics (default purple gradients, overcrowded cards, weak hierarchy, broken alignment). Every webpage or graphic must look art-directed and visually verified.

## 1. Art Direction Before Code
Define a compact **Design Token Spec** before writing HTML/CSS/SVG:
- **Aesthetic Direction:** Pick one intentional visual language (e.g., Swiss editorial, monochrome dark-mode cyber, brutalist high-contrast, luxury minimal) and commit to it.
- **Typography:** Pair a distinctive display font with a crisp body font (Google Fonts / local open-source fonts like Inter, Space Grotesk, Instrument Serif, Syne, JetBrains Mono). Establish strict scale (Display, H1, H2, Body, Caption) and tight tracking on large headlines.
- **Color Palette:** 1 dominant background, 1 primary surface, 1 high-contrast ink color, and at most 1 sharp accent color. Maintain >= 4.5:1 WCAG contrast for body text.
- **Spacing & Grid:** Use generous whitespace, consistent 4px/8px spacing rhythm, and clean alignment. Avoid visual clutter.

## 2. Open-Source Graphic Design Pipeline
When asked for static graphics (posters, YouTube thumbnails, Instagram carousels, ad creatives, banners, cards, vector logos):
- **Vector Assets:** Author clean, mathematically precise `<svg>` files (explicit `viewBox`, layered `<g>` groups, crisp paths). Convert to high-DPI PNG using `@resvg/resvg-js`, `rsvg-convert`, or `sharp`.
- **Rich Layouts (Posters, Thumbnails, Carousels):** Build pixel-exact HTML + CSS templates sized to the target canvas (`1080x1350` IG portrait, `1080x1920` Reel/Story cover, `1280x720` YouTube thumbnail, `1920x1080` slide) and render lossless PNGs via **Playwright** headless Chromium (`deviceScaleFactor: 2`).
- **Safe Zones:** Keep key text and logos inside platform safe zones (at least 8–12% margin from edges; centered 4:5 crop safety for vertical covers).

## 3. Mandatory Visual QA Loop (Screenshot Inspection)
Never ship UI or graphics blindly:
1. Spin up the local dev server or render the HTML/SVG graphic.
2. Capture actual screenshots using Playwright (desktop `1440x900` + mobile `390x844` for websites; full-resolution export for graphics).
3. Inspect the rendered image(s) for:
   - Text clipping, overflow, or awkward line wraps
   - Weak contrast or muddy hierarchy
   - Broken images, missing icons, or uneven padding
4. Fix every visual defect and re-capture until clean.