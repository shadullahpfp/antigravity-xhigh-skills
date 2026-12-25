#!/usr/bin/env bash
# Safe stale-port & Next.js/.next cache cleaner + clean dev server launcher (v4.0).
# Prevents .next/routes-manifest.json ENOENT crashes after switching build <-> dev.
set -euo pipefail

PORTS="3000,3001"
PROJECT_DIR="."
DEV_CMD=""
CHECK_ONLY=0

print_help() {
    cat <<EOF
Usage: bash scripts/clean_dev.sh [OPTIONS]

Options:
  --dir <path>         Project working directory (default: .)
  --ports <csv>        Comma-separated ports to inspect/free (default: 3000,3001)
  --cmd <command>      Explicit dev command (auto-detects npm/pnpm/yarn/bun/uvicorn if omitted)
  --check-only         Inspect ports & .next cache state without killing or starting processes
  --dry-run            Alias for --check-only
  --help, -h           Show this help and exit

Safety rules:
  - Only terminates listeners owned by node/next/vite/tsx/python on specified dev ports
  - Removes stale .next directory cleanly before launching fresh dev server
EOF
}

detect_dev_cmd() {
    local root="$1"
    if [ -f "$root/package.json" ]; then
        if [ -f "$root/pnpm-lock.yaml" ] && command -v pnpm >/dev/null 2>&1; then
            echo "pnpm dev"
        elif [ -f "$root/yarn.lock" ] && command -v yarn >/dev/null 2>&1; then
            echo "yarn dev"
        elif [ -f "$root/bun.lockb" ] && command -v bun >/dev/null 2>&1; then
            echo "bun run dev"
        else
            echo "npm run dev"
        fi
        return 0
    fi
    if [ -f "$root/pyproject.toml" ] || [ -f "$root/requirements.txt" ]; then
        echo "uvicorn main:app --reload --port 3000"
        return 0
    fi
    echo ""
}

while [ $# -gt 0 ]; do
    case "$1" in
        --dir)
            PROJECT_DIR="${2:?ERROR: --dir requires a path}"
            shift 2
            ;;
        --ports)
            PORTS="${2:?ERROR: --ports requires a csv list}"
            shift 2
            ;;
        --cmd)
            DEV_CMD="${2:?ERROR: --cmd requires a command string}"
            shift 2
            ;;
        --check-only|--dry-run)
            CHECK_ONLY=1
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

ABS_DIR="$(cd "$PROJECT_DIR" && pwd)"
if [ -z "$DEV_CMD" ]; then
    DEV_CMD="$(detect_dev_cmd "$ABS_DIR")"
fi

echo "[clean_dev] Target dir: $ABS_DIR"
echo "[clean_dev] Ports: $PORTS"
echo "[clean_dev] Mode: $([ "$CHECK_ONLY" -eq 1 ] && echo 'check-only/dry-run' || echo 'clean-and-launch')"

IFS=',' read -r -a PORT_LIST <<< "$PORTS"
for port in "${PORT_LIST[@]}"; do
    port="${port// /}"
    [ -z "$port" ] && continue
    pids=""
    if command -v lsof >/dev/null 2>&1; then
        pids="$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null || true)"
    fi
    if [ -n "$pids" ]; then
        for pid in $pids; do
            proc_name="$(ps -p "$pid" -o comm= 2>/dev/null || echo 'unknown')"
            if [ "$CHECK_ONLY" -eq 1 ]; then
                echo "[clean_dev]   Port $port occupied by PID $pid ($proc_name) [dry-run: untouched]"
            else
                case "$proc_name" in
                    *node*|*next*|*vite*|*bun*|*python*|*uvicorn*)
                        echo "[clean_dev]   Stopping stale dev PID $pid ($proc_name) on port $port..."
                        kill -TERM "$pid" 2>/dev/null || true
                        sleep 0.5
                        if kill -0 "$pid" 2>/dev/null; then
                            kill -KILL "$pid" 2>/dev/null || true
                        fi
                        ;;
                    *)
                        echo "[clean_dev]   WARN: Port $port held by non-dev process '$proc_name' (PID $pid); skipping kill." >&2
                        ;;
                esac
            fi
        done
    else
        echo "[clean_dev]   Port $port free."
    fi
done

if [ -d "$ABS_DIR/.next" ]; then
    if [ "$CHECK_ONLY" -eq 1 ]; then
        echo "[clean_dev]   Found .next cache at $ABS_DIR/.next [dry-run: untouched]"
    else
        echo "[clean_dev]   Wiping stale $ABS_DIR/.next cache to prevent routes-manifest ENOENT..."
        rm -rf "$ABS_DIR/.next"
    fi
else
    echo "[clean_dev]   No stale .next directory found."
fi

if [ "$CHECK_ONLY" -eq 1 ]; then
    echo "[PASS] clean_dev check complete (detected cmd: ${DEV_CMD:-none})"
    exit 0
fi

if [ -z "$DEV_CMD" ]; then
    echo "ERROR: Could not auto-detect dev command in $ABS_DIR. Pass --cmd \"...\"." >&2
    exit 1
fi

echo "[clean_dev] Launching dev server in $ABS_DIR: $DEV_CMD"
cd "$ABS_DIR"
read -r -a CMD_PARTS <<< "$DEV_CMD"
exec "${CMD_PARTS[@]}"
