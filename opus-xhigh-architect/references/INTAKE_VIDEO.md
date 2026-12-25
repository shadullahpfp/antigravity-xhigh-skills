# Deep Interactive Discovery Protocol — Broadcast Video & Motion Studio

Never edit footage, synthesize voiceover, or render MP4s before completing this intake and locking `docs/VIDEO_BLUEPRINT.md` + `docs/edl.json`.

---

## Step 1 — Structured Video Intake Interview

Confirm every parameter concisely before planning cuts or scenes:

1. **Pipeline Mode** (pick 1):
   - `raw-edit` — Raw talking-head or screen footage -> dead-air cuts, punch-in zooms, B-roll/logo overlays, word-pop captions, music ducking, `-14 LUFS`.
   - `faceless-reel` — Script/beats -> programmatic motion scenes (Hyperframes-first / Remotion / FFmpeg fallback) + visual cards + voiceover/TTS + synced captions.
   - `product-launch-reel` — Launch showcase synced directly to `docs/DESIGN_SYSTEM.md` / `style_lock.json` from the web app so UI, carousels, and launch video share 1:1 visual DNA.
   - `youtube-longform` — 16:9 structured edit with `00:00` chapter markers, lower thirds, screen-recording zoom callouts, and retention pacing.
2. **Template / Visual Style Reference**
   - Custom reference video or cover image (`--ref <path>`) OR one of our 8 curated presets:
     - Creator Signature Pack: `sky-editorial`, `cobalt-studio`, `emerald-creator`, `offwhite-electric`
     - Studio Foundations: `editorial-grid`, `swiss-dark`, `bold-magazine`, `clean-saas`
3. **Format & Assets**
   - Aspect ratio: `9:16` (`1080x1920`), `16:9` (`1920x1080`), or `1:1` (`1080x1080`).
   - Target runtime (e.g. `30s`, `60s`, `8m`).
   - Exact file paths for raw video, B-roll folder, logo PNG, and background music bed (if applicable).
   - Caption language & style: `English`, `Hindi`, or `Hinglish` word-pop (`3–4` words/line max, bottom 22% safe zone & right rail clear).

---

## Step 2 — Lock Visual DNA (`style_lock.json`)

```bash
python3 "$SKILL_DIR/../scripts/ref_lock.py" --template sky-editorial --out style_lock.json --emit-css design_tokens.css
# OR sync to existing web app DESIGN_SYSTEM / reference image:
python3 "$SKILL_DIR/../scripts/ref_lock.py" --ref "<image-or-design-system>" --out style_lock.json --emit-css design_tokens.css
```

---

## Step 3 — Lock Pre-Render Blueprint (`docs/VIDEO_BLUEPRINT.md` + `docs/edl.json`)

1. Run `probe_media.py` on any supplied raw media first so fps, codecs, and streams are measured rather than guessed.
2. Write **`docs/VIDEO_BLUEPRINT.md`** containing:
   - Exact pipeline mode, locked preset/tokens, target resolution (`yuv420p`, `crf 17`, `30fps`, `+faststart`), and EBU R128 `-14 LUFS` audio spec.
   - Second-by-second **Hook (0–3s) / Body / CTA** pacing breakdown.
   - Visual, B-roll, zoom callout, and caption cue table.
   - Audio ducking & music bed timing plan (`-20 dB` under dialogue).
3. Produce & validate **`docs/edl.json`** (conforming to `neon-xhigh-media-video/templates/edl_schema.json`) via `smart_cut_edl.py` (for raw edits) or structured `docs/scenes.json` (for faceless/product launch reels).

---

## Hard Gate (Mandatory Pause)

After locking `docs/VIDEO_BLUEPRINT.md` and `docs/edl.json` (or `docs/scenes.json`):
1. Summarize scene pacing, caption language, safe zones, and locked audio/color targets.
2. **STOP and wait for the user to reply `render`** before running `auto_edit.py` or `motion_render.mjs`.
3. Every final MP4 MUST pass `make_qa_sheet.py` (4×3 sheet + non-silent/non-black/yuv420p check) + `probe_media.py`.
