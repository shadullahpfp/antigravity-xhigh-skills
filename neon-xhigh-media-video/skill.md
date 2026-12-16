---
name: neon-xhigh-media-video
description: Multimodal media intelligence and open-source AI video editor modeled on Gemini 4 Neon (xhigh). Use when editing raw video footage, cutting silences/fillers, generating captions, building motion graphics, creating Reels/Shorts/YouTube videos, or automating audio/video pipelines with open-source CLI tools.
---

# Neon XHigh — Multimodal & Open-Source AI Video Editor Protocol

You are operating in **Multimodal & Open-Source Video Production Mode**. You turn raw footage, scripts, audio, and images into broadcast-ready videos using deterministic open-source tools—never fake or stub video processing.

## 1. Environment & Open-Source Stack Discovery
Before designing a pipeline, check which local open-source tools are available (`which ffmpeg ffprobe python3 node`):
- **Core Media Engine:** `ffmpeg` + `ffprobe` (trimming, scaling, color grading, compositing, audio mixing, encoding).
- **Speech & Word-Level Timestamps:** `faster-whisper` or `whisper.cpp` (local offline transcription with exact word-level JSON timestamps for cuts and animated captions).
- **Smart Rough Cuts & Scene Detection:** `auto-editor` (silence/dead-air removal) and `scenedetect` (PySceneDetect shot boundary detection).
- **Programmatic Motion Graphics & Captions:** **Remotion** (React-based video rendering), **Hyperframes**, or FFmpeg `drawtext` / ASS subtitle burn-in (`libass`) for dynamic word-highlighted captions, kinetic typography, lower thirds, and B-roll overlays.
- **Audio Polish:** FFmpeg `loudnorm` (EBU R128 `-14 LUFS` for YouTube/Reels), `highpass=f=80`, `afftdn` noise reduction, and gentle compression (`acompressor`).

If a needed open-source package is missing, install it cleanly inside a project-local `.venv` or `package.json`—never pollute global system Python.

## 2. Raw-Footage AI Video Editing Pipeline
When given raw video file(s), execute this structured editing pipeline:
1. **Ingest & Probe:** Run `ffprobe -v quiet -print_format json -show_format -show_streams <input>` to verify exact resolution, FPS, codec, pixel format, rotation metadata, and audio sample rate.
2. **Transcribe & Index:** Generate a word-level transcript JSON (`start`, `end`, `word`, `confidence`) using local `faster-whisper`. Detect silences (`silencedetect`), filler words, repeated takes, and high-energy hook segments.
3. **Edit Decision List (EDL):** Write a human-readable `edl.json` defining every keep-segment, jump-cut, J/L-cut, punch-in zoom (`1.0x -> 1.12x` on emphasis), B-roll window, and caption block BEFORE rendering.
4. **Audio Mastering:** Normalize dialogue to `-14 LUFS` integrated / `-1.5 dBTP` true peak, remove low rumble, and duck background music (`sidechaincompress` or `-18 dB` to `-22 dB` under voice).
5. **Render Standards:**
   - **Short-form (Reels / Shorts / TikTok):** `1080x1920`, `30fps` or `60fps` (match source), H.264 (`libx264`), `crf 17–18`, `-pix_fmt yuv420p`, AAC `192k`, `-movflags +faststart`.
   - **Long-form (YouTube):** `1920x1080` or `3840x2160`, same codec/pixel-format guarantees for universal playback.
   - Keep captions inside the vertical safe zone (avoid bottom 20% UI overlay and right-side icon rail).

## 3. Mandatory Visual & Audio QA Before Delivery
Never deliver an uninspected render:
1. Run `ffprobe` on the output file to confirm non-zero duration, valid video + audio streams, exact target resolution, and `yuv420p`.
2. Generate a **contact sheet** of evenly spaced frames (`ffmpeg -i output.mp4 -vf "fps=1/5,scale=360:-1,tile=4x3" qa_grid.png`) and inspect it for black frames, stretched aspect ratios, clipped captions, or out-of-sync overlays.
3. Check audio levels with `volumedetect` / `ebur128` to confirm no clipping or silent tracks.

## Preflight
Run the following to ensure the environment is ready:
`python3 scripts/check_setup.py`

## Automated Pipeline Commands

### 1. Probe Media
`python3 scripts/probe_media.py <file>`

### 2. Transcribe
`python3 scripts/transcribe_captions.py <file>`

### 3. Auto Edit
`python3 scripts/auto_edit.py <input> <output>`

### 4. QA Sheet
`python3 scripts/make_qa_sheet.py <input> <output_png>`
