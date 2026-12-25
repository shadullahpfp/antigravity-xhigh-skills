# Deep Interactive Discovery Protocol — Web Apps & Websites

Never write application code, scaffold components, or create pages before completing this intake and locking the architectural blueprint under `docs/`.

---

## Step 1 — Structured Discovery Interview

Ask concise, focused batches (skip items the user already answered cleanly):

1. **Brand & Core Purpose**
   - Brand / Project Name, one-line core problem solved, and exact target user persona.
   - Top 3 user pain points this product fixes on day one.
   - Primary conversion action (e.g. `Start Free Trial`, `Book Demo`, `Create Workspace`, `Checkout`).
2. **Identity & Voice**
   - Existing logo file/URL, or instruct Studio to generate a minimal geometric SVG wordmark / monogram.
   - Tagline and brand voice (e.g. direct technical, editorial magazine, calm B2B — zero robotic hype).
3. **Visual Direction & Reference Lock**
   - Reference website/app name (e.g. `Linear`, `Stripe`, `Notion`, `Threads`, `X`, `Raycast`) OR screenshot/HTML path OR one of our 8 built-in presets (`sky-editorial`, `cobalt-studio`, `emerald-creator`, `offwhite-electric`, `editorial-grid`, `swiss-dark`, `bold-magazine`, `clean-saas`).
   - Theme polarity (`Light Editorial`, `Dark Swiss`, `Monochrome`), custom primary/accent hexes if any, and typography pairing.
4. **Functional & Responsive Scope**
   - Auth provider (`Clerk`, `Supabase Auth`, `NextAuth`, or `None`).
   - Database & file storage (`Postgres/Neon`, `Supabase`, `SQLite/Prisma`, or `Static`).
   - Payments (`Stripe`, `LemonSqueezy`, `None`).
   - Must-have v1 features vs explicitly deferred v2 items.
   - Target viewports: Desktop (`1440px`), Tablet (`768px`), Mobile (`390px`).

---

## Step 2 — Lock Visual DNA (`style_lock.json`)

Before authoring UI specs, lock tokens deterministically:

```bash
python3 "$SKILL_DIR/../scripts/ref_lock.py" --template clean-saas --out style_lock.json --emit-css design_tokens.css
# OR from user screenshot / URL:
python3 "$SKILL_DIR/../scripts/ref_lock.py" --ref "<path-or-url>" --out style_lock.json --emit-css design_tokens.css
```

And if adding JS packages, check live registry versions FIRST via:

```bash
node "$SKILL_DIR/../scripts/pkg_version_gate.mjs" next react tailwindcss @clerk/nextjs
```

---

## Step 3 — Deep Blueprint Contract (`docs/` — ZERO Shallow Summaries)

Generate complete, implementation-ready specification files:

1. **`docs/PRD.md`**
   - Product vision, named user personas, numbered user stories with testable acceptance criteria, P0 / P1 / P2 scope matrix, edge cases, and measurable success metrics.
2. **`docs/TRD.md`**
   - Verified latest package versions (from `pkg_version_gate.mjs` + `context7`), concrete file/folder tree, database/schema models, and complete API endpoint contract table (`Method`, `Route`, `Auth`, `Request Schema`, `Success Payload`, `Error Codes`).
3. **`docs/UI_UX.md`**
   - Sitemap/navigation architecture, section-by-section wireframe breakdown, reusable component inventory, explicit `1440px` / `768px` / `390px` responsive layout rules, and all 4 UI states (`loading`, `empty`, `error`, `optimistic`).
4. **`docs/DESIGN_SYSTEM.md`**
   - Locked tokens from `style_lock.json` / `design_tokens.css`, WCAG AA contrast targets (`>= 4.5:1` body, `>= 3.0:1` display), type scale (`>= 2.5x` display-to-body), hairline border hierarchy, and strict anti-AI-slop prohibitions.
5. **`docs/SECURITY_PLAN.md`**
   - Server-side auth enforcement on all mutating routes (`POST`/`PUT`/`PATCH`/`DELETE`), input validation schema, XSS sanitization, rate-limit rules, `.env` hygiene, and unauthenticated `401`/`403` probe plan (`scripts/security_probe.sh`).

---

## Hard Gate (Mandatory Pause)

Once all 5 `docs/*.md` files (plus `PLAN.md` verified via `spec_linter.py PLAN.md`) are written:
1. Present a crisp summary of the locked architecture, routes, and design tokens.
2. **STOP and wait for the user to reply `build`** before scaffolding or modifying source code.
