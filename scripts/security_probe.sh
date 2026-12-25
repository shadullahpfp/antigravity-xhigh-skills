#!/usr/bin/env bash
# Pre-deploy unauthenticated route probe (v4.0).
# Sends an unauthenticated mutating request (default POST) and exits 0 ONLY if
# the server rejects it with HTTP 401 or 403 (preventing accidental public mutations).
set -euo pipefail

METHOD="POST"
BODY='{"probe":true}'
EXPECT_CODES="401,403"
TIMEOUT_S=8
ENDPOINT=""

print_help() {
    cat <<EOF
Usage: bash scripts/security_probe.sh <endpoint_url> [OPTIONS]

Options:
  --method <VERB>      HTTP method to send unauthenticated (default: POST)
  --body <json>        JSON payload to send (default: {"probe":true})
  --expect <csv>       Comma-separated accepted rejection codes (default: 401,403)
  --timeout <sec>      Curl timeout in seconds (default: 8)
  --help, -h           Show this help and exit

Exit codes:
  0   Endpoint properly rejected unauthenticated request (HTTP 401/403)
  1   SECURITY FAILURE (200/201/etc.), unexpected status, missing curl, or unreachable URL
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --method)
            METHOD="${2:?ERROR: --method requires a verb}"
            shift 2
            ;;
        --body)
            BODY="${2:?ERROR: --body requires JSON}"
            shift 2
            ;;
        --expect)
            EXPECT_CODES="${2:?ERROR: --expect requires status codes}"
            shift 2
            ;;
        --timeout)
            TIMEOUT_S="${2:?ERROR: --timeout requires seconds}"
            shift 2
            ;;
        --help|-h)
            print_help
            exit 0
            ;;
        -*)
            echo "ERROR: Unknown option: $1" >&2
            print_help >&2
            exit 1
            ;;
        *)
            if [ -z "$ENDPOINT" ]; then
                ENDPOINT="$1"
            else
                echo "ERROR: Unexpected extra argument: $1" >&2
                exit 1
            fi
            shift
            ;;
    esac
done

if [ -z "$ENDPOINT" ]; then
    echo "ERROR: <endpoint_url> is required." >&2
    print_help >&2
    exit 1
fi

if ! command -v curl >/dev/null 2>&1; then
    echo "ERROR: curl is required." >&2
    exit 1
fi

TMP_RESP="$(mktemp)"
trap 'rm -f "$TMP_RESP"' EXIT

STATUS="$(curl -sS -m "$TIMEOUT_S" -o "$TMP_RESP" -w "%{http_code}" -X "$METHOD" \
    -H "Content-Type: application/json" \
    -d "$BODY" \
    "$ENDPOINT" || echo "000")"

IFS=',' read -r -a ALLOWED <<< "$EXPECT_CODES"
for code in "${ALLOWED[@]}"; do
    code="${code// /}"
    if [ "$STATUS" = "$code" ]; then
        echo "[PASS] Unauthenticated $METHOD $ENDPOINT properly rejected with HTTP $STATUS"
        exit 0
    fi
done

echo "[FAIL] SECURITY PROBE FAILED: $METHOD $ENDPOINT returned HTTP $STATUS (expected: $EXPECT_CODES)" >&2
if [ -s "$TMP_RESP" ]; then
    echo "Response preview: $(head -c 240 "$TMP_RESP")" >&2
fi
exit 1
