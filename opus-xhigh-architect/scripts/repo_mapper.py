#!/usr/bin/env python3
"""Repository mapper — scan repos and output JSON tree and Markdown tree.

Usage:
    python3 scripts/repo_mapper.py [root_dir] [--format json|md] [--out FILE]
"""
import argparse
import json
import os
import sys
from pathlib import Path


def scan_tree(root: Path, max_depth: int = 5, ignore_dirs=None, ignore_files=None):
    if ignore_dirs is None:
        ignore_dirs = {".git", "__pycache__", "node_modules", ".venv", "venv", ".gemini"}
    if ignore_files is None:
        ignore_files = {".DS_Store"}

    def _walk(dir_path: Path, current_depth: int):
        entries = []
        try:
            children = sorted(dir_path.iterdir())
        except PermissionError:
            return entries
        for child in children:
            if child.name in ignore_dirs:
                continue
            if child.is_file() and child.name in ignore_files:
                continue
            if current_depth >= max_depth:
                entries.append({"name": child.name, "type": "dir" if child.is_dir() else "file"})
                continue
            if child.is_dir():
                entries.append({
                    "name": child.name,
                    "type": "directory",
                    "children": _walk(child, current_depth + 1),
                })
            else:
                entries.append({"name": child.name, "type": "file"})
        return entries

    return {
        "root": str(root.resolve()),
        "children": _walk(root, 0),
    }


def tree_to_md(children, indent=0):
    lines = []
    prefix = "  " * indent
    for entry in children:
        if entry["type"] == "directory":
            lines.append(f"{prefix}- **{entry['name']}/**")
            lines.extend(tree_to_md(entry.get("children", []), indent + 1))
        else:
            lines.append(f"{prefix}- {entry['name']}")
    return lines


def main():
    parser = argparse.ArgumentParser(description="Scan repos and output JSON / Markdown tree")
    parser.add_argument("root_dir", nargs="?", default=".", help="Root directory to scan")
    parser.add_argument("--format", choices=["json", "md"], default="json", help="Output format")
    parser.add_argument("--out", help="Output file path (default: stdout)")
    parser.add_argument("--max-depth", type=int, default=5, help="Maximum scan depth")
    args = parser.parse_args()

    root = Path(args.root_dir).resolve()
    if not root.is_dir():
        print(f"Error: {root} is not a directory", file=sys.stderr)
        sys.exit(1)

    data = scan_tree(root, max_depth=args.max_depth)

    if args.format == "json":
        output = json.dumps(data, indent=2)
    else:
        md_lines = [f"# Repository Tree: {root.name}"]
        md_lines.append("")
        md_lines.extend(tree_to_md(data["children"]))
        output = "\n".join(md_lines)

    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
        print(f"Written to {args.out}")
    else:
        print(output)


if __name__ == "__main__":
    main()