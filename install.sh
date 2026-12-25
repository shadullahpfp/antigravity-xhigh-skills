#!/usr/bin/env bash
# Portable model-adaptive installer for antigravity-xhigh-skills v4.0 (5 Core Pillars + 25-Tool Ecosystem).
# Usage:
#   ./install.sh --mode lean|xhigh [--ecosystem lean|full|none] [--target <dir>] [--dry-run] [--skip-mcp]
#   ./install.sh --project <path> | --global | --help
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS=(
    "opus-xhigh-architect"
    "agency-web-designer"
    "carbon-xhigh-engineer"
    "sonnet-xhigh-design-craft"
    "neon-xhigh-media-video"
)

MODE="xhigh"
MODE_EXPLICIT=0
ECOSYSTEM_MODE=""
ACTION=""
TARGET_DIR="."
DRY_RUN=0
SKIP_MCP=0

print_help() {
    cat <<EOF
Usage: ./install.sh [OPTIONS]

v4.0 Model-Adaptive Modes:
  --mode <lean|xhigh>       Configure execution profile & MCP pack:
                            - lean  : fast/free models (2 MCPs: context7 + chrome-devtools; default --ecosystem lean)
                            - xhigh : frontier models (full MCP stack; default --ecosystem full)
  --ecosystem <lean|full|none>
                            Sync external open-source skills into .agents/ecosystem/
                            (defaults: lean -> 7 core repos, xhigh -> 25 tools, legacy --project -> none)
  --target <dir>            Project directory to initialize (default: current directory '.')
  --dry-run                 Preview all file, skill, ecosystem, and MCP actions without modifying disk
  --skip-mcp                Skip configuring ~/.gemini/antigravity/mcp_config.json

Compatibility / Global Options:
  --project <path>          Install into <path>/.agents/skills/ (implies --target <path>, skips MCP/ecosystem unless set)
  --global                  Symlink all 5 skills into ~/.gemini/config/skills/
  --help, -h                Show this help and exit

Examples:
  ./install.sh --mode lean --target /path/to/my-app
  ./install.sh --mode xhigh --ecosystem lean --target /path/to/my-app
  ./install.sh --mode lean --dry-run
EOF
}

write_orchestrator() {
    local dest="$1"
    local origin="$2"
    local mode="$3"
    local eco="$4"
    cat > "$dest" <<EOF
# XHIGH_ORCHESTRATOR — v4.0 Model-Adaptive 5-Pillar Studio Router

Origin toolchain repository: \`$origin\`
Default installed mode: \`$mode\` | Ecosystem tier: \`$eco\`
(Stored in \`.xhigh_origin\` so scripts reuse pre-installed Playwright & Python \`.venv\` automatically.)

## Universal \`start\` Entry & Mandatory Laws

1. **Trigger on \`start\` or \`START_PROMPT.md\`**: Load \`opus-xhigh-architect/SKILL.md\` first (do not preload all 5 skills in \`lean\` mode), run Track Selection, load ONLY the matching \`references/INTAKE_*.md\`, and lock complete \`docs/*.md\` blueprints + \`PLAN.md\` BEFORE coding, designing, or rendering.
2. **Resolve \`SKILL_DIR\` in exact order**:
   1. \`.agents/skills/<skill-name>\` (project install)
   2. \`~/.gemini/config/skills/<skill-name>\` (global install)
   3. \`./<skill-name>\` (source repo)
   Never create, stub, or overwrite skill scripts inside a user project root.
3. **Model-Adaptive Guardrails (\`$mode\`)**:
   - \`lean\`: strictly \`2\` MCPs (\`context7\`, \`chrome-devtools\`), \`1\` pillar at a time, \`2–3\` file edits per turn, lazy-load \`.agents/ecosystem/<category>/\` only during that active phase, mandatory **2-Strike Reset** (stop guessing after 2 identical errors -> run guardrail scripts + \`context7\`).
   - \`xhigh\`: full MCP stack + parallel pillar verification.
4. **Reference-First Law**: Run \`scripts/ref_lock.py\` FIRST on any reference image/URL/HTML or one of the 8 presets (\`sky-editorial\`, \`cobalt-studio\`, \`emerald-creator\`, \`offwhite-electric\`, \`editorial-grid\`, \`swiss-dark\`, \`bold-magazine\`, \`clean-saas\`), and propagate \`style_lock.json\` to every web page, carousel, caption file, and video.
5. **Proof-of-Artifact Rule**: Never claim done without terminal proof (\`pkg_version_gate.mjs\`, \`security_audit.py\`, \`loop_gate.py\`, \`security_probe.sh\`, \`web_responsive_qa.mjs\`, \`visual_qa.mjs\`, \`make_qa_sheet.py\`, \`ls -lh\`).

## 5-Pillar Routing Matrix

| Track | Ordered Skill Chain | Required Gate |
|---|---|---|
| **Websites / Web Apps** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`agency-web-designer\` + \`carbon-xhigh-engineer\` | Deep \`docs/\` lock -> \`pkg_version_gate.mjs\` -> \`loop_gate.py\` -> \`security_audit.py\` + \`security_probe.sh\` -> \`agency-web-designer/scripts/web_responsive_qa.mjs\` (1440/768/390) |
| **Carousels / Covers / Thumbnails** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`sonnet-xhigh-design-craft\` | \`INTAKE_GRAPHICS.md\` -> \`render_carousel.mjs\` / \`render_graphic.mjs\` (2x PNG > 20KB) -> \`visual_qa.mjs --mode graphic\` |
| **Video / Motion Studio (4 Modes)** | \`ref_lock.py\` -> \`opus-xhigh-architect\` -> \`neon-xhigh-media-video\` (+ \`sonnet\` for launch reels) | \`docs/VIDEO_BLUEPRINT.md\` + \`docs/edl.json\` -> \`probe_media.py\` + \`make_qa_sheet.py\` (\`-14 LUFS\`, \`yuv420p\`) |
EOF
}

write_start_router_rule() {
    local dest="$1"
    local mode="$2"
    mkdir -p "$(dirname "$dest")"
    cat > "$dest" <<EOF
# Antigravity XHigh Studio v4.0 Start Router Rule (5 Pillars)

- Default Studio Mode: \`$mode\`
- When the user types **\`start\`** (or pastes \`START_PROMPT.md\`), immediately resolve \`opus-xhigh-architect\`:
  1. \`.agents/skills/opus-xhigh-architect\`
  2. \`~/.gemini/config/skills/opus-xhigh-architect\`
  3. \`./opus-xhigh-architect\`
- Follow \`opus-xhigh-architect/SKILL.md\`: present Studio Track Selection (Web App/Website via \`agency-web-designer\`, Video Studio via \`neon-xhigh-media-video\`, Carousels/Graphics via \`sonnet-xhigh-design-craft\`, Engineering via \`carbon-xhigh-engineer\`), lazy-load ONLY the matching \`references/INTAKE_*.md\` protocol + \`.agents/ecosystem/<category>/\`, run \`scripts/ref_lock.py\`, lock \`docs/*.md\` blueprints + \`PLAN.md\`, and **WAIT** for user confirmation (\`build\` or \`render\`) before writing source code or rendering media.
- In \`lean\` mode: restrict active MCP usage to \`context7\` and \`chrome-devtools\`, keep edits to 2–3 files per turn, and enforce the 2-Strike Reset.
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

print_launch_checklist() {
    local target_label="$1"
    local mode="$2"
    local eco="$3"
    cat <<EOF

=== Launch Checklist (v4.0 5-Pillar Studio | mode=$mode | ecosystem=$eco) ===
  1. Open $target_label in Antigravity or Claude Code.
  2. Type 'start' (or paste START_PROMPT.md) and pick Web App, Video Studio, Graphics Pack, or Combined Campaign.
  3. Verify setup anytime with: python3 .agents/skills/scripts/check_setup.py --fix-hints
EOF
}

resolve_defaults() {
    if [ -z "$ECOSYSTEM_MODE" ]; then
        if [ "$MODE_EXPLICIT" -eq 1 ]; then
            if [ "$MODE" = "lean" ]; then
                ECOSYSTEM_MODE="lean"
            else
                ECOSYSTEM_MODE="full"
            fi
        else
            ECOSYSTEM_MODE="none"
        fi
    fi
}

install_project() {
    local raw_target="$1"
    if [ "$DRY_RUN" -eq 1 ]; then
        local abs_preview
        abs_preview="$(cd "$raw_target" 2>/dev/null && pwd || echo "$raw_target")"
        echo "[DRY-RUN] Mode=$MODE | Ecosystem=$ECOSYSTEM_MODE | Target=$abs_preview"
        echo "[DRY-RUN]   Would install 5 skills (${SKILLS[*]}) + scripts/ + configs/ -> $abs_preview/.agents/skills/"
        echo "[DRY-RUN]   Would write $abs_preview/.agents/rules/start-router.md (type 'start' router)"
        if [ "$abs_preview" != "$REPO_ROOT" ]; then
            echo "[DRY-RUN]   Would copy START_PROMPT.md -> $abs_preview/START_PROMPT.md"
        fi
        echo "[DRY-RUN]   Would write .xhigh_origin -> $REPO_ROOT and XHIGH_ORCHESTRATOR.md"
        if [ "$SKIP_MCP" -eq 0 ]; then
            python3 "$REPO_ROOT/scripts/mcp_doctor.py" --mode "$MODE" --dry-run
        else
            echo "[DRY-RUN]   --skip-mcp active: MCP config unchanged."
        fi
        if [ "$ECOSYSTEM_MODE" != "none" ]; then
            python3 "$REPO_ROOT/scripts/sync_ecosystem.py" --mode "$ECOSYSTEM_MODE" --target-root "$abs_preview" --dry-run
        else
            echo "[DRY-RUN]   --ecosystem none: ecosystem sync skipped."
        fi
        python3 "$REPO_ROOT/scripts/validate_skills.py" --root "$REPO_ROOT" --skills "${SKILLS[@]}"
        print_launch_checklist "$abs_preview" "$MODE" "$ECOSYSTEM_MODE"
        return 0
    fi

    mkdir -p "$raw_target"
    local target
    target="$(cd "$raw_target" && pwd)"
    local skills_root="$target/.agents/skills"
    mkdir -p "$skills_root"

    echo "[install:project] Installing v4.0 5-Pillar Studio (mode=$MODE, ecosystem=$ECOSYSTEM_MODE) into $skills_root"

    for skill in "${SKILLS[@]}"; do
        if [ ! -d "$REPO_ROOT/$skill" ]; then
            echo "ERROR: Source skill folder missing: $REPO_ROOT/$skill" >&2
            exit 1
        fi
        copy_clean_tree "$REPO_ROOT/$skill" "$skills_root/$skill"
    done

    copy_clean_tree "$REPO_ROOT/scripts" "$skills_root/scripts"
    copy_clean_tree "$REPO_ROOT/configs" "$skills_root/configs"

    find "$skills_root" -type f \( -name "*.sh" -o -name "*.py" -o -name "*.mjs" \) -exec chmod +x {} +

    printf '%s\n' "$REPO_ROOT" > "$skills_root/.xhigh_origin"
    write_orchestrator "$skills_root/XHIGH_ORCHESTRATOR.md" "$REPO_ROOT" "$MODE" "$ECOSYSTEM_MODE"
    write_start_router_rule "$target/.agents/rules/start-router.md" "$MODE"

    if [ "$target" != "$REPO_ROOT" ] && [ -f "$REPO_ROOT/START_PROMPT.md" ]; then
        cp "$REPO_ROOT/START_PROMPT.md" "$target/START_PROMPT.md"
    fi

    if [ "$SKIP_MCP" -eq 0 ]; then
        python3 "$REPO_ROOT/scripts/mcp_doctor.py" --mode "$MODE"
    fi
    if [ "$ECOSYSTEM_MODE" != "none" ]; then
        python3 "$REPO_ROOT/scripts/sync_ecosystem.py" --mode "$ECOSYSTEM_MODE" --target-root "$target"
    fi
    python3 "$REPO_ROOT/scripts/validate_skills.py" --root "$skills_root" --skills "${SKILLS[@]}"

    echo "[install:project] Done!"
    echo "[install:project]   Skills: ${SKILLS[*]}"
    echo "[install:project]   Rule:   $target/.agents/rules/start-router.md"
    echo "[install:project]   Origin: $skills_root/.xhigh_origin -> $REPO_ROOT"
    print_launch_checklist "$target" "$MODE" "$ECOSYSTEM_MODE"
}

install_global() {
    local global_skills="$HOME/.gemini/config/skills"
    local global_rules="$HOME/.gemini/config/rules"
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] Mode=$MODE | Ecosystem=$ECOSYSTEM_MODE | Global symlink install -> $global_skills"
        for skill in "${SKILLS[@]}"; do
            echo "[DRY-RUN]   $global_skills/$skill -> $REPO_ROOT/$skill"
        done
        echo "[DRY-RUN]   Would write $global_rules/start-router.md"
        if [ "$SKIP_MCP" -eq 0 ]; then
            python3 "$REPO_ROOT/scripts/mcp_doctor.py" --mode "$MODE" --dry-run
        fi
        python3 "$REPO_ROOT/scripts/validate_skills.py" --root "$REPO_ROOT" --skills "${SKILLS[@]}"
        print_launch_checklist "$global_skills" "$MODE" "$ECOSYSTEM_MODE"
        return 0
    fi

    mkdir -p "$global_skills"
    echo "[install:global] Symlinking v4.0 5-Pillar skills (mode=$MODE) into $global_skills"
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
    write_orchestrator "$global_skills/XHIGH_ORCHESTRATOR.md" "$REPO_ROOT" "$MODE" "$ECOSYSTEM_MODE"
    write_start_router_rule "$global_rules/start-router.md" "$MODE"

    if [ "$SKIP_MCP" -eq 0 ]; then
        python3 "$REPO_ROOT/scripts/mcp_doctor.py" --mode "$MODE"
    fi
    python3 "$REPO_ROOT/scripts/validate_skills.py" --root "$REPO_ROOT"
    print_launch_checklist "~/.gemini/config/skills" "$MODE" "$ECOSYSTEM_MODE"
}

while [ $# -gt 0 ]; do
    case "$1" in
        --mode)
            if [ $# -lt 2 ]; then
                echo "ERROR: --mode requires 'lean' or 'xhigh'" >&2
                exit 1
            fi
            case "$2" in
                lean|xhigh) MODE="$2"; MODE_EXPLICIT=1 ;;
                *) echo "ERROR: Invalid --mode '$2' (expected lean or xhigh)" >&2; exit 1 ;;
            esac
            if [ -z "$ACTION" ]; then
                ACTION="project"
            fi
            shift 2
            ;;
        --ecosystem)
            if [ $# -lt 2 ]; then
                echo "ERROR: --ecosystem requires 'lean', 'full', or 'none'" >&2
                exit 1
            fi
            case "$2" in
                lean|full|none) ECOSYSTEM_MODE="$2" ;;
                *) echo "ERROR: Invalid --ecosystem '$2' (expected lean, full, or none)" >&2; exit 1 ;;
            esac
            shift 2
            ;;
        --target)
            if [ $# -lt 2 ]; then
                echo "ERROR: --target requires a directory path" >&2
                exit 1
            fi
            ACTION="${ACTION:-project}"
            TARGET_DIR="$2"
            shift 2
            ;;
        --project)
            if [ $# -lt 2 ]; then
                echo "ERROR: --project requires a path argument" >&2
                exit 1
            fi
            ACTION="project"
            TARGET_DIR="$2"
            if [ "$MODE_EXPLICIT" -eq 0 ]; then
                SKIP_MCP=1
            fi
            shift 2
            ;;
        --global)
            ACTION="global"
            if [ "$MODE_EXPLICIT" -eq 0 ]; then
                SKIP_MCP=1
            fi
            shift
            ;;
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        --skip-mcp)
            SKIP_MCP=1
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

resolve_defaults

case "$ACTION" in
    project) install_project "$TARGET_DIR" ;;
    global) install_global ;;
    *)
        echo "ERROR: Specify --mode <lean|xhigh>, --project <path>, or --global" >&2
        print_help >&2
        exit 1
        ;;
esac
