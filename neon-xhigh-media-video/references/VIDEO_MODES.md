# Video Production Modes & Style-Lock Matrix (Neon XHigh v4.0)

Every video project MUST select one explicit pipeline mode, align visuals to `style_lock.json` (via preset or `--ref`), lock `docs/VIDEO_BLUEPRINT.md` + `docs/edl.json` BEFORE rendering, and pass `make_qa_sheet.py` + `probe_media.py` AFTER rendering.

---

## 1. The 4 Explicit Pipeline Modes

| Mode | Aspect / Spec | Core Engine Chain | Target Deliverable |
|---|---|---|---|
| **`raw-edit`** | `9:16` (`1080x1920`) or `16:9` | `probe_media.py` -> `transcribe_captions.py` -> `smart_cut_edl.py` -> `auto_edit.py` -> `make_qa_sheet.py` | Dead-air cut, alternating `1.0x/1.08x` punch-in zooms, B-roll/logo compositing, anti-repetition word-pop `.ass` captions, ducked music, `-14 LUFS` |
| **`faceless-reel`** | `9:16` (`1080x1920`) | `ref_lock.py` -> `motion_render.mjs` (Hyperframes -> Remotion -> `playwright-ffmpeg`) + optional VO/TTS & burned captions -> `make_qa_sheet.py` | Script beats rendered as animated keyframe cards, condensed masthead banners, two-color headlines, synced `.ass` word-pop captions |
| **`product-launch-reel`** | `9:16` or `16:9` | `ref_lock.py --ref docs/DESIGN_SYSTEM.md` (or `style_lock.json`) -> `motion_render.mjs --style-lock` + screen-recording cuts -> `make_qa_sheet.py` | Launch video 1:1 color- & font-locked with the web app's `DESIGN_SYSTEM.md`, UI highlights, and CTA card |
| **`youtube-longform`** | `16:9` (`1920x1080`) | `probe_media.py` -> `transcribe_captions.py --aspect 16:9` -> `smart_cut_edl.py --aspect 16:9` -> `auto_edit.py` + lower thirds + chapter timestamps | `00:00` YouTube chapter markers, screen-recording zoom callouts, lower thirds locked to `style_lock.json`, `-14 LUFS` master |

---

## 2. Preset & Reference Alignment (All 8 Built-In Templates)

Pick any preset by name or pass `--ref <cover.png|video_frame.png|docs/DESIGN_SYSTEM.md>` to `ref_lock.py`:

| Preset Name | Masthead & Motion Hero | Motion Stage Surface | Caption Word-Pop Color |
|---|---|---|---|
| `sky-editorial` | `#54A8E8` / `#1565D8` Anton pill | `#F7F9FC` Crisp White | `#54A8E8` (ASS BGR `E8A854`) |
| `cobalt-studio` | `#0E46C7` Royal Cobalt band | `#F6F4EE` Warm Cream | `#4B8BFF` (ASS BGR `FF8B4B`) |
| `emerald-creator` | `#159A7D` / `#0D7A63` Emerald | `#F5F8F7` Mint White | `#24C8A3` (ASS BGR `A3C824`) |
| `offwhite-electric` | `#1463FF` Electric Blue masthead | `#F2F1EC` Studio Off-White | `#4B8BFF` (ASS BGR `FF8B4B`) |
| `editorial-grid` | `#F4C430` Golden Editorial Pill | `#FAF9F6` Grid Paper | `#F4C430` (ASS BGR `30C4F4`) |
| `swiss-dark` | `#E5FF47` Acid Chartreuse | `#0A0A0C` Obsidian Matte | `#E5FF47` (ASS BGR `47FFE5`) |
| `bold-magazine` | `#C73000` Signal Crimson | `#FFFFFF` / `#0B0B0C` | `#FF5C1A` (ASS BGR `1A5CFF`) |
| `clean-saas` | `#1D4ED8` SaaS Blue | `#FFFFFF` Slate Crisp | `#60A5FA` (ASS BGR `FA A5 60` -> `FAA560`) |

> **Smart Surface Separation:** If you drop a saturated cover screenshot into `--ref`, video motion slides automatically place the saturated color on top hero/masthead bars and keep body stat cards clean and readable.

---

## 3. Mandatory Pre-Render & Post-Render Gates

### Pre-Render Gate (Before `auto_edit.py` or `motion_render.mjs`)
1. `docs/VIDEO_BLUEPRINT.md` exists with Hook (`0–3s`), Body beats, CTA, visual cues, caption language (`English`/`Hindi`/`Hinglish`), and `-14 LUFS` audio plan.
2. `docs/edl.json` (conforming to `templates/edl_schema.json`) or `docs/scenes.json` is written and validated.
3. Wait for explicit user confirmation (`render`) before running heavy FFmpeg encodes.

### Post-Render Gate (Mandatory After Every Export)
```bash
python3 "$SKILL_DIR/scripts/probe_media.py" exports/final.mp4 --json
python3 "$SKILL_DIR/scripts/make_qa_sheet.py" exports/final.mp4 --out exports/qa_sheet.png
```
Fail & fix immediately if `pix_fmt != yuv420p`, `has_audio == false`, `mean_volume <= -60 dB`, `black > 35%`, or `qa_sheet.png <= 20KB`.
