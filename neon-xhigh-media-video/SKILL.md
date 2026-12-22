---
name: neon-xhigh-media-video
description: Broadcast-grade open-source AI video editing and motion graphics studio (Gemini 4 Neon Mode). Handles dual-stream ffprobe analysis, offline anti-repetition faster-whisper word captions, dead-air EDL cutting, punch-in zooms, B-roll/logo compositing, music ducking, EBU R128 -14 LUFS mastering, Hyperframes-first/Remotion/playwright-ffmpeg motion rendering, and strict 4x3 visual/audio QA.
---

# Neon XHigh Media Video Studio (v3 Production Studio Edition)

Zero-paid-API, deterministic broadcast video editing and programmatic motion studio.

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

**Strict Rule:** Never create, stub, copy, or overwrite skill scripts (`probe_media.py`, `transcribe_captions.py`, `smart_cut_edl.py`, `auto_edit.py`, `motion_render.mjs`, `make_qa_sheet.py`) inside a user's project root. Always invoke them from `$SKILL_DIR/scripts/`.

## Complete Production Pipeline

```bash
# 1. Probe raw footage (BOTH video + audio streams, VFR, rotation, <720p guardrail)
python3 "$SKILL_DIR/scripts/probe_media.py" raw.mp4 --json

# 2. Offline word-level captions + anti-repetition filter (optionally synced via --style-lock / --template)
# Supports all 8 presets: editorial-grid, swiss-dark, bold-magazine, clean-saas, sky-editorial, cobalt-studio, emerald-creator, offwhite-electric
python3 "$SKILL_DIR/scripts/transcribe_captions.py" raw.mp4 --out-dir build --aspect 9:16 --style-lock style_lock.json

# 3. Dead-air silence analysis + alternating 1.0x <-> 1.08x punch-in zooms -> editable edl.json
python3 "$SKILL_DIR/scripts/smart_cut_edl.py" raw.mp4 --out build/edl.json --words build/words.json --aspect 9:16

# 4. Deterministic broadcast edit (trim, zoom, captions, logo, B-roll, ducked music, -14 LUFS)
python3 "$SKILL_DIR/scripts/auto_edit.py" \
  --input raw.mp4 \
  --edl build/edl.json \
  --aspect 9:16 \
  --captions build/captions.ass \
  --music bed.mp3 \
  --logo logo.png \
  --out exports/final.mp4

# 5. Faceless multi-scene motion video synced to style_lock.json (Hyperframes-first -> Remotion -> playwright-ffmpeg)
node "$SKILL_DIR/scripts/motion_render.mjs" \
  --scenes "$SKILL_DIR/templates/faceless_scenes_sample.json" \
  --style-lock style_lock.json \
  --aspect 9:16 \
  --out exports/motion.mp4

# 6. Mandatory 4x3 timestamped contact sheet + strict silent-audio / black-frame / yuv420p QA
python3 "$SKILL_DIR/scripts/make_qa_sheet.py" exports/final.mp4 --out exports/qa_sheet.png
```

## Editing Guardrails

- Never ship non-`yuv420p` video, missing audio streams, silent exports (`mean_volume <= -60 dB`), or `>35%` black frames.
- Never upscale SD (`<720p`) footage silently without acknowledging the guardrail warning (or passing `--allow-sd` intentionally).
- For complete workflows (raw reels, faceless explainers, YouTube long-form chapters, matching 4:5 cover + thumbnail packs), read `$SKILL_DIR/references/VIDEO_STUDIO_PLAYBOOK.md`.
- If `faster-whisper` / `auto-editor` / `scenedetect` are missing, run `bash scripts/bootstrap.sh --media`.

## Mandatory Proof-of-Artifact Rule

Never claim a video render, edit, caption burn-in, or audio master succeeded from memory. Before finishing, print real terminal proof:
- `ls -lh exports/*.mp4 exports/*.png`
- Exact `probe_media.py <final.mp4> --json` output confirming resolution, `pix_fmt: yuv420p`, duration, and audio stream
- Exact `[PASS]` summary and exit code `0` from `make_qa_sheet.py` (showing `mean_vol`, `black %`, and `qa_sheet.png > 20KB`)
