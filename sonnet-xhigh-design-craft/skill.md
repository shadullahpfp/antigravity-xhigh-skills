---
name: sonnet-xhigh-design-craft
description: High-design craft toolkit for rendering graphics and visual QA
---
# Sonnet High-Design Craft Skill

## Preflight
Run setup verification before executing rendering or visual QA pipelines:
```bash
python3 scripts/check_setup.py
```

## CLI Commands
### Render Graphic
```bash
node scripts/render_graphic.mjs <preset> <url> <output>
```
Presets available:
- `ig-portrait` (1080x1350)
- `ig-reel` (1080x1920)
- `yt-thumb` (1280x720)
- `slide` (1920x1080)

### Visual QA
```bash
node scripts/visual_qa.mjs <url>
```
