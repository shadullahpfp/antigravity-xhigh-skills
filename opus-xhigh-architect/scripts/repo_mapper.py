#!/usr/bin/env python3
"""Deep repository mapper for opus-xhigh-architect v3.

Scans a project directory (ignoring .git, node_modules, .venv, .next, dist,
exports, __pycache__, etc.) and outputs structured JSON and/or Markdown:
  - Directory tree
  - Languages (file counts & line counts)
  - Detected frameworks & runtimes
  - Runnable scripts (package.json scripts, .py/.sh/.mjs)
  - API routes (Next.js App/Pages, FastAPI, Flask, Express)
  - Referenced environment variable NAMES only (never prints values)
  - Likely entrypoints
"""

from __future__ import annotations

import argparse
import collections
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
    "env",
    ".next",
    ".nuxt",
    "dist",
    "build",
    "out",
    "exports",
    "qa-output",
    "tmp_qa",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".turbo",
    "coverage",
}

EXT_LANG = {
    ".py": "Python",
    ".ts": "TypeScript",
    ".tsx": "TypeScript/React",
    ".js": "JavaScript",
    ".jsx": "JavaScript/React",
    ".mjs": "JavaScript (ESM)",
    ".cjs": "JavaScript (CJS)",
    ".css": "CSS",
    ".scss": "SCSS",
    ".html": "HTML",
    ".json": "JSON",
    ".md": "Markdown",
    ".sh": "Shell",
    ".yml": "YAML",
    ".yaml": "YAML",
    ".toml": "TOML",
    ".sql": "SQL",
    ".go": "Go",
    ".rs": "Rust",
    ".svg": "SVG",
}

TEXT_EXTENSIONS = set(EXT_LANG.keys()) | {".env", ".example", ".txt", ".cfg", ".ini"}

ENV_PATTERNS = [
    re.compile(r"process\.env\.([A-Z][A-Z0-9_]{1,})"),
    re.compile(r"process\.env\[['\"]([A-Z][A-Z0-9_]{1,})['\"]\]"),
    re.compile(r"import\.meta\.env\.([A-Z][A-Z0-9_]{1,})"),
    re.compile(r"os\.environ(?:\.get)?\[['\"]([A-Z][A-Z0-9_]{1,})['\"]\]"),
    re.compile(r"os\.getenv\(\s*['\"]([A-Z][A-Z0-9_]{1,})['\"]"),
    re.compile(r"\$\{([A-Z][A-Z0-9_]{2,})\}"),
]

PY_ROUTE_RE = re.compile(r"@(?:app|router|bp)\.(get|post|put|patch|delete|route)\(\s*['\"]([^'\"]+)['\"]")
JS_ROUTE_RE = re.compile(r"\b(?:app|router)\.(get|post|put|patch|delete|all)\(\s*['\"]([^'\"]+)['\"]")

ENTRYPOINT_NAMES = {
    "main.py",
    "app.py",
    "server.py",
    "wsgi.py",
    "asgi.py",
    "manage.py",
    "index.ts",
    "index.tsx",
    "index.js",
    "index.mjs",
    "server.ts",
    "server.js",
    "layout.tsx",
    "page.tsx",
    "install.sh",
    "Makefile",
    "Dockerfile",
}


def should_ignore(path: pathlib.Path) -> bool:
    return any(part in IGNORE_DIRS for part in path.parts)


def count_lines_safe(path: pathlib.Path) -> int:
    try:
        if path.stat().st_size > 1_500_000:
            return 0
        with path.open("r", encoding="utf-8", errors="ignore") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return 0


def read_text_safe(path: pathlib.Path, limit: int = 300_000) -> str:
    try:
        if path.stat().st_size > limit:
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def build_tree_lines(root: pathlib.Path, max_depth: int) -> list[str]:
    lines = [f"{root.name}/"]

    def walk(current: pathlib.Path, depth: int, prefix: str) -> None:
        if depth > max_depth:
            return
        try:
            entries = sorted(
                (p for p in current.iterdir() if p.name not in IGNORE_DIRS),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except OSError:
            return
        for idx, entry in enumerate(entries):
            is_last = idx == len(entries) - 1
            branch = "└── " if is_last else "├── "
            label = f"{entry.name}/" if entry.is_dir() else entry.name
            lines.append(f"{prefix}{branch}{label}")
            if entry.is_dir() and depth < max_depth:
                ext = "    " if is_last else "│   "
                walk(entry, depth + 1, prefix + ext)

    walk(root, 1, "")
    return lines


def detect_frameworks(root: pathlib.Path, files: list[pathlib.Path]) -> list[str]:
    frameworks: set[str] = set()
    rel_names = {str(p.relative_to(root)) for p in files}

    pkg_json = root / "package.json"
    pkg_deps: set[str] = set()
    if pkg_json.is_file():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8"))
            for section in ("dependencies", "devDependencies", "peerDependencies"):
                pkg_deps.update(pkg.get(section, {}).keys())
        except Exception:
            pass

    dep_map = {
        "next": "Next.js",
        "react": "React",
        "vue": "Vue",
        "svelte": "Svelte",
        "tailwindcss": "Tailwind CSS",
        "express": "Express",
        "fastify": "Fastify",
        "playwright": "Playwright",
        "playwright-core": "Playwright",
        "@playwright/test": "Playwright Test",
        "remotion": "Remotion",
        "hyperframes": "Hyperframes",
        "typescript": "TypeScript",
        "vite": "Vite",
        "prisma": "Prisma",
        "drizzle-orm": "Drizzle ORM",
    }
    for dep, label in dep_map.items():
        if dep in pkg_deps:
            frameworks.add(label)

    for py_manifest in ("pyproject.toml", "requirements.txt"):
        mf = root / py_manifest
        if mf.is_file():
            blob = read_text_safe(mf).lower()
            for needle, label in (
                ("fastapi", "FastAPI"),
                ("flask", "Flask"),
                ("django", "Django"),
                ("faster-whisper", "faster-whisper"),
                ("scenedetect", "PySceneDetect"),
                ("auto-editor", "auto-editor"),
                ("pytest", "pytest"),
                ("ruff", "ruff"),
                ("pydantic", "Pydantic"),
                ("sqlalchemy", "SQLAlchemy"),
            ):
                if needle in blob:
                    frameworks.add(label)

    if any(n.endswith(("next.config.js", "next.config.mjs", "next.config.ts")) for n in rel_names):
        frameworks.add("Next.js")
    if any(n.endswith("SKILL.md") for n in rel_names):
        frameworks.add("Agent Skills (SKILL.md)")
    if (root / "Dockerfile").is_file():
        frameworks.add("Docker")
    return sorted(frameworks)


def scan_repo(root: pathlib.Path, max_depth: int) -> dict[str, Any]:
    files: list[pathlib.Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if should_ignore(rel):
            continue
        files.append(p)
    files.sort()

    lang_files: collections.Counter[str] = collections.Counter()
    lang_lines: collections.Counter[str] = collections.Counter()
    env_vars: set[str] = set()
    routes: list[dict[str, str]] = []
    entrypoints: list[str] = []
    scripts: list[dict[str, str]] = []

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8"))
            for name, cmd in sorted(pkg.get("scripts", {}).items()):
                scripts.append({"source": "package.json", "name": name, "command": str(cmd)})
        except Exception:
            pass

    for fp in files:
        rel = fp.relative_to(root)
        rel_str = rel.as_posix()
        ext = fp.suffix.lower()
        lang = EXT_LANG.get(ext)
        if lang:
            lang_files[lang] += 1
            lang_lines[lang] += count_lines_safe(fp)

        if fp.name in ENTRYPOINT_NAMES or rel_str.endswith(("src/app/page.tsx", "app/page.tsx", "app/main.py")):
            entrypoints.append(rel_str)

        if "scripts/" in rel_str and ext in (".py", ".sh", ".mjs", ".js"):
            scripts.append({"source": "filesystem", "name": fp.name, "command": rel_str})

        # Next.js App Router / Pages API routes
        if re.search(r"(^|/)app/.*/route\.(ts|tsx|js|mjs)$", rel_str):
            route_path = "/" + re.sub(r"/route\.(ts|tsx|js|mjs)$", "", re.sub(r"^.*?app/", "", rel_str))
            routes.append({"framework": "Next.js App Router", "method": "HANDLER", "path": route_path, "file": rel_str})
        elif re.search(r"(^|/)pages/api/.*\.(ts|js)$", rel_str):
            route_path = "/api/" + re.sub(r"\.(ts|js)$", "", re.sub(r"^.*?pages/api/", "", rel_str))
            routes.append({"framework": "Next.js Pages API", "method": "HANDLER", "path": route_path, "file": rel_str})

        # Read source files for env var names and route decorators (never read .env secret values)
        if fp.name == ".env" or (fp.name.startswith(".env.") and fp.name != ".env.example"):
            continue
        if ext in TEXT_EXTENSIONS or fp.name == ".env.example":
            text = read_text_safe(fp)
            if not text:
                continue
            if fp.name == ".env.example":
                for line in text.splitlines():
                    m = re.match(r"^\s*([A-Z][A-Z0-9_]{1,})\s*=", line)
                    if m:
                        env_vars.add(m.group(1))
            else:
                for pat in ENV_PATTERNS:
                    for match in pat.findall(text):
                        env_vars.add(match)
            if ext == ".py":
                for method, rpath in PY_ROUTE_RE.findall(text):
                    routes.append({"framework": "Python Web", "method": method.upper(), "path": rpath, "file": rel_str})
            elif ext in (".ts", ".js", ".mjs", ".cjs"):
                for method, rpath in JS_ROUTE_RE.findall(text):
                    routes.append({"framework": "Node/Express", "method": method.upper(), "path": rpath, "file": rel_str})

    languages = [
        {"language": lang, "files": count, "lines": lang_lines[lang]}
        for lang, count in lang_files.most_common()
    ]

    return {
        "root": str(root),
        "total_files": len(files),
        "languages": languages,
        "frameworks": detect_frameworks(root, files),
        "entrypoints": sorted(set(entrypoints)),
        "scripts": scripts,
        "api_routes": routes,
        "env_var_names": sorted(env_vars),
        "tree": build_tree_lines(root, max_depth=max_depth),
    }


def render_markdown(data: dict[str, Any]) -> str:
    parts = [
        f"# Repository Map — `{pathlib.Path(data['root']).name}`",
        "",
        f"- **Root:** `{data['root']}`",
        f"- **Files scanned:** `{data['total_files']}`",
        f"- **Frameworks:** {', '.join(data['frameworks']) if data['frameworks'] else 'None detected'}",
        "",
        "## Directory Tree",
        "```text",
        *data["tree"],
        "```",
        "",
        "## Languages",
        "| Language | Files | Lines |",
        "|----------|------:|------:|",
    ]
    for item in data["languages"]:
        parts.append(f"| {item['language']} | {item['files']} | {item['lines']} |")
    if not data["languages"]:
        parts.append("| (none) | 0 | 0 |")

    parts.extend(["", "## Entrypoints"])
    for ep in data["entrypoints"]:
        parts.append(f"- `{ep}`")
    if not data["entrypoints"]:
        parts.append("- (none detected)")

    parts.extend(["", "## Scripts", "| Source | Name | Command / Path |", "|--------|------|----------------|"])
    for sc in data["scripts"][:60]:
        parts.append(f"| {sc['source']} | `{sc['name']}` | `{sc['command']}` |")
    if not data["scripts"]:
        parts.append("| (none) | - | - |")

    parts.extend(["", "## API Routes", "| Framework | Method | Path | File |", "|-----------|--------|------|------|"])
    for rt in data["api_routes"][:60]:
        parts.append(f"| {rt['framework']} | `{rt['method']}` | `{rt['path']}` | `{rt['file']}` |")
    if not data["api_routes"]:
        parts.append("| (none) | - | - | - |")

    parts.extend(["", "## Referenced Environment Variable Names (Values Never Printed)"])
    if data["env_var_names"]:
        parts.append(", ".join(f"`{k}`" for k in data["env_var_names"]))
    else:
        parts.append("(none referenced)")
    parts.append("")
    return "\n".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deep repository scanner outputting JSON and/or Markdown architecture maps."
    )
    parser.add_argument("path", nargs="?", default=".", help="Repository root path (default: current directory).")
    parser.add_argument("--format", choices=["md", "json", "both"], default="md", help="Output format (default: md).")
    parser.add_argument("--out", type=str, default=None, help="Optional file path to write output.")
    parser.add_argument("--max-depth", type=int, default=4, help="Maximum directory tree depth (default: 4).")
    args = parser.parse_args()

    root = pathlib.Path(args.path).expanduser().resolve()
    if not root.is_dir():
        print(f"ERROR: Directory not found: {root}", file=sys.stderr)
        return 1

    data = scan_repo(root, max_depth=max(1, args.max_depth))
    if args.format == "json":
        output = json.dumps(data, indent=2)
    elif args.format == "both":
        output = render_markdown(data) + "\n---\n```json\n" + json.dumps(data, indent=2) + "\n```\n"
    else:
        output = render_markdown(data)

    if args.out:
        out_path = pathlib.Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Wrote repository map ({args.format}) -> {out_path}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
