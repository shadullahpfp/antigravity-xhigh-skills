#!/usr/bin/env bash
# Idempotent installer for environment and plugins
set -euo pipefail

MEDIA_DEPS=( 'faster-whisper' 'auto-editor' )
PYTHON_DEPS=( 'python3' 'pip' )

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PATH="$PROJECT_ROOT/.venv"
PYTHON="$VENV_PATH/bin/python3" if [ -f "$VENV_PATH/bin/python3" ]; then
    PYTHON="$VENV_PATH/bin/python3"
else
    PYTHON="python3"
fi

install_python_media() {
    if [ -f "$VENV_PATH/bin/python3" ]; then
        "$PYTHON" -m pip --quiet install "${MEDIA_DEPS[@]}"
    else
        python3 -m venv "$VENV_PATH"
        "$PYTHON" /usr/local/bin/pip --quiet install "${MEDIA_DEPS[@]}"
    fi
}

install_playwright() {
    install_python_media  # ensure playwright installed
    node node_modules/@playwright/test/cli.js install chromium
}

install_plugins() {
    CONFIG="$PROJECT_ROOT/configs/recommended-mcp.json"
    if [ ! -s "$CONFIG" ]; then
        echo "Error: $CONFIG not found" >&2
        exit 1
    fi
    export AGY_CONFIG
    AGY_CONFIG="$(dirname "$CONFIG")/plugin/mcp.json"
    mkdir -p "$(dirname "$AGY_CONFIG")"
    cp -f "$CONFIG" "$AGY_CONFIG"
    echo "Copied to $AGY_CONFIG"
}

cmd="$1" && shift || cmd='help'

case "$cmd" in
    --media)
        install_python_media
        ;;
    --design)
        install_playwright
        ;;
    --plugins)
        install_plugins
        ;;
    --help|help|-h)
        echo "Usage: $0 {--media|--design|--plugins|help}"
        ;;
    *)
        exec "$PYTHON" "$PROJECT_ROOT/scripts/check_setup.py" --json
        ;;
esac
