---
name: neon-xhigh-media-video
description: "Broadcast open-source AI video studio across 4 modes (raw-edit, faceless-reel, product-launch-reel, youtube-longform), style-locked captions/motion, -14 LUFS mastering, and 4x3 visual/audio QA."
---

# Neon XHigh Media Video Studio (v4.0 All-Mode Broadcast Studio)

Zero-paid-API deterministic video editing and programmatic motion studio covering 4 explicit modes (`raw-edit`, `faceless-reel`, `product-launch-reel`, `youtube-longform`).

## Mandatory `SKILL_DIR` Resolution

Resolve `SKILL_DIR` in this exact order before running any script:

```bash
SKILL_DIR=""
if [ -d ".agents/skills/neon-xhigh-media-video" ]; then
    SKILL_DIR=".agents/skills/neon-xhigh-media-video"
elif [ -d "$HOME/.gemini/config/skills/neon-xhigh-media-video" ]; then
    SKILL_DIR="$HOME/.gemini/config/skills/neon-xhigh-media-video"
elif [ -d "./neon-xhigh-media-video" ]; then
    SKILL_DIR="./neon-xhigh-media-video"
fi
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: neon-xhigh-media-video not found in .agents/skills/, ~/.gemini/config/skills/, or ./" >&2
    exit 1
fi
```

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts inside a user project root. Always invoke them from `$SKILL_DIR/scripts/`.

## Pre-Render Blueprint Gate & Non-Negotiable Production Rules

Before editing or rendering video, read `$SKILL_DIR/references/VIDEO_MODES.md` (and `references/VIDEO_STUDIO_PLAYBOOK.md`):
1. **1:1 Reference-Faithful Studio Craft:** Preserve the target template's authentic visual atmosphere — whether dark-glow obsidian OR bright-pastel / broadsheet aesthetics (never flatten dark references into beige slides). Require `font-variant-ligatures: none` on CLI `--flags`, keep static strings (`16:9`, `9:16`, `60 FPS`) out of numeric odometers, ban boxy subtitle bars and corner `01/02/03` clutter, and clamp captions inside `[beat.start, beat.end - 0.08s]`.
2. **Audio-First Sync & Clean Master:** Generate voice / `faster-whisper` word timestamps FIRST, lock cuts and motion to speech, master strictly to **`-14 LUFS`**, and forbid procedural synth beeps/drones mid-sentence by default (`--bg-audio clean`).
3. **Default `--no-branding` & Custom Logos:** Default faceless templates to `--no-branding` unless `--logo` is explicitly supplied; strip checkerboards into crisp alpha PNGs and isolate topic icons cleanly to the active niche.
4. **Two Zero-Credit `docu-studio` v1.0 Workflows (`references/audience-documentary-prompt.md`):**
   - **Workflow 1 (Zero-Credit Terminal):** `./docu make <name> --template ref_viral_faceless --voice <audio.m4a> --aspect 16:9 --no-branding --export-scenes` and `./docu paste`.
   - **Workflow 2 (One-Time Custom Reference Setup):** Drop clips into `references/inbox/` -> `./docu ingest-ref` -> run Antigravity once to compile into `templates/registry.json` -> run forever from terminal at `0` credits.
5. Lock `docs/VIDEO_BLUEPRINT.md` + `docs/edl.json` + `style_lock.json`, and wait for **`render`** confirmation before heavy encodes.

## Complete Production Pipeline Commands

```bash
# 1. Probe raw footage (video + audio streams, VFR, rotation, <720p guardrail)
python3 "$SKILL_DIR/scripts/probe_media.py" raw.mp4 --json

# 2. Offline word-level captions + anti-repetition filter (English/Hindi/Hinglish; style-locked)
python3 "$SKILL_DIR/scripts/transcribe_captions.py" raw.mp4 --out-dir build --aspect 9:16 --style-lock style_lock.json

# 3. Dead-air EDL + alternating 1.0x <-> 1.08x punch-in zooms -> docs/edl.json
python3 "$SKILL_DIR/scripts/smart_cut_edl.py" raw.mp4 --out docs/edl.json --words build/words.json --aspect 9:16

# 4. Broadcast render (trim, zooms, ASS captions, B-roll, logo, ducked music, -14 LUFS)
python3 "$SKILL_DIR/scripts/auto_edit.py" --input raw.mp4 --edl docs/edl.json --aspect 9:16 --captions build/captions.ass --music bed.mp3 --logo logo.png --out exports/final.mp4

# 5. Faceless / Product-Launch motion scenes (Hyperframes-first -> Remotion -> playwright-ffmpeg)
node "$SKILL_DIR/scripts/motion_render.mjs" --scenes docs/scenes.json --style-lock style_lock.json --aspect 9:16 --out exports/motion.mp4

# 6. Mandatory post-render QA gate (4x3 visual sheet + non-silent / non-black / yuv420p)
python3 "$SKILL_DIR/scripts/make_qa_sheet.py" exports/final.mp4 --out exports/qa_sheet.png
```

## External Ecosystem Hooks (Lazy-Load Only During Video/Motion Phase)

| Hook | Path | Purpose |
|---|---|---|
| `hyperframes` | `.agents/ecosystem/video-editing/hyperframes/` | Preferred HTML-to-video motion engine & transitions |
| `remotion-skills` | `.agents/ecosystem/video-editing/remotion-skills/` | React video compositions & Remotion best practices |
| `rea-video` | `.agents/ecosystem/video-editing/rea-video/` | Reference video pacing & shot deconstruction |
| `faster-whisper` / `auto-editor` / `scenedetect` | `.agents/ecosystem/video-editing/` (`.venv`) | Offline captions, dead-air cuts & shot boundary detection |

## Mandatory Proof-of-Artifact Rule

Never claim a video render, caption burn-in, or master succeeded from memory. Before finishing, inspect decoded PNG frames (`1:1` reference aesthetic parity preserved, ligature-safe CLI `--flags`, zero flickering static text inside odometers, motion delta `> 5.0`, zero subtitle overflow/clutter) and print real terminal proof: `ls -lh exports/*.mp4 exports/*.png`, `probe_media.py <final.mp4> --json` output (`yuv420p`, audio stream present), and exact `[PASS]` output (`exit 0`) from `make_qa_sheet.py`.
