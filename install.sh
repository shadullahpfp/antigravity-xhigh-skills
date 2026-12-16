#!/usr/bin/env bash
# Project installer for xhigh skills. Usage: install.sh --project <path> | --global.
set -euo pipefail

SELF_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SELF_DIR" && pwd)"

PROJECT_ACTION=''
TARGET_PROJECT=''

for arg in "$@"; do
    if [ "$arg" == '--project' ]; then
        PROJECT_ACTION='--project'
    elif [ "$arg" == '--global' ]; then
        PROJECT_ACTION='--global'
    elif [ "$arg" == '--help' ] || [ "$arg" == '-h' ]; then
        PROJECT_ACTION='--help'
        break
    elif [ -z "$PROJECT_ACTION" ]; then
        echo 'Error: --project or --global required' >&2
        exit 1
    fi
    if [ "$PROJECT_ACTION" == '--project' ] && [ -z "$TARGET_PROJECT" ] && [ -d "$arg" ]; then
        TARGET_PROJECT="$arg"
    fi
done

if [ "$PROJECT_ACTION" == '--help' ]; then
    cat << EOF
Usage: $0 {--project PROJECT_PATH|--global|--help}

--project PROJECT_PATH
  Install skills into PROJECT_PATH/.agents/skills (and STEP scripts into the same) so developers can use this repo as a template.

--global
  Symlink skills into ~/.gemini/config/skills for shared installation across projects.

--help, -h
  Show this help.

Example:
  bash $0 --project /path/to/my-saas-project
EOF
    exit 0
fi

install_skills() {
    local TARGET="$1"

    rm -rf "$TARGET/.agents"
    mkdir -p "$TARGET/.agents/skills"
    cp -r "$PROJECT_ROOT"/* "$TARGET/.agents/skills/" 2>/dev/null || true
    cp "$PROJECT_ROOT/scripts/gate_check.py" "$TARGET/.agents/skills/scripts/"
    cp "$PROJECT_ROOT/scripts/check_setup.py" "$TARGET/.agents/skills/scripts/"
    cp "$PROJECT_ROOT/scripts/bootstrap.sh" "$TARGET/.agents/skills/scripts/"
    cp "$PROJECT_ROOT/configs/recommended-mcp.json" "$TARGET/.agents/skills/configs/"
}

install_global() {
    local GLOBAL_SKILLS="${HOME}/.gemini/config/skills"
    mkdir -p "$GLOBAL_SKILLS"

    rm -rf "$GLOBAL_SKILLS/xhigh-skills"
    mkdir -p "$GLOBAL_SKILLS/xhigh-skills"
    cp -r "$PROJECT_ROOT"/* "$GLOBAL_SKILLS/xhigh-skills/" 2>/dev/null || true
    cp "$PROJECT_ROOT/scripts/gate_check.py" "$GLOBAL_SKILLS/xhigh-skills/scripts/"
    cp "$PROJECT_ROOT/scripts/check_setup.py" "$GLOBAL_SKILLS/xhigh-skills/scripts/"
    cp "$PROJECT_ROOT/scripts/bootstrap.sh" "$GLOBAL_SKILLS/xhigh-skills/scripts/"
    cp "$PROJECT_ROOT/configs/recommended-mcp.json" "$GLOBAL_SKILLS/xhigh-skills/configs/"
}

case "$PROJECT_ACTION" in
    --project) install_skills "$TARGET_PROJECT" ;;
    --global) install_global ;;
    *)
        echo "Error: Specify --project <path> or --global" >&2
        exit 1
        ;;
esac
