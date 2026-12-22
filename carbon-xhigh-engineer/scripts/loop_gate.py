#!/usr/bin/env python3
"""Sequential CI loop gate for carbon-xhigh-engineer v3.

Auto-detects project stack (package.json, pyproject.toml, requirements.txt,
Makefile, tsconfig.json) and executes Lint -> Typecheck -> Build -> Tests
sequentially with clear [PASS]/[FAIL]/[SKIP] tables and exact stderr diagnostics.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import time
from typing import Any


def load_package_json(root: pathlib.Path) -> dict[str, Any]:
    pkg = root / "package.json"
    if not pkg.is_file():
        return {}
    try:
        return json.loads(pkg.read_text(encoding="utf-8"))
    except Exception:
        return {}


def detect_stages(root: pathlib.Path) -> list[dict[str, Any]]:
    stages: list[dict[str, Any]] = []
    pkg = load_package_json(root)
    scripts = pkg.get("scripts", {}) if isinstance(pkg, dict) else {}
    npm = shutil.which("npm")
    npx = shutil.which("npx")
    py = shutil.which("python3") or sys.executable
    ruff = shutil.which("ruff")
    mypy = shutil.which("mypy")
    pytest = shutil.which("pytest")
    make = shutil.which("make")

    has_py = (root / "pyproject.toml").is_file() or (root / "requirements.txt").is_file() or any(root.glob("*.py"))
    has_node = bool(pkg)
    makefile = root / "Makefile"
    make_text = makefile.read_text(encoding="utf-8", errors="ignore") if makefile.is_file() else ""

    # 1. Lint
    if has_node and "lint" in scripts and npm:
        stages.append({"stage": "lint", "tool": "npm run lint", "cmd": [npm, "run", "lint"]})
    elif has_py and ruff:
        stages.append({"stage": "lint", "tool": "ruff check", "cmd": [ruff, "check", "."]})
    elif make and "\nlint:" in "\n" + make_text:
        stages.append({"stage": "lint", "tool": "make lint", "cmd": [make, "lint"]})
    else:
        stages.append({"stage": "lint", "tool": "none", "cmd": None, "reason": "no lint script or ruff found"})

    # 2. Typecheck
    if has_node and "typecheck" in scripts and npm:
        stages.append({"stage": "typecheck", "tool": "npm run typecheck", "cmd": [npm, "run", "typecheck"]})
    elif has_node and (root / "tsconfig.json").is_file() and npx:
        stages.append({"stage": "typecheck", "tool": "tsc --noEmit", "cmd": [npx, "tsc", "--noEmit"]})
    elif has_py and mypy:
        stages.append({"stage": "typecheck", "tool": "mypy", "cmd": [mypy, "."]})
    else:
        stages.append({"stage": "typecheck", "tool": "none", "cmd": None, "reason": "no tsconfig/typecheck/mypy detected"})

    # 3. Build
    if has_node and "build" in scripts and npm:
        stages.append({"stage": "build", "tool": "npm run build", "cmd": [npm, "run", "build"]})
    elif make and "\nbuild:" in "\n" + make_text:
        stages.append({"stage": "build", "tool": "make build", "cmd": [make, "build"]})
    elif has_py and (root / "pyproject.toml").is_file():
        stages.append({"stage": "build", "tool": "python3 -m compileall", "cmd": [py, "-m", "compileall", "-q", "."]})
    else:
        stages.append({"stage": "build", "tool": "none", "cmd": None, "reason": "no build target detected"})

    # 4. Tests
    if has_node and "test" in scripts and npm and "no test specified" not in str(scripts["test"]).lower():
        stages.append({"stage": "test", "tool": "npm test", "cmd": [npm, "test"]})
    elif has_py and pytest and ((root / "tests").is_dir() or list(root.glob("test_*.py"))):
        stages.append({"stage": "test", "tool": "pytest", "cmd": [pytest, "-q"]})
    elif make and "\ntest:" in "\n" + make_text:
        stages.append({"stage": "test", "tool": "make test", "cmd": [make, "test"]})
    else:
        stages.append({"stage": "test", "tool": "none", "cmd": None, "reason": "no test suite/script detected"})

    return stages


def run_stage(stage: dict[str, Any], cwd: pathlib.Path, timeout: int) -> dict[str, Any]:
    if stage["cmd"] is None:
        return {
            "stage": stage["stage"],
            "tool": stage["tool"],
            "status": "SKIP",
            "returncode": 0,
            "duration_s": 0.0,
            "stdout_tail": "",
            "stderr_tail": stage.get("reason", "skipped"),
        }
    t0 = time.monotonic()
    try:
        res = subprocess.run(
            stage["cmd"],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        dt = round(time.monotonic() - t0, 2)
        return {
            "stage": stage["stage"],
            "tool": stage["tool"],
            "status": "PASS" if res.returncode == 0 else "FAIL",
            "returncode": res.returncode,
            "duration_s": dt,
            "stdout_tail": "\n".join(res.stdout.strip().splitlines()[-15:]),
            "stderr_tail": "\n".join(res.stderr.strip().splitlines()[-25:]),
        }
    except subprocess.TimeoutExpired:
        dt = round(time.monotonic() - t0, 2)
        return {
            "stage": stage["stage"],
            "tool": stage["tool"],
            "status": "FAIL",
            "returncode": 124,
            "duration_s": dt,
            "stdout_tail": "",
            "stderr_tail": f"Timed out after {timeout}s",
        }
    except OSError as exc:
        return {
            "stage": stage["stage"],
            "tool": stage["tool"],
            "status": "FAIL",
            "returncode": 1,
            "duration_s": 0.0,
            "stdout_tail": "",
            "stderr_tail": str(exc),
        }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Auto-detect project stack and run Lint -> Typecheck -> Build -> Tests sequentially."
    )
    parser.add_argument("project_dir", nargs="?", default=".", help="Project root directory (default: .).")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    parser.add_argument("--skip", action="append", default=[], choices=["lint", "typecheck", "build", "test"], help="Skip stage (repeatable).")
    parser.add_argument("--fail-fast", action="store_true", help="Stop immediately on first failing stage.")
    parser.add_argument("--timeout", type=int, default=300, help="Per-stage timeout in seconds (default: 300).")
    args = parser.parse_args()

    root = pathlib.Path(args.project_dir).expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: Directory not found: {root}", file=sys.stderr)
        return 1

    stages = [s for s in detect_stages(root) if s["stage"] not in set(args.skip)]
    results: list[dict[str, Any]] = []
    any_fail = False
    for stage in stages:
        res = run_stage(stage, root, timeout=args.timeout)
        results.append(res)
        if res["status"] == "FAIL":
            any_fail = True
            if args.fail_fast:
                break

    payload = {
        "project_dir": str(root),
        "ok": not any_fail,
        "results": results,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(f"Loop Gate: {root}")
        print("-" * 64)
        for r in results:
            print(f"[{r['status']}] {r['stage']:<12} ({r['tool']:<22}) {r['duration_s']:>6.2f}s")
            if r["status"] == "FAIL":
                diag = r["stderr_tail"] or r["stdout_tail"] or "(no output)"
                print("  --- diagnostics ---")
                for line in diag.splitlines():
                    print(f"  {line}")
            elif r["status"] == "SKIP":
                print(f"       reason: {r['stderr_tail']}")
        print("-" * 64)
        print(f"GATE: {'PASS' if not any_fail else 'FAIL'}")

    return 0 if not any_fail else 1


if __name__ == "__main__":
    raise SystemExit(main())
