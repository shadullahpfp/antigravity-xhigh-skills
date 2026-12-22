# Broadcast Video Studio Playbook (Neon XHigh v3)

Four battle-tested open-source production workflows with zero paid APIs.

## Workflow 1: Raw-Footage Talking-Head Auto-Edit (Reels / Shorts / TikTok)
1. **Probe raw footage** (video + audio streams, rotation, VFR, `<720p` guardrail):
   `python3 "$SKILL_DIR/scripts/probe_media.py" raw.mp4 --json`
2. **Transcribe offline with anti-repetition filter** (3–4 words/line, bottom 22% & right rail clear):
   `python3 "$SKILL_DIR/scripts/transcribe_captions.py" raw.mp4 --out-dir build --aspect 9:16`
3. **Generate editable EDL** (dead-air cuts + alternating `1.0x -> 1.08x` punch-in zooms every 3–5s):
   `python3 "$SKILL_DIR/scripts/smart_cut_edl.py" raw.mp4 --out build/edl.json --words build/words.json --aspect 9:16`
4. **Execute broadcast render** (music ducking, logo overlay, ASS burn-in, `-14 LUFS`, `crf 17`, `yuv420p`, `+faststart`):
   `python3 "$SKILL_DIR/scripts/auto_edit.py" --input raw.mp4 --edl build/edl.json --aspect 9:16 --captions build/captions.ass --music bed.mp3 --logo logo.png --out exports/reel_final.mp4`
5. **Strict QA gate** (4×3 timestamped sheet, non-silent audio, `<35%` black frames, `yuv420p`):
   `python3 "$SKILL_DIR/scripts/make_qa_sheet.py" exports/reel_final.mp4 --out exports/qa_sheet.png`

## Workflow 2: Faceless Multi-Scene Explainer / Motion Video
1. Draft `scenes.json` modeled on `templates/faceless_scenes_sample.json`.
2. Render with Hyperframes-first -> Remotion -> built-in `playwright-ffmpeg` fallback:
   `node "$SKILL_DIR/scripts/motion_render.mjs" --scenes scenes.json --aspect 9:16 --out exports/explainer.mp4`
3. Probe & verify via `probe_media.py` + `make_qa_sheet.py`.

## Workflow 3: YouTube Long-Form (16:9) + Chapters
- Use `--aspect 16:9` across `transcribe_captions.py`, `smart_cut_edl.py`, and `auto_edit.py`.
- Keep `words.json` segment boundaries from `smart_cut_edl.py` to generate exact `MM:SS` YouTube chapter markers automatically.
- Master at `-14 LUFS`, `TP=-1.5`, `1920x1080`, `30fps`, `aac 192k`.

## Workflow 4: Complete Launch Pack (Video + Thumbnail + 4:5 Safe-Zone Cover)
Chain `neon-xhigh-media-video` with `sonnet-xhigh-design-craft`:
1. Export final video via `auto_edit.py` or `motion_render.mjs` -> verify with `make_qa_sheet.py`.
2. Render YouTube Thumbnail (`--preset yt-thumb`, `2560x1440`) using `yt_thumbnail_template.html`.
3. Render 9:16 Reel Cover (`--preset ig-reel`, `2160x3840`) keeping all key text inside centered 4:5 (`y:285..1635`) using `reel_cover_safezone.html`.
4. Confirm every PNG passes `render_graphic.mjs` (> 20KB, exact pixel dimensions) and `visual_qa.mjs --mode graphic`.
