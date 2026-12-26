# Copy-Paste Prompts for Google Antigravity (`neon-xhigh-media-video` + `docu-studio`)

Use these exact prompts inside **Google Antigravity** (with `antigravity-xhigh-skills` installed via `./install.sh`) paired with [`docu-studio`](https://github.com/shadullahpfp/docu-studio).

---

## Prompt 1 — Build a Custom Brand-Adapted Light-Editorial Documentary

Copy, fill in the `[BRACKETED]` fields, and paste directly into Antigravity:

```text
First read `brain.md` and resolve `neon-xhigh-media-video` (`.agents/skills/neon-xhigh-media-video/SKILL.md` or `./neon-xhigh-media-video/SKILL.md`).

Build and render a real-time multi-frame documentary using `docu-studio` with these exact inputs:
- Brand Name: [YOUR BRAND OR CHANNEL NAME]
- Brand Tagline / Niche: [e.g. "Accredited Global Surgical Care" or "Open-Source DevTools"]
- Logo or Profile Photo Path: [path/to/logo.png or circular PFP] (strip checkerboard/background automatically; pass --logo-shape circle if circular PFP)
- Voiceover (.m4a/.mp3) OR Script (.txt): [path/to/voice.m4a OR paste script text]
- Optional Custom Niche Icons Folder: [path/to/my_icons/ or omit]
- Output Format: [16:9 60fps for YouTube OR 9:16 60fps for Instagram Reels/Shorts]

Strict Non-Negotiable Quality Rules (enforce automatically):
1. HARD LIGHT-ONLY VIDEO POLICY: Mean grayscale luminance MUST be >= 175/255 across EVERY rendered beat, 3D stage, card, quote, and outro. Zero dark-mode/black full-frame scenes.
2. STRICT BRAND & NICHE ASSET ISOLATION: Extract palette tokens directly from the logo. NEVER allow dev/AI icons (Antigravity, GitHub, Terminal) inside healthcare, finance, or non-tech business builds.
3. AUDIO-FIRST SYNC & CLEAN MASTER: Run `faster-whisper` word alignment (`--bg-audio clean` default — NO random procedural synth beeps or drones mid-speech), master strictly to `-14 LUFS`, and clamp every caption phrase inside `[beat.start, beat.end - 0.08s]` with zero boxy subtitle bars and zero `01/02/03` corner clutter.
4. VERIFY BEFORE FINISHING: Run `make_qa_sheet.py` + `probe_media.py`, inspect decoded PNG frames for >= 9/10 editorial craft & non-zero motion delta, and print `ls -lh` on the exported `.mp4`.
```

---

## Prompt 2 — One-Time Reference Clone & Reusable Template Build

Turn ANY reference video's pacing, framing, and transitions into a reusable `templates/registry.json` preset you can re-run forever for free from terminal:

```text
Read `brain.md` and `neon-xhigh-media-video/SKILL.md`.
Run `./docu clone --ref [path/to/reference_video.mp4 OR URL] --logo [path/to/logo.png] --voice [path/to/voice.m4a] --aspect [16:9|9:16]` inside `docu-studio`:
1. Reverse-engineer cut intervals (`median_cut_sec`), camera movements, and transition rhythm into a clean parameterized template registered inside `templates/registry.json` + `templates/extracted/<name>.json`.
2. Enforce Light-Editorial surface parity (`mean_luma >= 175/255`), strict brand-logo adaptation, `-14 LUFS` clean voice mastering, and beat-clamped borderless captions.
3. Print the reusable `./docu make --template <new_template_id>` command + inspect decoded PNG frames and `ls -lh` of the verification render before finishing.
```

---

## Prompt 3 — Zero-Credit Terminal Workflow (No Agent Tokens Needed)

Once your template or brand profile is ready, run unlimited videos directly in your shell via `docu-studio`:

```bash
# Paste any script right in terminal and export on Light Multi-Screen template
./docu paste my_video --template shad_ai_multiscreen --aspect 16:9 --fps 60

# Use your own recorded .m4a voiceover + brand logo with zero paid APIs
./docu make my_brand_film --logo path/to/logo.png --name "My Brand" --voice path/to/voice.m4a --aspect 9:16 --fps 60

# Hot-swap your real .m4a voice onto an existing project & auto re-sync all cuts
./docu swap-voice my_brand_film path/to/new_voice.m4a --render --aspect 16:9
```
