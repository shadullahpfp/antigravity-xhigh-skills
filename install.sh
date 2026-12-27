#!/usr/bin/env bash
# Portable model-adaptive installer for antigravity-xhigh-skills v4.1 (5 Core Pillars + brain.md Router + 25-Tool Ecosystem).
# Usage:
#   ./install.sh --target <dir> [--preset all|video|web|design|core] [--mode lean|xhigh] [--ecosystem lean|full|none] [--dry-run] [--skip-mcp]
#   ./install.sh --target <dir> --uninstall [--dry-run]
#   ./install.sh --project <path> | --global | --help
# Remote one-line install:
#   curl -fsSL https://raw.githubusercontent.com/shadullahpfp/antigravity-xhigh-skills/main/install.sh | bash -s -- --target . --preset all
set -euo pipefail

ORIG_ARGS=("$@")
REMOTE_REPO_URL="https://github.com/shadullahpfp/antigravity-xhigh-skills.git"

SCRIPT_SOURCE="${BASH_SOURCE[0]-}"
if [ -n "$SCRIPT_SOURCE" ] && [ -f "$SCRIPT_SOURCE" ]; then
    REPO_ROOT="$(cd "$(dirname "$SCRIPT_SOURCE")" && pwd)"
else
    REPO_ROOT="$(pwd)"
fi

ALL_SKILLS=(
    "opus-xhigh-architect"
    "agency-web-designer"
    "carbon-xhigh-engineer"
    "sonnet-xhigh-design-craft"
    "neon-xhigh-media-video"
)
SKILLS=("${ALL_SKILLS[@]}")

PRESET="all"
MODE="xhigh"
MODE_EXPLICIT=0
ECOSYSTEM_MODE=""
ACTION=""
TARGET_DIR="."
DRY_RUN=0
SKIP_MCP=0
UNINSTALL=0

print_help() {
    cat <<EOF
Usage: ./install.sh [OPTIONS]

v4.1 Options:
  --target <dir>            Project workspace to initialize or uninstall (default: '.')
  --preset <name>           Skill bundle to install:
                            - all    : all 5 core pillars (default)
                            - core   : opus-xhigh-architect + carbon-xhigh-engineer
                            - web    : core + agency-web-designer
                            - design : web + sonnet-xhigh-design-craft
                            - video  : core + neon-xhigh-media-video
  --mode <lean|xhigh>       Configure execution profile & MCP pack:
                            - lean   : fast/free models (2 MCPs: context7 + chrome-devtools; default --ecosystem lean)
                            - xhigh  : frontier models (full MCP stack; default --ecosystem full)
  --ecosystem <lean|full|none>
                            Sync external open-source skills into .agents/ecosystem/
  --uninstall               Cleanly remove installed skills, brain.md, rules, and AGENTS.md block without touching user code
  --dry-run                 Preview all file, skill, brain.md, ecosystem, and MCP actions without modifying disk
  --skip-mcp                Skip configuring ~/.gemini/antigravity/mcp_config.json

Compatibility / Global Options:
  --project <path>          Install into <path>/.agents/skills/ (implies --target <path>)
  --global                  Symlink selected skills + brain.md into ~/.gemini/config/skills/
  --help, -h                Show this help and exit

Examples:
  ./install.sh --target /path/to/my-app --preset all
  ./install.sh --mode lean --target /path/to/my-app
  ./install.sh --target /path/to/my-app --preset video
  ./install.sh --target /path/to/my-app --uninstall
  ./install.sh --dry-run
EOF
}

resolve_preset_skills() {
    case "$PRESET" in
        all)
            SKILLS=("opus-xhigh-architect" "agency-web-designer" "carbon-xhigh-engineer" "sonnet-xhigh-design-craft" "neon-xhigh-media-video")
            ;;
        core)
            SKILLS=("opus-xhigh-architect" "carbon-xhigh-engineer")
            ;;
        web)
            SKILLS=("opus-xhigh-architect" "agency-web-designer" "carbon-xhigh-engineer")
            ;;
        design)
            SKILLS=("opus-xhigh-architect" "agency-web-designer" "carbon-xhigh-engineer" "sonnet-xhigh-design-craft")
            ;;
        video)
            SKILLS=("opus-xhigh-architect" "carbon-xhigh-engineer" "neon-xhigh-media-video")
            ;;
        *)
            echo "ERROR: Invalid --preset '$PRESET' (expected all|video|web|design|core)" >&2
            exit 1
            ;;
    esac
}

write_orchestrator() {
    local dest="$1"
    local origin="$2"
    local mode="$3"
    local eco="$4"
    cat > "$dest" <<EOF
# XHIGH_ORCHESTRATOR — v4.1 Model-Adaptive Studio Router

Origin toolchain repository: \`$origin\`
Default installed mode: \`$mode\` | Preset: \`$PRESET\` | Ecosystem tier: \`$eco\`
(Stored in \`.xhigh_origin\` so scripts reuse pre-installed Playwright & Python \`.venv\` automatically.)

## Universal \`start\` Entry & Mandatory Laws

1. **Read \`brain.md\` First**: Follow repository root \`brain.md\` for Track Routing, Conflict Priority Hierarchy, 1:1 Reference-Faithful Studio Craft (\`--no-branding\` default, \`-14 LUFS\`, ligature-safe CLI rendering), and pre-commit quality gates.
2. **Trigger on \`start\` or \`START_PROMPT.md\`**: Load \`opus-xhigh-architect/SKILL.md\` first (do not preload all skills in \`lean\` mode), run Track Selection, load ONLY matching \`references/INTAKE_*.md\`, and lock \`docs/*.md\` blueprints + \`PLAN.md\` BEFORE coding, designing, or rendering.
3. **Resolve \`SKILL_DIR\` in exact order**:
   1. \`.agents/skills/<skill-name>\` (project install)
   2. \`~/.gemini/config/skills/<skill-name>\` (global install)
   3. \`./<skill-name>\` (source repo)
   Never create, stub, or overwrite skill scripts inside a user project root.
4. **Proof-of-Artifact Rule**: Never claim done without terminal proof (\`pkg_version_gate.mjs\`, \`security_audit.py\`, \`loop_gate.py\`, \`security_probe.sh\`, \`web_responsive_qa.mjs\`, \`visual_qa.mjs\`, \`make_qa_sheet.py\`, \`ls -lh\`).
EOF
}

write_start_router_rule() {
    local dest="$1"
    local mode="$2"
    mkdir -p "$(dirname "$dest")"
    cat > "$dest" <<EOF
# Antigravity XHigh Studio v4.1 Start Router Rule

- Default Studio Mode: \`$mode\` | Preset: \`$PRESET\`
- Always consult \`brain.md\` first for specialist skill routing, 1:1 Reference-Faithful Studio Craft (\`--no-branding\` default, \`-14 LUFS\`), and pre-commit quality gates.
- When the user types **\`start\`** (or pastes \`START_PROMPT.md\`), resolve \`opus-xhigh-architect\`:
  1. \`.agents/skills/opus-xhigh-architect\`
  2. \`~/.gemini/config/skills/opus-xhigh-architect\`
  3. \`./opus-xhigh-architect\`
- Follow \`opus-xhigh-architect/SKILL.md\`: run Track Selection, lazy-load ONLY the matching \`references/INTAKE_*.md\` protocol + \`.agents/ecosystem/<category>/\`, run \`scripts/ref_lock.py\`, lock \`docs/*.md\` blueprints + \`PLAN.md\`, and **WAIT** for user confirmation (\`build\` or \`render\`) before writing source code or rendering media.
EOF
}

upsert_agents_md() {
    local target="$1"
    local mode="$2"
    local preset="$3"
    local skills_csv="$4"
    python3 - "$target/AGENTS.md" "$mode" "$preset" "$skills_csv" <<'PY'
import pathlib, re, sys

agents_path = pathlib.Path(sys.argv[1])
mode, preset, skills_csv = sys.argv[2], sys.argv[3], sys.argv[4]

START = "<!-- ANTIGRAVITY-XHIGH-SKILLS:START -->"
END = "<!-- ANTIGRAVITY-XHIGH-SKILLS:END -->"
block = (
    f"{START}\n"
    "## Antigravity xHigh Studio (`brain.md` Cognitive Router)\n\n"
    "- Read [`brain.md`](./brain.md) first for intent classification, specialist routing, 1:1 Reference-Faithful Studio Craft (`--no-branding` default, `-14 LUFS`, ligature-safe `--flags`), and Pre-Commit Quality Gates.\n"
    f"- Installed preset: `{preset}` (`{mode}` mode) | Skills: `{skills_csv}` under `.agents/skills/`.\n"
    "- Resolve skills via `.agents/skills/<name>` -> `~/.gemini/config/skills/<name>` -> `./<name>`. Never copy skill scripts into project root.\n"
    f"{END}"
)

existing = agents_path.read_text(encoding="utf-8") if agents_path.exists() else ""
pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
if pattern.search(existing):
    updated = pattern.sub(block, existing)
else:
    sep = "\n\n" if existing.strip() else ""
    updated = (existing.rstrip() + sep + block + "\n") if existing.strip() else (block + "\n")
agents_path.write_text(updated, encoding="utf-8")
PY
}

remove_agents_md_block() {
    local target="$1"
    python3 - "$target/AGENTS.md" <<'PY'
import pathlib, re, sys

agents_path = pathlib.Path(sys.argv[1])
if not agents_path.is_file():
    raise SystemExit(0)
existing = agents_path.read_text(encoding="utf-8")
START = "<!-- ANTIGRAVITY-XHIGH-SKILLS:START -->"
END = "<!-- ANTIGRAVITY-XHIGH-SKILLS:END -->"
pattern = re.compile(r"\n*" + re.escape(START) + r".*?" + re.escape(END) + r"\n*", re.DOTALL)
cleaned = pattern.sub("\n\n", existing).strip()
if cleaned:
    agents_path.write_text(cleaned + "\n", encoding="utf-8")
else:
    agents_path.unlink()
PY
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

=== Launch Checklist (v4.1 Studio | preset=$PRESET | mode=$mode | ecosystem=$eco) ===
  1. Open $target_label in Antigravity or Claude Code (reads brain.md + AGENTS.md automatically).
  2. Type 'start' (or paste START_PROMPT.md) and pick Web App, Video Studio, Graphics Pack, or Combined Campaign.
  3. Verify setup anytime with: python3 .agents/skills/scripts/check_setup.py --fix-hints
EOF
}

resolve_defaults() {
    resolve_preset_skills
    if [ -z "$ACTION" ]; then
        ACTION="project"
    fi
    if [ "$MODE_EXPLICIT" -eq 0 ] && [ "$ACTION" = "project" ]; then
        SKIP_MCP=1
    fi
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

uninstall_project() {
    local raw_target="$1"
    local abs_target
    if [ ! -d "$raw_target" ]; then
        echo "[uninstall:project] Target directory does not exist: $raw_target (nothing to remove)"
        return 0
    fi
    abs_target="$(cd "$raw_target" && pwd)"
    local skills_root="$abs_target/.agents/skills"

    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] Would uninstall antigravity-xhigh-skills artifacts from $abs_target"
        echo "[DRY-RUN]   Would remove $skills_root/{${ALL_SKILLS[*]},scripts,configs,.xhigh_origin,XHIGH_ORCHESTRATOR.md,brain.md}"
        echo "[DRY-RUN]   Would remove $abs_target/.agents/rules/start-router.md and strip AGENTS.md marker block"
        return 0
    fi

    echo "[uninstall:project] Removing antigravity-xhigh-skills artifacts from $abs_target (preserving user files)..."
    for skill in "${ALL_SKILLS[@]}"; do
        rm -rf "$skills_root/$skill"
    done
    rm -rf "$skills_root/scripts" "$skills_root/configs"
    rm -f "$skills_root/.xhigh_origin" "$skills_root/XHIGH_ORCHESTRATOR.md" "$skills_root/brain.md"
    rm -f "$abs_target/.agents/rules/start-router.md"

    if [ "$abs_target" != "$REPO_ROOT" ]; then
        rm -f "$abs_target/brain.md" "$abs_target/START_PROMPT.md"
        remove_agents_md_block "$abs_target"
    fi

    rmdir "$abs_target/.agents/rules" 2>/dev/null || true
    rmdir "$skills_root" 2>/dev/null || true
    rmdir "$abs_target/.agents" 2>/dev/null || true
    echo "[uninstall:project] Cleanly uninstalled from $abs_target."
}

uninstall_global() {
    local global_skills="$HOME/.gemini/config/skills"
    local global_rules="$HOME/.gemini/config/rules"
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] Would remove global symlinks/files for (${ALL_SKILLS[*]}) from $global_skills and $global_rules/start-router.md"
        return 0
    fi
    echo "[uninstall:global] Removing symlinks & studio files from $global_skills..."
    for skill in "${ALL_SKILLS[@]}"; do
        rm -rf "$global_skills/$skill"
    done
    rm -f "$global_skills/.xhigh_origin" "$global_skills/XHIGH_ORCHESTRATOR.md" "$global_skills/brain.md"
    rm -f "$global_rules/start-router.md"
    echo "[uninstall:global] Cleanly uninstalled global links."
}

install_project() {
    local raw_target="$1"
    if [ "$DRY_RUN" -eq 1 ]; then
        local abs_preview
        abs_preview="$(cd "$raw_target" 2>/dev/null && pwd || echo "$raw_target")"
        echo "[DRY-RUN] Preset=$PRESET | Mode=$MODE | Ecosystem=$ECOSYSTEM_MODE | Target=$abs_preview"
        echo "[DRY-RUN]   Would install (${SKILLS[*]}) + scripts/ + configs/ + brain.md -> $abs_preview/.agents/skills/"
        echo "[DRY-RUN]   Would write $abs_preview/.agents/rules/start-router.md (type 'start' router)"
        if [ "$abs_preview" != "$REPO_ROOT" ]; then
            echo "[DRY-RUN]   Would copy brain.md, START_PROMPT.md & upsert idempotent AGENTS.md block -> $abs_preview/"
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

    echo "[install:project] Installing v4.1 Studio (preset=$PRESET, mode=$MODE, ecosystem=$ECOSYSTEM_MODE) into $skills_root"

    for skill in "${SKILLS[@]}"; do
        if [ ! -d "$REPO_ROOT/$skill" ]; then
            echo "ERROR: Source skill folder missing: $REPO_ROOT/$skill" >&2
            exit 1
        fi
        copy_clean_tree "$REPO_ROOT/$skill" "$skills_root/$skill"
    done

    copy_clean_tree "$REPO_ROOT/scripts" "$skills_root/scripts"
    copy_clean_tree "$REPO_ROOT/configs" "$skills_root/configs"
    cp "$REPO_ROOT/brain.md" "$skills_root/brain.md"

    find "$skills_root" -type f \( -name "*.sh" -o -name "*.py" -o -name "*.mjs" \) -exec chmod +x {} +

    printf '%s\n' "$REPO_ROOT" > "$skills_root/.xhigh_origin"
    write_orchestrator "$skills_root/XHIGH_ORCHESTRATOR.md" "$REPO_ROOT" "$MODE" "$ECOSYSTEM_MODE"
    write_start_router_rule "$target/.agents/rules/start-router.md" "$MODE"

    if [ "$target" != "$REPO_ROOT" ]; then
        cp "$REPO_ROOT/brain.md" "$target/brain.md"
        if [ -f "$REPO_ROOT/START_PROMPT.md" ]; then
            cp "$REPO_ROOT/START_PROMPT.md" "$target/START_PROMPT.md"
        fi
        upsert_agents_md "$target" "$MODE" "$PRESET" "${SKILLS[*]}"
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
    echo "[install:project]   Router: $target/brain.md + $target/.agents/rules/start-router.md"
    echo "[install:project]   Origin: $skills_root/.xhigh_origin -> $REPO_ROOT"
    print_launch_checklist "$target" "$MODE" "$ECOSYSTEM_MODE"
}

install_global() {
    local global_skills="$HOME/.gemini/config/skills"
    local global_rules="$HOME/.gemini/config/rules"
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] Preset=$PRESET | Mode=$MODE | Ecosystem=$ECOSYSTEM_MODE | Global symlink install -> $global_skills"
        for skill in "${SKILLS[@]}"; do
            echo "[DRY-RUN]   $global_skills/$skill -> $REPO_ROOT/$skill"
        done
        echo "[DRY-RUN]   Would symlink $global_skills/brain.md -> $REPO_ROOT/brain.md"
        echo "[DRY-RUN]   Would write $global_rules/start-router.md"
        if [ "$SKIP_MCP" -eq 0 ]; then
            python3 "$REPO_ROOT/scripts/mcp_doctor.py" --mode "$MODE" --dry-run
        fi
        python3 "$REPO_ROOT/scripts/validate_skills.py" --root "$REPO_ROOT" --skills "${SKILLS[@]}"
        print_launch_checklist "$global_skills" "$MODE" "$ECOSYSTEM_MODE"
        return 0
    fi

    mkdir -p "$global_skills"
    echo "[install:global] Symlinking v4.1 skills (preset=$PRESET, mode=$MODE) into $global_skills"
    for skill in "${SKILLS[@]}"; do
        local src="$REPO_ROOT/$skill"
        local dst="$global_skills/$skill"
        if [ -L "$dst" ] || [ -e "$dst" ]; then
            rm -rf "$dst"
        fi
        ln -s "$src" "$dst"
        echo "[install:global]   $dst -> $src"
    done

    ln -sf "$REPO_ROOT/brain.md" "$global_skills/brain.md"
    printf '%s\n' "$REPO_ROOT" > "$global_skills/.xhigh_origin"
    write_orchestrator "$global_skills/XHIGH_ORCHESTRATOR.md" "$REPO_ROOT" "$MODE" "$ECOSYSTEM_MODE"
    write_start_router_rule "$global_rules/start-router.md" "$MODE"

    if [ "$SKIP_MCP" -eq 0 ]; then
        python3 "$REPO_ROOT/scripts/mcp_doctor.py" --mode "$MODE"
    fi
    python3 "$REPO_ROOT/scripts/validate_skills.py" --root "$REPO_ROOT" --skills "${SKILLS[@]}"
    print_launch_checklist "~/.gemini/config/skills" "$MODE" "$ECOSYSTEM_MODE"
}

while [ $# -gt 0 ]; do
    case "$1" in
        --preset)
            if [ $# -lt 2 ]; then
                echo "ERROR: --preset requires all|video|web|design|core" >&2
                exit 1
            fi
            PRESET="$2"
            ACTION="${ACTION:-project}"
            shift 2
            ;;
        --mode)
            if [ $# -lt 2 ]; then
                echo "ERROR: --mode requires 'lean' or 'xhigh'" >&2
                exit 1
            fi
            case "$2" in
                lean|xhigh) MODE="$2"; MODE_EXPLICIT=1 ;;
                *) echo "ERROR: Invalid --mode '$2' (expected lean or xhigh)" >&2; exit 1 ;;
            esac
            ACTION="${ACTION:-project}"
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
        --uninstall)
            UNINSTALL=1
            ACTION="${ACTION:-project}"
            shift
            ;;
        --dry-run)
            DRY_RUN=1
            ACTION="${ACTION:-project}"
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

# Support remote curl | bash execution outside a cloned repository
if [ ! -f "$REPO_ROOT/brain.md" ] || [ ! -d "$REPO_ROOT/opus-xhigh-architect" ]; then
    if [ "$UNINSTALL" -eq 1 ]; then
        resolve_defaults
        if [ "$ACTION" = "global" ]; then uninstall_global; else uninstall_project "$TARGET_DIR"; fi
        exit 0
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
        echo "[DRY-RUN] Remote mode: would shallow-clone $REMOTE_REPO_URL with GIT_LFS_SKIP_SMUDGE=1 into a temp dir and invoke install.sh ${ORIG_ARGS[*]:-}"
        exit 0
    fi
    if ! command -v git >/dev/null 2>&1; then
        echo "ERROR: git is required for remote install." >&2
        exit 1
    fi
    TMP_REMOTE_CLONE="$(mktemp -d)"
    trap 'rm -rf "$TMP_REMOTE_CLONE"' EXIT
    echo "[install:remote] Cloning $REMOTE_REPO_URL (--depth 1, GIT_LFS_SKIP_SMUDGE=1)..."
    GIT_LFS_SKIP_SMUDGE=1 git -c filter.lfs.smudge= -c filter.lfs.clean= -c filter.lfs.process= -c filter.lfs.required=false clone --depth 1 "$REMOTE_REPO_URL" "$TMP_REMOTE_CLONE"
    exec bash "$TMP_REMOTE_CLONE/install.sh" "${ORIG_ARGS[@]}"
fi

resolve_defaults

if [ "$UNINSTALL" -eq 1 ]; then
    case "$ACTION" in
        project) uninstall_project "$TARGET_DIR" ;;
        global) uninstall_global ;;
    esac
    exit 0
fi

case "$ACTION" in
    project) install_project "$TARGET_DIR" ;;
    global) install_global ;;
    *)
        echo "ERROR: Specify --target <dir>, --mode <lean|xhigh>, --project <path>, or --global" >&2
        print_help >&2
        exit 1
        ;;
esac
