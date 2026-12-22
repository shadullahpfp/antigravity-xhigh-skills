# Architecture Patterns Reference (Opus XHigh v3)

Use these patterns when authoring `PLAN.md` before writing code, graphics, or video pipelines.

## 1. Thin Boundary, Deep Module
- Keep CLI parsing, HTTP routing, and React UI shells thin.
- Push business logic, FFmpeg filter graph construction, validation, and data transforms into cohesive, testable functions with explicit inputs/outputs.
- Return structured errors (`{ok, error, hint}`) or exit non-zero with clear stderr messages — never swallow exceptions silently.

## 2. Deterministic Pipeline Architecture (Media & Design)
1. **Inspect** — Probe inputs first (`repo_mapper.py`, `probe_media.py`, `check_setup.py`). Never guess dimensions, codecs, frame rates, or frameworks.
2. **Plan** — Produce an intermediate editable spec (`PLAN.md`, `edl.json`, `deck.json`, `scenes.json`).
3. **Execute** — Run reproducible CLI generators (`render_carousel.mjs`, `auto_edit.py`, `motion_render.mjs`).
4. **Verify** — Validate binary artifacts (`PNG IHDR`, `ffprobe`, `volumedetect`, `blackdetect`, `visual_qa.mjs`, `loop_gate.py`).
5. **Loop** — On non-zero exit, read exact traceback, patch root cause, re-run from the top.

## 3. Full-Stack Web & SaaS Boundaries
- **Server vs Client:** Fetch sensitive data and run database queries server-side only; pass typed DTOs to client components.
- **Auth & Tenant Isolation:** Verify session and ownership on every mutating route; never trust client-supplied `userId` or `orgId`.
- **Env Contract:** Read secrets strictly from `process.env` / `os.environ`, document variable names in `.env.example`, and keep `.env` in `.gitignore`.
- **Idempotency:** Make migrations, setup scripts (`bootstrap.sh`), and webhook handlers safe to retry.

## 4. Failure-First Thinking Checklist
Before writing code, enumerate at least 5 real failure modes:
- Invalid/empty/malformed inputs
- Missing environment variable or binary dependency
- Path edge cases (spaces, symlinks, fresh project without `node_modules`)
- Concurrency/timeout/partial-write failures
- Media/UI silent regressions (missing audio track, silent output, mobile overflow, clipped cover text)
