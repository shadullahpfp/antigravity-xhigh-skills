# Anti-Slop Web Standards & Layout Archetypes (Agency Web Designer v4.0)

Synthesizes **`impeccable`**, **`vercel-labs/agent-skills`**, and strict agency design standards.

---

## 1. Hard Prohibitions (Zero Exceptions)

NEVER ship:
- Purple / indigo / neon-pink radial or linear mesh gradients (`#6366f1 -> #a855f7 -> #ec4899`)
- Decorative floating blur/glow blobs behind SaaS screenshots
- Identical 3-column icon-in-circle feature cards unless explicitly requested by user architecture
- Fake placeholder copy (`"Lorem ipsum"`, `"Acme Corp"`, `"John Doe"`) or hollow AI copy (`"Unlock the power"`, `"Revolutionize"`, `"Seamless"`, `"Elevate your workflow"`, `"Game-changer"`, `"Next-gen"`, `"Cutting-edge"`)
- Low-contrast gray text (`#9ca3af` on `#f3f4f6`, or bright yellow `#F4C430` text on light surfaces)
- Horizontal page overflow at `1440px`, `768px`, or `390px` viewports

---

## 2. Structural & Interactive Craft Floor

1. **Typography & Measure:** Display-to-body ratio `>= 2.5x`, tight headline tracking (`-0.03em` to `-0.04em`), body line-height `1.5–1.65`, line length `55–72ch`.
2. **Surface Discipline:** Clean `8px` spacing rhythm, `>= 30%` breathing room, hairline `1px` borders separating tonal surfaces cleanly instead of heavy stacked drop-shadows.
3. **Micro-Interactions & Accessibility:**
   - Visible `:focus-visible` outlines (`>= 2px` offset ring) on all interactive links, buttons, and inputs.
   - Crisp `120–180ms` hover/active surface transitions (`prefers-reduced-motion: reduce` respected).
   - Minimum `44×44px` tap targets on mobile (`390px`) with clean drawer/hamburger or bottom bar navigation.
4. **Domain-Specific Seed Content:** Every dashboard row, metric, user name, or card table reflects realistic product semantics rather than mock filler.

---

## 3. Six Production Layout Archetypes

Pick ONE matching the user's `docs/UI_UX.md`:

| Archetype | Polarity & Palette | Structural Rhythm | Ideal Use Case |
|---|---|---|---|
| **Editorial Light** | `#FAF9F6` paper, `#111113` ink, `#F4C430` or `#1565D8` accent | Asymmetric serif hero -> hairline index -> proof table -> calm CTA | Creator products, publishing, editorial tools |
| **Clean SaaS** | `#FFFFFF` canvas, `#F4F5F7` slate, `#0F172A` navy, `#1D4ED8` accent | Left value hook / live UI preview -> comparison matrix -> pricing/FAQ | B2B SaaS, API platforms, devtools |
| **Swiss Monochrome** | `#FFFFFF` + `#0B0B0C` invert blocks, single signal `#C73000` | Strict 12-column hairline grid, massive uppercase display, sparse red cues | AI agencies, architecture firms, manifestos |
| **Bold Bento** | Matte `#0A0A0C` dark or `#F2F1EC` off-white + crisp rounded cells | 2×2 / 3×2 uneven bento grid highlighting real product outputs | Developer tools, media suites, interactive showcases |
| **Threads / X Feed** | Stark monochrome or warm stone + narrow `640px` central stream | Sticky nav rail -> composer/filter -> chronological border-divided stream | Communities, changelogs, social workspaces |
| **High-Contrast Agency Portfolio** | Alternating full-bleed dark `#0A0A0C` & light `#F7F9FC` bands | Full-bleed showcase -> oversized index typography -> 2-up case grid | Studios, creative directors, product launches |

---

## 4. Copy Humanizer Check

Replace generic marketing slogans with concrete verb + measurable proof before running `web_responsive_qa.mjs`:
- Bad: *"Elevate your workflow with our seamless next-gen builder."*
- Good: *"Cut dead air, check routes in headless Chrome, and ship 9:16 reels in 40 seconds."*
