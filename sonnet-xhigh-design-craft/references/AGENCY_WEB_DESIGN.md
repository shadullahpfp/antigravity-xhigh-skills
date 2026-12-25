# Agency Web Design Protocol (Sonnet XHigh v4.0)

Craft websites and product UIs that look authored by a senior studio creative director rather than generated from a default template.

## 1. Extract Real DNA Before Writing CSS

Whenever a user names a reference site/app (`Stripe`, `Linear`, `Notion`, `Threads`, `X`, `Raycast`), shares a screenshot/URL, OR picks one of our 8 presets, lock tokens FIRST via `ref_lock.py`:

```bash
python3 "$SKILL_DIR/../scripts/ref_lock.py" --ref "<image-or-url-or-html>" --out style_lock.json --emit-css design_tokens.css
# OR use a curated preset:
python3 "$SKILL_DIR/../scripts/ref_lock.py" --template editorial-grid --out style_lock.json --emit-css design_tokens.css
```

Map layout cadence intentionally from the reference:
- **Layout rhythm:** Section alternation (`full-bleed hero` -> `hairline bento/split proof` -> `editorial spec/comparison` -> `single focused CTA`), generous breathing room (`>= 30%` negative space).
- **Typography hierarchy:** Display-to-body ratio `>= 2.5x`, tight display tracking (`-0.03em` to `-0.04em`), body measure `55–70ch`, comfortable `1.5–1.6` line-height.
- **Hairline borders & surfaces:** Crisp `1px` borders separating quiet tonal steps (`#FFFFFF` / `#FAF9F6` / `#F2F0EA` or matte `#0A0A0C` / `#141418`). Use saturated hero colors for cover accents/pills — never flood dense interior tables with saturated neon/blue.

## 2. Strict Anti-AI-Slop Rules

NEVER ship:
- Generic purple/indigo/pink glowing mesh gradients (`#6366f1 -> #a855f7 -> #ec4899`)
- Bloated decorative KPI cards / fake vanity counters on landing/editorial pages where concrete product UI or architectural proof belongs
- Repetitive 3-column emoji-icon grids with identical drop-shadow soup
- Glassmorphism stacked on blurred blobs or low-contrast muddy gray text (`#9ca3af` on `#f3f4f6`)
- Placeholder copy (`"Unlock the power..."` — apply `COPY_HUMANIZER.md` before finalizing)

## 3. Mandatory Multi-Viewport Responsive & Visual QA

Every built page/app MUST pass BOTH:
1. Strict DOM/SVG/WCAG QA:
   `node "$SKILL_DIR/scripts/visual_qa.mjs" --mode web --url http://127.0.0.1:3000 --out-dir qa-output`
2. 3-Viewport Responsive QA (`1440x900` Desktop, `768x1024` Tablet, `390x844` Mobile — checking console errors, horizontal overflow `<= 2px`, broken images, and visible primary heading):
   `node "$SKILL_DIR/scripts/web_responsive_qa.mjs" --url http://127.0.0.1:3000 --out-dir qa-output`
3. Inspect `qa_desktop.png`, `qa_tablet.png`, and `qa_mobile.png` critically before shipping.
