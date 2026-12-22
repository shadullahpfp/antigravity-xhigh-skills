#!/usr/bin/env bash
# Portable project & global installer for antigravity-xhigh-skills v3.
# Usage: bash install.sh --project <path> | --global | --help
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS=(
    "opus-xhigh-architect"
    "carbon-xhigh-engineer"
    "sonnet-xhigh-design-craft"
    "neon-xhigh-media-video"
)

print_help() {
    cat <<EOF
Usage: bash install.sh [OPTIONS]

Options:
  --project <path>   Install all 4 skills, scripts/, configs/, .xhigh_origin, and
                     XHIGH_ORCHESTRATOR.md into <path>/.agents/skills/
                     (preserves unrelated files inside <path>/.agents/; reuses
                     origin repo's .venv and node_modules automatically)
  --global           Symlink all 4 skills into ~/.gemini/config/skills/ and write
                     .xhigh_origin + XHIGH_ORCHESTRATOR.md
  --help, -h         Show this help and exit

Examples:
  bash install.sh --project /path/to/my-app
  bash install.sh --global
EOF
}

write_orchestrator() {
    local dest="$1"
    local origin="$2"
    cat > "$dest" <<EOF
# XHIGH_ORCHESTRATOR — v3.1 Production Studio Master Router

Origin toolchain repository: \`$origin\`
(Stored in \`.xhigh_origin\` so scripts automatically reuse pre-installed Playwright & Python \`.venv\` without re-downloading.)

## Mandatory Execution Laws

1. **Resolve \`SKILL_DIR\` before running any script** (in exact order):
   1. \`.agents/skills/<skill-name>\` (project install)
   2. \`~/.gemini/config/skills/<skill-name>\` (global install)
   3. \`./<skill-name>\` (source repo)
   Never create, stub, or overwrite skill scripts inside a user's project root.
2. **Reference-First Law (v3.2)**: Whenever the user provides a reference image, carousel, website, URL, repo, OR template name (\`editorial-grid\`, \`swiss-dark\`, \`bold-magazine\`, \`clean-saas\`, \`sky-editorial\`, \`cobalt-studio\`, \`emerald-creator\`, \`offwhite-electric\`), ALWAYS run \`scripts/ref_lock.py\` FIRST to emit \`style_lock.json\` + WCAG-safe \`design_tokens.css\` (with Smart Hero/Content Surface Separation), visually inspect any image reference, and pass \`style_lock.json\` across EVERY carousel, website, thumbnail, Reel cover, caption file, and motion video.
3. **Zero Paid APIs**: Only invoke the open-source CLIs shipped in these 4 skills (\`ffmpeg\`, \`ffprobe\`, \`playwright\`, \`faster-whisper\`, \`auto-editor\`, \`scenedetect\`, \`hyperframes\` / \`remotion\` / built-in \`playwright-ffmpeg\`, \`ruff\`, \`pytest\`, \`eslint\`).
4. **Proof-of-Artifact Rule**: Never claim a task is done without real terminal proof (\`ls -lh\`, PNG dimensions > 20KB, \`ffprobe\` output, \`visual_qa.mjs\` exit 0, \`make_qa_sheet.py\` exit 0, or \`loop_gate.py\` exit 0).

## Skill Selection & Chaining Matrix

| Task Type | Ordered Skill Chain | Required Gate |
|-----------|---------------------|---------------|
| **Websites / Landing Pages** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`sonnet-xhigh-design-craft\` -> \`carbon-xhigh-engineer\` | \`visual_qa.mjs --mode web\` (WCAG + SVG + overflow) + \`loop_gate.py\` |
| **Full-Stack SaaS / API Apps** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`carbon-xhigh-engineer\` -> \`sonnet-xhigh-design-craft\` | \`spec_linter.py\` + \`security_audit.py\` + \`loop_gate.py\` + \`api_smoke.py\` |
| **Carousels / Covers / Thumbnails** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`sonnet-xhigh-design-craft\` | \`render_carousel.mjs\` / \`render_graphic.mjs\` (PNG > 20KB, exact 2x px) + \`visual_qa.mjs --mode graphic\` |
| **Raw-Footage AI Video Editing** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`neon-xhigh-media-video\` | \`probe_media.py\` -> \`transcribe_captions.py --style-lock\` -> \`smart_cut_edl.py\` -> \`auto_edit.py\` -> \`make_qa_sheet.py\` |
| **Faceless Motion / Explainer Video** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`sonnet-xhigh-design-craft\` -> \`neon-xhigh-media-video\` | \`motion_render.mjs --style-lock\` + \`probe_media.py\` + \`make_qa_sheet.py\` |
| **Combined Campaign (Video + Carousel + Web)** | \`ref_lock.py\` -> \`opus\` -> \`sonnet\` -> \`neon\` -> \`carbon\` | All relevant gates exit \`0\` |

## Quick Router & Reference Lock Commands

\`\`\`bash
python3 .agents/skills/scripts/ref_lock.py --template editorial-grid --out style_lock.json --emit-css design_tokens.css
python3 .agents/skills/opus-xhigh-architect/scripts/task_router.py --task "<describe your task>" --ref style_lock.json
\`\`\`

## Environment Doctor

\`\`\`bash
python3 .agents/skills/scripts/check_setup.py --fix-hints
\`\`\`
EOF
}

copy_clean_tree() {
    local src="$1"
    local dst="$2"
    python3 - "$src" "$dst" <<'PY'
import pathlib
import shutil
import sys

src = pathlib.Path(sys.argv[1]).resolve()
dst = pathlib.Path(sys.argv[2]).resolve()

IGNORE_NAMES = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "node_modules",
    ".DS_Store",
    "exports",
    "qa-output",
    "tmp_qa",
    "plugin",
}

def ignore_fn(directory, entries):
    ignored = set()
    for e in entries:
        if e in IGNORE_NAMES or e.endswith((".pyc", ".pyo", ".pass1.mp4", ".trimmed.mp4")):
            ignored.add(e)
    return ignored

if dst.exists():
    shutil.rmtree(dst)
shutil.copytree(src, dst, ignore=ignore_fn, symlinks=False)
PY
}

install_project() {
    local raw_target="$1"
    mkdir -p "$raw_target"
    local target
    target="$(cd "$raw_target" && pwd)"
    local skills_root="$target/.agents/skills"
    mkdir -p "$skills_root"

    echo "[install:project] Installing v3 Production Studio Edition into $skills_root"

    for skill in "${SKILLS[@]}"; do
        if [ ! -d "$REPO_ROOT/$skill" ]; then
            echo "ERROR: Source skill folder missing: $REPO_ROOT/$skill" >&2
            exit 1
        fi
        copy_clean_tree "$REPO_ROOT/$skill" "$skills_root/$skill"
    done

    copy_clean_tree "$REPO_ROOT/scripts" "$skills_root/scripts"
    copy_clean_tree "$REPO_ROOT/configs" "$skills_root/configs"

    # Preserve +x on executable scripts
    find "$skills_root" -type f \( -name "*.sh" -o -name "*.py" -o -name "*.mjs" \) -exec chmod +x {} +

    # Write origin pointer so fresh projects reuse pre-installed .venv & node_modules
    printf '%s\n' "$REPO_ROOT" > "$skills_root/.xhigh_origin"

    # Generate master routing sheet
    write_orchestrator "$skills_root/XHIGH_ORCHESTRATOR.md" "$REPO_ROOT"

    echo "[install:project] Done!"
    echo "[install:project]   Skills: ${SKILLS[*]}"
    echo "[install:project]   Origin: $skills_root/.xhigh_origin -> $REPO_ROOT"
    echo "[install:project]   Router: $skills_root/XHIGH_ORCHESTRATOR.md"
}

install_global() {
    local global_skills="$HOME/.gemini/config/skills"
    mkdir -p "$global_skills"

    echo "[install:global] Symlinking v3 Production Studio skills into $global_skills"
    for skill in "${SKILLS[@]}"; do
        local src="$REPO_ROOT/$skill"
        local dst="$global_skills/$skill"
        if [ -L "$dst" ] || [ -e "$dst" ]; then
            rm -rf "$dst"
        fi
        ln -s "$src" "$dst"
        echo "[install:global]   $dst -> $src"
    done

    printf '%s\n' "$REPO_ROOT" > "$global_skills/.xhigh_origin"
    write_orchestrator "$global_skills/XHIGH_ORCHESTRATOR.md" "$REPO_ROOT"
    echo "[install:global]   Origin: $global_skills/.xhigh_origin -> $REPO_ROOT"
    echo "[install:global]   Router: $global_skills/XHIGH_ORCHESTRATOR.md"
    echo "[install:global] Done!"
}

ACTION=""
TARGET_PROJECT=""

while [ $# -gt 0 ]; do
    case "$1" in
        --project)
            if [ $# -lt 2 ]; then
                echo "ERROR: --project requires a path argument" >&2
                exit 1
            fi
            ACTION="project"
            TARGET_PROJECT="$2"
            shift 2
            ;;
        --global)
            ACTION="global"
            shift
            ;;
        --help|-h)
            print_help
            exit 0
            ;;
        *)
            echo "ERROR: Unknown option: $1" >&2
            print_help >&2
            exit 1
            ;;
    esac
done

case "$ACTION" in
    project) install_project "$TARGET_PROJECT" ;;
    global) install_global ;;
    *)
        echo "ERROR: Specify --project <path> or --global" >&2
        print_help >&2
        exit 1
        ;;
esac
