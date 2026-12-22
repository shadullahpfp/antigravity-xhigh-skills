# PLAN Template — v3 Production Studio Architectural Spec

## Goals & Explicit Non-Goals
- **Goal:** Deliver a verified, production-ready implementation using 100% open-source local tooling and zero paid APIs.
- **Non-Goals:** Do not introduce proprietary cloud SDKs, do not skip QA gates, do not scaffold throwaway demo stubs, and do not modify unrelated user files.

## System Architecture & File Tree
- **Module boundaries:** Separate planning specs (`opus`), code/security/CI (`carbon`), design/layout/rasterization (`sonnet`), and media/audio/motion pipelines (`neon`).
- **Data flow:** Raw inputs -> deterministic preflight probe/lint -> isolated build or render -> automated QA artifact verification -> exit `0` proof.
- **State ownership:** User source code lives in project root; skill executables remain read-only inside `$SKILL_DIR`; generated deliverables write to `exports/` or `qa-output/`.

```text
project/
├── src/                    # Application code
├── slides/                 # Optional HTML carousel / graphic sources
├── exports/                # Rendered PNGs / MP4s / QA contact sheets
├── qa-output/              # Playwright desktop + mobile screenshots
└── PLAN.md                 # Approved architectural specification
```

## Visual / Media Contract
- **Design System:** Select one curated palette from `DESIGN_CRAFT_SYSTEM.md` (Editorial Light, High-Contrast Monochrome Editorial, or Refined Swiss Obsidian Dark); no purple-gradient clichés.
- **Typography & Contrast:** Display-to-body ratio >= 2.5x, tight headline tracking `-0.03em`, WCAG >= 4.5:1 contrast.
- **Dimensions & Safe Zones:** IG Carousel `1080x1350` (@2x `2160x2700`), Reel `1080x1920` (centered 4:5 grid safe zone, bottom 22% clear), YouTube Thumbnail `1280x720` (@2x `2560x1440`).
- **Video / Audio Mastering:** `libx264`, `-crf 17`, `yuv420p`, `aac 192k`, `+faststart`, EBU R128 `-14 LUFS`, `TP=-1.5`, non-silent verified via `make_qa_sheet.py`.

## Failure Modes & Mitigations
| # | Failure Mode | Trigger | Mitigation |
|---|--------------|---------|------------|
| 1 | Missing runtime binary | `ffmpeg`, `node`, or Playwright absent | Run `check_setup.py --fix-hints` before execution; fail fast with exact install command |
| 2 | Wrong `SKILL_DIR` resolution | Fresh project root has no local scripts | Resolve `.agents/skills/<name>` -> `~/.gemini/config/skills/<name>` -> `./<name>`; read `.xhigh_origin` |
| 3 | Blank or clipped graphic render | Missing font, bad overflow, or 0px asset | Run `render_graphic.mjs` PNG IHDR size check (>20KB, exact 2x px) + `visual_qa.mjs` overflow/error gate |
| 4 | Silent or black-frame video export | Missing audio stream or broken trim filter | Run `probe_media.py` on both video+audio streams and enforce `make_qa_sheet.py` `volumedetect` + `blackdetect` |
| 5 | Secret leak or injection regression | Hardcoded key, `shell=True`, raw SQL concat | Block commits unless `security_audit.py` exits `0` with zero HIGH/CRITICAL findings |
| 6 | Cross-platform path & space bugs | Filenames containing spaces or POSIX/Win diffs | Use `pathlib.Path` and argument-list `subprocess.run` (never unquoted shell strings) |

## Executable Verification Contract
```bash
python3 scripts/check_setup.py --json
python3 opus-xhigh-architect/scripts/spec_linter.py PLAN.md
python3 carbon-xhigh-engineer/scripts/security_audit.py .
python3 carbon-xhigh-engineer/scripts/loop_gate.py .
```
Expected exit code: `0` with visible `[PASS]` lines and real artifact proof (`ls -lh`, PNG dimensions, `ffprobe` streams, or passing QA report).
