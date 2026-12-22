#!/usr/bin/env bash
# Idempotent open-source bootstrap installer for antigravity-xhigh-skills v3.
# Supports: --design, --media, --motion, --plugins, --all, --target <mcp.json>, --help
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
VENV_PATH="$REPO_ROOT/.venv"
RECOMMENDED_MCP="$REPO_ROOT/configs/recommended-mcp.json"

print_help() {
    cat <<EOF
Usage: bash scripts/bootstrap.sh [OPTIONS]

Options:
  --design             Install Playwright + Chromium into repo node_modules/
                       (shared across fresh projects via .xhigh_origin)
  --media              Create/use isolated .venv (prefers Python 3.11-3.13) and
                       install faster-whisper, auto-editor, scenedetect[opencv]
  --motion             Verify optional Hyperframes / Remotion motion packages
                       and built-in playwright-ffmpeg fallback readiness
  --plugins            Safely merge configs/recommended-mcp.json into workspace
                       MCP config without overwriting existing user entries
  --target <path>      Target MCP JSON path for --plugins (default: .agents/mcp.json)
  --all                Run --design, --media, --motion, and --plugins
  --help, -h           Show this help and exit
EOF
}

pick_media_python() {
    for candidate in python3.12 python3.11 python3.13 python3; do
        if command -v "$candidate" >/dev/null 2>&1; then
            command -v "$candidate"
            return 0
        fi
    done
    echo "ERROR: No python3 interpreter found in PATH." >&2
    return 1
}

install_design() {
    echo "[bootstrap:design] Checking Node.js + npm..."
    if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
        echo "ERROR: node and npm are required. Install Node 20+ LTS first." >&2
        exit 1
    fi

    cd "$REPO_ROOT"
    if [ ! -f "$REPO_ROOT/package.json" ]; then
        cat > "$REPO_ROOT/package.json" <<'PKG'
{
  "name": "antigravity-xhigh-skills",
  "version": "3.0.0",
  "private": true,
  "dependencies": {
    "playwright": "^1.50.0"
  }
}
PKG
    fi

    if [ ! -d "$REPO_ROOT/node_modules/playwright" ]; then
        echo "[bootstrap:design] Installing playwright locally into $REPO_ROOT/node_modules..."
        npm install --no-audit --no-fund playwright
    else
        echo "[bootstrap:design] playwright already installed in $REPO_ROOT/node_modules."
    fi

    local has_chromium
    has_chromium="$(node -e "const fs=require('fs'); const {chromium}=require('$REPO_ROOT/node_modules/playwright'); const p=chromium.executablePath(); console.log(p && fs.existsSync(p) ? 'YES' : 'NO');" 2>/dev/null || echo 'NO')"
    if [ "$has_chromium" = "YES" ]; then
        echo "[bootstrap:design] Chromium browser binary already present."
    else
        echo "[bootstrap:design] Installing Playwright Chromium binary..."
        "$REPO_ROOT/node_modules/.bin/playwright" install chromium
    fi

    echo "[bootstrap:design] Shared Playwright path: $REPO_ROOT/node_modules/playwright"
    echo "[bootstrap:design] Any project installed via install.sh --project reuses this automatically via .xhigh_origin."
}

install_media() {
    echo "[bootstrap:media] Setting up isolated video-studio Python venv at $VENV_PATH..."
    local py_bin
    py_bin="$(pick_media_python)"
    local py_ver
    py_ver="$("$py_bin" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
    echo "[bootstrap:media] Preferred Python for media wheels: $py_bin ($py_ver)"

    local need_venv=0
    if [ ! -x "$VENV_PATH/bin/python3" ]; then
        need_venv=1
    else
        local venv_ver
        venv_ver="$("$VENV_PATH/bin/python3" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo 'unknown')"
        if [ "$venv_ver" != "$py_ver" ] && ! "$VENV_PATH/bin/python3" -c "import faster_whisper" >/dev/null 2>&1; then
            echo "[bootstrap:media] Existing .venv uses Python $venv_ver (without faster-whisper); recreating with Python $py_ver for better wheel compatibility..."
            rm -rf "$VENV_PATH"
            need_venv=1
        fi
    fi

    if [ "$need_venv" -eq 1 ]; then
        "$py_bin" -m venv "$VENV_PATH"
    fi

    local venv_py="$VENV_PATH/bin/python3"
    "$venv_py" -m pip install --upgrade pip >/dev/null

    local failed=0
    for pkg in "faster-whisper" "auto-editor" "scenedetect[opencv]"; do
        echo "[bootstrap:media] Installing $pkg..."
        if "$venv_py" -m pip install --prefer-binary "$pkg"; then
            echo "[bootstrap:media]   OK: $pkg"
        else
            echo "[bootstrap:media]   WARN: Failed to install $pkg on Python $py_ver ($(uname -sm))." >&2
            failed=1
        fi
    done

    if [ "$failed" -ne 0 ]; then
        echo "[bootstrap:media] Completed with warnings above. Re-check with: python3 scripts/check_setup.py --fix-hints" >&2
        return 1
    fi
    echo "[bootstrap:media] All Video Studio Python dependencies installed in $VENV_PATH."
}

check_motion() {
    echo "[bootstrap:motion] Verifying open-source motion-graphics engines..."
    local found_any=0
    if command -v hyperframes >/dev/null 2>&1 || [ -x "$REPO_ROOT/node_modules/.bin/hyperframes" ]; then
        echo "[bootstrap:motion]   OK: hyperframes CLI detected (preferred renderer)."
        found_any=1
    else
        echo "[bootstrap:motion]   INFO: hyperframes CLI not installed globally."
        echo "                       Optional install: npm install -g hyperframes  (or use npx hyperframes)"
    fi

    if command -v remotion >/dev/null 2>&1 || [ -x "$REPO_ROOT/node_modules/.bin/remotion" ]; then
        echo "[bootstrap:motion]   OK: remotion CLI detected (fallback #1)."
        found_any=1
    else
        echo "[bootstrap:motion]   INFO: remotion CLI not installed locally."
        echo "                       Optional scaffold: npx create-video@latest"
    fi

    if [ -d "$REPO_ROOT/node_modules/playwright" ] && command -v ffmpeg >/dev/null 2>&1; then
        echo "[bootstrap:motion]   OK: built-in playwright-ffmpeg fallback renderer is ready."
        found_any=1
    else
        echo "[bootstrap:motion]   WARN: built-in playwright-ffmpeg fallback needs playwright (--design) + ffmpeg."
    fi

    if [ "$found_any" -eq 0 ]; then
        echo "ERROR: No motion renderer is ready. Run: bash scripts/bootstrap.sh --design" >&2
        exit 1
    fi
}

install_plugins() {
    local target="$1"
    if [ ! -s "$RECOMMENDED_MCP" ]; then
        echo "ERROR: Missing $RECOMMENDED_MCP" >&2
        exit 1
    fi
    echo "[bootstrap:plugins] Safely merging MCP servers into $target..."
    python3 - "$RECOMMENDED_MCP" "$target" <<'PY'
import json
import pathlib
import shutil
import sys

src = pathlib.Path(sys.argv[1]).resolve()
dst = pathlib.Path(sys.argv[2]).expanduser().resolve()
rec_data = json.loads(src.read_text(encoding="utf-8"))
rec_servers = rec_data.get("mcpServers", {})

if dst.exists():
    raw = dst.read_text(encoding="utf-8").strip()
    if raw:
        try:
            existing = json.loads(raw)
        except json.JSONDecodeError as exc:
            print(f"ERROR: Existing MCP config {dst} is invalid JSON: {exc}", file=sys.stderr)
            raise SystemExit(1)
        backup = dst.with_suffix(dst.suffix + ".bak")
        shutil.copy2(dst, backup)
    else:
        existing = {}
else:
    dst.parent.mkdir(parents=True, exist_ok=True)
    existing = {}

existing_servers = existing.setdefault("mcpServers", {})
added = []
kept = []
for name, cfg in rec_servers.items():
    if name in existing_servers:
        kept.append(name)
    else:
        existing_servers[name] = cfg
        added.append(name)

dst.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
print(f"[bootstrap:plugins] Merged -> {dst}")
print(f"[bootstrap:plugins]   Added: {', '.join(added) if added else '(none)'}")
print(f"[bootstrap:plugins]   Preserved existing: {', '.join(kept) if kept else '(none)'}")
PY
}

DO_DESIGN=0
DO_MEDIA=0
DO_MOTION=0
DO_PLUGINS=0
MCP_TARGET="$REPO_ROOT/.agents/mcp.json"

if [ $# -eq 0 ]; then
    print_help
    exit 0
fi

while [ $# -gt 0 ]; do
    case "$1" in
        --design) DO_DESIGN=1; shift ;;
        --media) DO_MEDIA=1; shift ;;
        --motion) DO_MOTION=1; shift ;;
        --plugins) DO_PLUGINS=1; shift ;;
        --target)
            if [ $# -lt 2 ]; then
                echo "ERROR: --target requires a file path" >&2
                exit 1
            fi
            MCP_TARGET="$2"
            shift 2
            ;;
        --all)
            DO_DESIGN=1
            DO_MEDIA=1
            DO_MOTION=1
            DO_PLUGINS=1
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

[ "$DO_DESIGN" -eq 1 ] && install_design
[ "$DO_MEDIA" -eq 1 ] && install_media
[ "$DO_MOTION" -eq 1 ] && check_motion
[ "$DO_PLUGINS" -eq 1 ] && install_plugins "$MCP_TARGET"
exit 0
