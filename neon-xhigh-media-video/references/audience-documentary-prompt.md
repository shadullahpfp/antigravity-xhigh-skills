# Copy-Paste Prompts for Google Antigravity (`neon-xhigh-media-video` + `docu-studio` v1.0)

Use these generic, fill-in-the-blank prompts inside **Google Antigravity** (backed by `antigravity-xhigh-skills`) paired with [`docu-studio`](https://github.com/shadullahpfp/docu-studio).

---

## Prompt 1 — One-Time Custom Reference Setup (Run Forever at Zero Credits)

Drop any reference `.mp4`/`.mov` clips into `references/inbox/` inside `docu-studio`, run `./docu ingest-ref`, and paste this **one-time prompt** into Antigravity:

```text
First read `brain.md` and resolve `neon-xhigh-media-video` (`.agents/skills/neon-xhigh-media-video/SKILL.md` or `./neon-xhigh-media-video/SKILL.md`).

Inspect every extracted contact sheet inside `.artifacts/ref_study/strip_*.jpg` visually.
Convert each reference clip into a parameterized, 1:1 visually faithful module inside `engine/mediums/ref_templates_exact.js`:
1. ATMOSPHERE-FAITHFUL 1:1 CRAFT: Preserve the authentic dark-glow obsidian OR bright-pastel / broadsheet look, typography, borders, glow lighting, and camera timing of the reference clip. Never flatten dark scenes into generic beige slides.
2. CLI & ODOMETER SAFETY: Enforce `font-variant-ligatures: none` (`font-feature-settings: "liga" 0, "clig" 0`) on all CLI flags (`--voice`, `--template`) and lock static text (`16:9`, `9:16`, `60 FPS`, `$0.00`) out of numeric odometers.
3. ZERO BRANDING CLUTTER BY DEFAULT: Keep `show_branding=false` (`--no-branding` default) unless `--logo` is explicitly supplied.
4. AUDIO-FIRST SYNC & CLEAN MASTER: Register the template inside `templates/registry.json`, keep `-14 LUFS` clean voice mastering (`faster-whisper` word alignment, zero mid-sentence synth beeps), verify both `16:9` and `9:16` preflight PNGs visually, and leave everything runnable forever from Terminal at 0 AI credits via `./docu make --template <template_id>`.
```

---

## Prompt 2 — Bespoke Brand or Topic Video Render

Fill in the `[BRACKETED]` placeholders and paste into Antigravity when creating a custom video:

```text
First read `brain.md` and resolve `neon-xhigh-media-video`.

Generate and render a video using `docu-studio` with these exact inputs:
- Project Name: [e.g. my_product_launch]
- Template ID: [ref_viral_faceless OR <custom_template_id>]
- Voiceover (.m4a/.mp3/.wav) OR Script (.txt): [path/to/voice.m4a OR paste script text]
- Target Aspect & FPS: [16:9 60fps OR 9:16 60fps]
- Branding Mode: [--no-branding (clean faceless default) OR --logo path/to/logo.png --name "YOUR BRAND"]
- Optional Custom Niche Icons Folder: [path/to/my_icons/ or omit]

Enforce strictly:
1. Preserve 1:1 template aesthetic fidelity (dark-glow or bright pastel), `font-variant-ligatures: none` for any `--flags`, and zero static strings in rolling odometers.
2. Sync every scene cut and kinetic overlay cleanly to `faster-whisper` word timestamps (`--bg-audio clean`, `-14 LUFS` stereo master) and clamp subtitles cleanly inside `[beat.start, beat.end - 0.08s]`.
3. Inspect decoded PNG frames visually and print `ls -lh` + `ffprobe` / `make_qa_sheet.py` proof before finishing.
```

---

## Prompt 3 — Zero-Credit Terminal Workflows (0 AI Credits, Zero Agent Needed)

Once installed, generate unlimited videos directly in your shell:

```bash
# Horizontal 16:9 YouTube film from recorded .m4a voice + standalone scene_XX.mp4 exports
./docu make my_youtube_video \
  --template ref_viral_faceless \
  --voice path/to/voice.m4a \
  --aspect 16:9 \
  --no-branding \
  --export-scenes

# Vertical 9:16 Short / Reel from recorded .m4a voice
./docu make my_viral_short \
  --template ref_viral_faceless \
  --voice path/to/voice.m4a \
  --aspect 9:16 \
  --no-branding

# Paste script directly in Terminal (no recording required)
./docu paste my_pasted_video \
  --template ref_viral_faceless \
  --aspect 16:9 \
  --no-branding
```
