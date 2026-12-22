#!/usr/bin/env python3
"""Production static security auditor for carbon-xhigh-engineer v3.

Supports both directory and single-file targets. Resolves parent .gitignore
accurately when checking whether .env is ignored. Flags hardcoded secrets,
shell=True/os.system, raw SQL f-strings/concatenation, eval/exec,
dangerouslySetInnerHTML, path traversal patterns, insecure deserialization,
and disabled TLS verification. Fails non-zero on HIGH/CRITICAL findings.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

IGNORE_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".next",
    "dist",
    "build",
    "exports",
    "qa-output",
    "tmp_qa",
}

SCAN_EXTENSIONS = {
    ".py",
    ".js",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".jsx",
    ".sh",
    ".json",
    ".yml",
    ".yaml",
    ".env",
    ".sql",
}

SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}

RULES: list[dict[str, Any]] = [
    {
        "id": "SECRET_OPENAI_KEY",
        "severity": "CRITICAL",
        "pattern": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
        "message": "Potential hardcoded OpenAI/API secret key detected",
        "exts": None,
    },
    {
        "id": "SECRET_GITHUB_TOKEN",
        "severity": "CRITICAL",
        "pattern": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
        "message": "Hardcoded GitHub personal/app token detected",
        "exts": None,
    },
    {
        "id": "SECRET_AWS_KEY",
        "severity": "CRITICAL",
        "pattern": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "message": "Hardcoded AWS access key ID detected",
        "exts": None,
    },
    {
        "id": "SECRET_GOOGLE_API_KEY",
        "severity": "CRITICAL",
        "pattern": re.compile(r"\bAIza[0-9A-Za-z_-]{25,}\b"),
        "message": "Hardcoded Google API key detected",
        "exts": None,
    },
    {
        "id": "SECRET_PRIVATE_KEY",
        "severity": "CRITICAL",
        "pattern": re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
        "message": "Hardcoded private key block detected",
        "exts": None,
    },
    {
        "id": "SECRET_HARDCODED_ASSIGN",
        "severity": "HIGH",
        "pattern": re.compile(
            r"""\b(?:API_KEY|SECRET_KEY|ACCESS_TOKEN|AUTH_TOKEN|DB_PASSWORD|PASSWORD|CLIENT_SECRET)\s*[:=]\s*['"](?!\$\{|\$[A-Z]|<|YOUR_|REPLACE_|example|changeme|dummy)[^'"\s]{8,}['"]""",
            re.I,
        ),
        "message": "Potential hardcoded credential or secret literal assignment",
        "exts": None,
    },
    {
        "id": "CMD_SHELL_TRUE",
        "severity": "HIGH",
        "pattern": re.compile(r"subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True"),
        "message": "subprocess invoked with shell=True (command injection risk)",
        "exts": {".py"},
    },
    {
        "id": "CMD_OS_SYSTEM",
        "severity": "HIGH",
        "pattern": re.compile(r"\bos\.(?:system|popen)\s*\("),
        "message": "Unsafe os.system / os.popen invocation (use subprocess.run list args)",
        "exts": {".py"},
    },
    {
        "id": "NODE_CHILD_EXEC",
        "severity": "HIGH",
        "pattern": re.compile(r"\b(?:exec|execSync)\s*\(\s*(?:`[^`]*\$\{|['\"][^'\"]*['\"]\s*\+)"),
        "message": "Dynamic shell command string passed to exec/execSync (use execFile/spawn)",
        "exts": {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"},
    },
    {
        "id": "SQL_FSTRING",
        "severity": "HIGH",
        "pattern": re.compile(r"""(?:execute|executemany|query)\s*\(\s*f['"][^'"]*(?:SELECT|INSERT|UPDATE|DELETE)\b""", re.I),
        "message": "Raw SQL built via Python f-string (SQL injection risk; use parameterized queries)",
        "exts": {".py"},
    },
    {
        "id": "SQL_CONCAT",
        "severity": "HIGH",
        "pattern": re.compile(r"""['"](?:SELECT|INSERT|UPDATE|DELETE)\b[^'"]*['"]\s*\+\s*[A-Za-z_]""", re.I),
        "message": "Raw SQL built via string concatenation (use parameterized queries)",
        "exts": {".py", ".js", ".mjs", ".ts", ".tsx"},
    },
    {
        "id": "DANGEROUS_EVAL_EXEC",
        "severity": "HIGH",
        "pattern": re.compile(r"(?<![.\w])(?:eval|exec)\s*\("),
        "message": "Dynamic eval() / exec() code execution risk",
        "exts": {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"},
    },
    {
        "id": "REACT_DANGEROUS_HTML",
        "severity": "HIGH",
        "pattern": re.compile(r"\bdangerouslySetInnerHTML\b"),
        "message": "dangerouslySetInnerHTML used (XSS risk unless strictly sanitized)",
        "exts": {".js", ".jsx", ".ts", ".tsx"},
    },
    {
        "id": "PATH_TRAVERSAL_OPEN",
        "severity": "HIGH",
        "pattern": re.compile(r"""(?:open|readFile|readFileSync|send_file)\s*\([^)]*(?:\.\./|req\.(?:query|params|body)|request\.(?:args|form))"""),
        "message": "Potential unvalidated path traversal into file I/O",
        "exts": {".py", ".js", ".mjs", ".ts", ".tsx"},
    },
    {
        "id": "INSECURE_DESERIALIZE",
        "severity": "HIGH",
        "pattern": re.compile(r"\b(?:pickle\.loads?|yaml\.load\s*\((?![^)]*SafeLoader))\b"),
        "message": "Unsafe deserialization (pickle.load or yaml.load without SafeLoader)",
        "exts": {".py"},
    },
    {
        "id": "TLS_VERIFY_DISABLED",
        "severity": "MEDIUM",
        "pattern": re.compile(r"\bverify\s*=\s*False\b|rejectUnauthorized\s*:\s*false"),
        "message": "TLS certificate verification disabled",
        "exts": {".py", ".js", ".mjs", ".ts"},
    },
    {
        "id": "DOM_INNER_HTML",
        "severity": "MEDIUM",
        "pattern": re.compile(r"\.innerHTML\s*="),
        "message": "Direct innerHTML assignment (prefer textContent or safe DOM APIs)",
        "exts": {".js", ".mjs", ".ts", ".tsx", ".jsx"},
    },
]


def is_ignored_comment(line: str, ext: str) -> bool:
    s = line.strip()
    if ext in (".py", ".sh", ".yml", ".yaml"):
        return s.startswith("#")
    if ext in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"):
        return s.startswith("//") or s.startswith("*") or s.startswith("/*")
    return False


def find_gitignore_covering_env(target: pathlib.Path) -> tuple[bool, pathlib.Path | None]:
    start = target if target.is_dir() else target.parent
    current = start.resolve()
    for _ in range(8):
        gi = current / ".gitignore"
        if gi.is_file():
            content = gi.read_text(encoding="utf-8", errors="ignore")
            for raw in content.splitlines():
                entry = raw.strip()
                if entry in (".env", ".env*", "*.env", "/.env"):
                    return True, gi
            return False, gi
        if (current / ".git").exists():
            return False, None
        if current.parent == current:
            break
        current = current.parent
    return False, None


def collect_files(target: pathlib.Path) -> list[pathlib.Path]:
    if target.is_file():
        return [target]
    files: list[pathlib.Path] = []
    for p in target.rglob("*"):
        if not p.is_file():
            continue
        if any(part in IGNORE_DIRS for part in p.relative_to(target).parts):
            continue
        if p.name == "security_audit.py":
            continue
        if p.suffix.lower() in SCAN_EXTENSIONS or p.name.startswith(".env"):
            files.append(p)
    return sorted(files)


def scan_file(path: pathlib.Path, display_root: pathlib.Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    try:
        if path.stat().st_size > 2_000_000:
            return findings
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return findings

    ext = path.suffix.lower()
    rel = path.name if path == display_root else str(path.relative_to(display_root))
    for lineno, line in enumerate(text.splitlines(), start=1):
        if is_ignored_comment(line, ext):
            continue
        # Skip literal regex definition lines inside scanners/tests documenting rule patterns
        if "re.compile(" in line:
            continue
        for rule in RULES:
            if rule["exts"] is not None and ext not in rule["exts"]:
                continue
            # Avoid false positive on Python regex method `re.match` / `re.search` — only match actual `eval(`/`exec(`
            if rule["pattern"].search(line):
                findings.append(
                    {
                        "rule": rule["id"],
                        "severity": rule["severity"],
                        "file": rel,
                        "line": lineno,
                        "message": rule["message"],
                        "snippet": line.strip()[:140],
                    }
                )
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Static security scanner for files or repositories (zero paid APIs)."
    )
    parser.add_argument("target", nargs="?", default=".", help="File or directory to scan (default: .).")
    parser.add_argument("--json", action="store_true", help="Output JSON report.")
    parser.add_argument(
        "--fail-on",
        choices=["LOW", "MEDIUM", "HIGH", "CRITICAL"],
        default="HIGH",
        help="Minimum severity that triggers non-zero exit code (default: HIGH).",
    )
    args = parser.parse_args()

    target = pathlib.Path(args.target).expanduser().resolve()
    if not target.exists():
        print(f"ERROR: Target not found: {target}", file=sys.stderr)
        return 1

    display_root = target if target.is_dir() else target.parent
    files = collect_files(target)
    findings: list[dict[str, Any]] = []
    for fp in files:
        findings.extend(scan_file(fp, display_root))

    env_ignored, gi_path = find_gitignore_covering_env(target)
    if not env_ignored:
        findings.append(
            {
                "rule": "MISSING_ENV_GITIGNORE",
                "severity": "MEDIUM",
                "file": str(gi_path) if gi_path else ".gitignore",
                "line": 0,
                "message": ".env is not ignored in nearest .gitignore (risk of committing secrets)",
                "snippet": "Add '.env' to .gitignore",
            }
        )

    threshold = SEVERITY_RANK[args.fail_on]
    blocking = [f for f in findings if SEVERITY_RANK.get(f["severity"], 0) >= threshold]
    summary = {
        "target": str(target),
        "files_scanned": len(files),
        "env_ignored_in_gitignore": env_ignored,
        "total_findings": len(findings),
        "blocking_findings": len(blocking),
        "fail_on": args.fail_on,
        "ok": len(blocking) == 0,
        "findings": findings,
    }

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Security Audit: {target} ({len(files)} file(s) scanned)")
        if not findings:
            print("[PASS] No security findings detected.")
        else:
            for f in findings:
                loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
                print(f"[{f['severity']}] {f['rule']} @ {loc} — {f['message']}")
                print(f"         {f['snippet']}")
        status = "PASS" if summary["ok"] else "FAIL"
        print(f"\n[{status}] Blocking (>={args.fail_on}): {len(blocking)} | Total: {len(findings)}")

    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
