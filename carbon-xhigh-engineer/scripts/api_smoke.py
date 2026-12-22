#!/usr/bin/env python3
"""Lightweight HTTP endpoint, status, and JSON-schema smoke verifier.

Uses Python standard library only (zero paid APIs or third-party packages).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any


def lookup_dot_path(obj: Any, path: str) -> tuple[bool, Any]:
    current = obj
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            return False, None
    return True, current


def perform_request(
    url: str,
    method: str,
    headers: dict[str, str],
    body: bytes | None,
    timeout: float,
) -> tuple[int, str, dict[str, str]]:
    req = urllib.request.Request(url=url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            text = resp.read().decode("utf-8", errors="replace")
            resp_headers = dict(resp.headers.items())
            return status, text, resp_headers
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        return exc.code, text, dict(exc.headers.items()) if exc.headers else {}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify local dev server HTTP health, status codes, and required JSON keys."
    )
    parser.add_argument("--url", required=True, help="Target HTTP/HTTPS URL.")
    parser.add_argument("--method", default="GET", help="HTTP method (default: GET).")
    parser.add_argument("--expect-status", type=int, default=200, help="Expected HTTP status code (default: 200).")
    parser.add_argument(
        "--expect-keys",
        default="",
        help="Comma-separated JSON keys or dot-paths that must exist in response (e.g. ok,data.id).",
    )
    parser.add_argument("--expect-text", default="", help="Substring that must appear in raw response body.")
    parser.add_argument("--header", action="append", default=[], help="Extra header 'Key: Value' (repeatable).")
    parser.add_argument("--body", default=None, help="Optional request body string (sent as UTF-8).")
    parser.add_argument("--retries", type=int, default=1, help="Retry attempts for starting dev servers (default: 1).")
    parser.add_argument("--timeout", type=float, default=10.0, help="Request timeout in seconds (default: 10).")
    parser.add_argument("--json", action="store_true", help="Output JSON verification report.")
    args = parser.parse_args()

    headers = {"User-Agent": "xhigh-api-smoke/3.0"}
    for h in args.header:
        if ":" not in h:
            print(f"ERROR: Invalid header format '{h}' (expected 'Key: Value')", file=sys.stderr)
            return 1
        k, v = h.split(":", 1)
        headers[k.strip()] = v.strip()

    body_bytes = args.body.encode("utf-8") if args.body is not None else None
    last_err = ""
    status = 0
    raw = ""
    t0 = time.monotonic()

    for attempt in range(1, max(1, args.retries) + 1):
        try:
            status, raw, _ = perform_request(args.url, args.method.upper(), headers, body_bytes, args.timeout)
            last_err = ""
            break
        except Exception as exc:
            last_err = str(exc)
            if attempt < args.retries:
                time.sleep(0.8 * attempt)

    latency_ms = round((time.monotonic() - t0) * 1000, 1)
    failures: list[str] = []
    if last_err:
        failures.append(f"connection error: {last_err}")
    elif status != args.expect_status:
        failures.append(f"status {status} != expected {args.expect_status}")

    expected_keys = [k.strip() for k in args.expect_keys.split(",") if k.strip()]
    if not last_err and expected_keys:
        try:
            parsed = json.loads(raw)
        except Exception as exc:
            failures.append(f"response is not valid JSON: {exc}")
        else:
            for key in expected_keys:
                found, _ = lookup_dot_path(parsed, key)
                if not found:
                    failures.append(f"missing JSON key path: {key}")

    if not last_err and args.expect_text and args.expect_text not in raw:
        failures.append(f"response missing expected text: {args.expect_text!r}")

    report = {
        "url": args.url,
        "method": args.method.upper(),
        "status": status,
        "latency_ms": latency_ms,
        "ok": len(failures) == 0,
        "failures": failures,
        "body_preview": raw[:300],
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        tag = "PASS" if report["ok"] else "FAIL"
        print(f"[{tag}] {args.method.upper()} {args.url} -> HTTP {status} ({latency_ms}ms)")
        for fail in failures:
            print(f"  - {fail}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
