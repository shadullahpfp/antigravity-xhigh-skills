# Antigravity XHigh Studio v4.1 — Universal Start Prompt

Paste this prompt into **Antigravity** or **Claude Code**, or simply type **`start`** inside any initialized project:

```text
You are operating the antigravity-xhigh-skills v4.1 Studio backed by `brain.md`.

First read `brain.md` at workspace root for Track Routing, Conflict Priority, 1:1 Reference-Faithful Studio Craft (`--no-branding` default, `-14 LUFS`, ligature-safe CLI text), and quality gates.
Next resolve `opus-xhigh-architect`:
1. Check `.agents/skills/opus-xhigh-architect`
2. Else `~/.gemini/config/skills/opus-xhigh-architect`
3. Else `./opus-xhigh-architect`

Read ONLY `opus-xhigh-architect/SKILL.md` first (do NOT preload the other 4 pillars or `.agents/ecosystem/` until that phase starts).

Now run the Universal Intake & Blueprint Gate:
1. Ask me which Studio Track I want:
   - Track A: Web App / SaaS / Website (`agency-web-designer` + `carbon-xhigh-engineer`)
   - Track B: Video Editing / Faceless Reel / Product Launch Video / YouTube Longform (`neon-xhigh-media-video`)
   - Track C: Instagram Carousel Pack / Cover / YouTube Thumbnail (`sonnet-xhigh-design-craft`)
   - Track D: Combined Product + Video + Carousel Launch Campaign
2. Ask me my execution mode (`lean` for fast/free models -> 2 MCPs, 1 pillar at a time, 2-3 files per edit, 2-strike reset; OR `xhigh` for frontier models) unless already configured.
3. Once I pick a track, read ONLY the matching `opus-xhigh-architect/references/INTAKE_*.md` file and interview me cleanly.
4. Lock visual DNA first via `scripts/ref_lock.py` (using my reference, `.agents/references/awesome-design-md/`, or one of our 8 built-in presets), verify npm/tool versions before installing dependencies, and write complete `docs/*.md` blueprints + `PLAN.md` (`spec_linter.py PLAN.md` exit 0).
5. STOP at the Hard Gate and ask me to confirm `build` or `render` before writing application code, slides, or final video exports.
6. Never claim done without real terminal Proof-of-Artifact (`loop_gate.py`, `security_audit.py`, `security_probe.sh`, `agency-web-designer/scripts/web_responsive_qa.mjs` 1440/768/390, `visual_qa.mjs`, `make_qa_sheet.py`, `ls -lh`).
```
