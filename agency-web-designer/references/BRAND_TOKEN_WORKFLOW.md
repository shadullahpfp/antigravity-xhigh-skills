# Brand Token & Reference Extraction Workflow (Agency Web Designer v4.0)

Combine curated brand `DESIGN.md` libraries, `ui-ux-pro-max-cli` (`uipro`) heuristics, and deterministic local extraction (`scripts/ref_lock.py`) before writing any component or CSS.

---

## Step 1 — Resolve Source Reference

Choose the highest-fidelity reference provided by the user:
1. **Brand Reference from `awesome-design-md`** (when synced):
   Look inside `.agents/references/awesome-design-md/` (or `.agents/ecosystem/ui-design/awesome-design-md/`) for major reference systems (`stripe`, `linear`, `notion`, `vercel`, `threads`, `figma`). Read the target brand's `DESIGN.md` directly and note surface polarity, font families, border width, and spacing scale.
2. **Screenshot / HTML / Website URL (`--ref`)**:
   Run `ref_lock.py` to sample real dominant hexes and run Smart Hero/Content Surface Separation:
   ```bash
   python3 "$SKILL_DIR/../scripts/ref_lock.py" --ref "<screenshot.png|https://...|template.html>" --out style_lock.json --emit-css design_tokens.css
   ```
   If `--ref` is an image, inspect it directly with your viewer so layout spacing and visual proportions match accurately.
3. **Studio Built-In Preset (`--template`)**:
   ```bash
   python3 "$SKILL_DIR/../scripts/ref_lock.py" --template clean-saas --out style_lock.json --emit-css design_tokens.css
   ```
   Available presets: `editorial-grid`, `swiss-dark`, `bold-magazine`, `clean-saas`, `sky-editorial`, `cobalt-studio`, `emerald-creator`, `offwhite-electric`.

---

## Step 2 — Enrich Heuristics with `ui-ux-pro-max-skill` (Optional / XHigh)

If `.agents/ecosystem/ui-design/ui-ux-pro-max-skill/` (or `uipro` CLI) is synced:
- Query domain-appropriate style & UX anti-patterns cleanly rather than guessing SaaS card layouts.
- Merge only typography pairing, layout structure, and responsive navigation patterns without overriding the user's locked brand hexes from `style_lock.json`.

---

## Step 3 — Lock `docs/DESIGN_SYSTEM.md` & Semantic CSS Tokens

Ensure `design_tokens.css` defines at minimum:
- Surface tokens: `--bg-canvas` (`--content-bg`), `--bg-surface`, `--bg-elevated`, `--hero-bg`
- Ink & border tokens: `--ink-primary`, `--ink-muted`, `--border-hairline`
- Brand accent & WCAG guard tokens: `--accent`, `--accent-ink`, `--accent-text-safe`, `--headline-accent`
- Type scale & `8px` spacing variables: `--font-display`, `--font-sans`, `--font-mono`, `--tracking-display`

Verify contrast rules strictly:
- Body & muted text: `>= 4.5:1` (`ink` targeted at `>= 7.0:1`)
- Large display text (`>= 24px` or bold `>= 18.66px`): `>= 3.0:1`
- Never use raw yellow/pale accent fills directly as body text on white backgrounds; pair `--accent` as pill/badge fill with `--accent-ink`, or apply `--accent-text-safe`.
