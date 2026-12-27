#!/usr/bin/env python3
"""Strict YAML frontmatter, token budget & contract validator for SKILL.md files (v4.0).

Supports:
  --root <dir>        Root directory to scan for SKILL.md files (default: repo root)
  --max-tokens <n>    Maximum approximate token budget per SKILL.md (default: 1800)
  --fix               Auto-quote unquoted YAML frontmatter scalars containing colons (': ')
  --json              Emit structured JSON report
  --help, -h          Show help and exit
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def estimate_tokens(text: str) -> int:
    words = len(re.findall(r"\S+", text))
    return max(1, int(round(words * 1.35)))


def parse_frontmatter_lines(raw_lines: list[str]) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    parsed: dict[str, str] = {}
    current_key: str | None = None

    for idx, raw in enumerate(raw_lines, start=2):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not raw.startswith((" ", "\t")):
            if ":" not in raw:
                errors.append(f"line {idx}: missing ':' in top-level YAML mapping entry '{stripped}'")
                continue
            key, val = raw.split(":", 1)
            key_clean = key.strip()
            val_clean = val.strip()
            current_key = key_clean

            if val_clean and val_clean[0] not in ('"', "'", "|", ">"):
                # Unquoted YAML scalar with ': ' breaks strict YAML parsers
                if ": " in val_clean or val_clean.endswith(":"):
                    errors.append(
                        f"line {idx}: unquoted ':' in YAML value for '{key_clean}' (wrap description in double quotes)"
                    )
            if (val_clean.startswith('"') and not val_clean.endswith('"')) or (
                val_clean.startswith("'") and not val_clean.endswith("'")
            ):
                errors.append(f"line {idx}: unterminated quoted string for '{key_clean}'")
            parsed[key_clean] = val_clean.strip('"').strip("'")
        elif current_key:
            if ": " in stripped and not parsed[current_key].startswith(('"', "'")):
                errors.append(
                    f"line {idx}: unquoted ': ' inside folded scalar under '{current_key}'"
                )
            parsed[current_key] = (parsed[current_key] + " " + stripped).strip()
        else:
            errors.append(f"line {idx}: unexpected indented line '{stripped}'")

    return parsed, errors


def fix_frontmatter_text(text: str) -> tuple[str, bool]:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text, False
    close_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            close_idx = i
            break
    if close_idx is None:
        return text, False

    changed = False
    new_fm: list[str] = [lines[0]]
    for raw in lines[1:close_idx]:
        nl = "\n" if raw.endswith("\n") else ""
        body = raw.rstrip("\r\n")
        if ":" in body and not body.startswith((" ", "\t")) and not body.strip().startswith("#"):
            k, v = body.split(":", 1)
            vs = v.strip()
            if vs and vs[0] not in ('"', "'", "|", ">") and (": " in vs or vs.endswith(":")):
                escaped = vs.replace('"', '\\"')
                new_fm.append(f'{k}: "{escaped}"{nl}')
                changed = True
                continue
        new_fm.append(raw)
    new_fm.extend(lines[close_idx:])
    return "".join(new_fm), changed


CORE_STUDIO_SKILLS = frozenset({
    "opus-xhigh-architect",
    "agency-web-designer",
    "carbon-xhigh-engineer",
    "sonnet-xhigh-design-craft",
    "neon-xhigh-media-video",
})


def validate_skill_file(
    skill_md: pathlib.Path,
    max_tokens: int,
    apply_fix: bool = False,
    enforce_studio_rules: bool | None = None,
) -> dict[str, Any]:
    skill_dir = skill_md.parent
    skill_name = skill_dir.name
    actual_entries = {p.name for p in skill_dir.iterdir()} if skill_dir.is_dir() else set()
    issues: list[str] = []
    warnings: list[str] = []
    is_core = skill_name in CORE_STUDIO_SKILLS if enforce_studio_rules is None else enforce_studio_rules

    if "SKILL.md" not in actual_entries:
        issues.append("exact uppercase SKILL.md filename missing")

    if apply_fix:
        orig = skill_md.read_text(encoding="utf-8")
        fixed, did_change = fix_frontmatter_text(orig)
        if did_change:
            skill_md.write_text(fixed, encoding="utf-8")

    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    tokens = estimate_tokens(text)

    if not lines or lines[0].strip() != "---":
        issues.append("missing opening '---' YAML frontmatter delimiter")
        close_idx = -1
    else:
        close_idx = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), -1)
        if close_idx == -1:
            issues.append("missing closing '---' YAML frontmatter delimiter")

    frontmatter: dict[str, str] = {}
    if close_idx > 0:
        frontmatter, fm_errors = parse_frontmatter_lines(lines[1:close_idx])
        issues.extend(fm_errors)
        if frontmatter.get("name") != skill_name:
            issues.append(f"frontmatter name '{frontmatter.get('name', '')}' != directory '{skill_name}'")
        if not frontmatter.get("description"):
            issues.append("frontmatter 'description' missing or empty")

    studio_issues: list[str] = []
    if tokens > max_tokens:
        studio_issues.append(f"root SKILL.md ~{tokens} tokens exceeds lean budget {max_tokens} (move checklists to references/)")

    low = text.lower()
    if f".agents/skills/{skill_name}" not in text or f".gemini/config/skills/{skill_name}" not in text:
        studio_issues.append("missing complete SKILL_DIR resolution order")
    if not ("never" in low or "forbid" in low) or "project root" not in low:
        studio_issues.append("missing rule forbidding creating/overwriting skill scripts inside project root")
    if "proof-of-artifact" not in low and "proof of artifact" not in low:
        studio_issues.append("missing Proof-of-Artifact verification requirement")

    if is_core:
        issues.extend(studio_issues)
    else:
        warnings.extend(studio_issues)

    return {
        "skill": skill_name,
        "path": str(skill_md),
        "tokens": tokens,
        "max_tokens": max_tokens,
        "core_studio": is_core,
        "ok": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
    }


def discover_skill_files(root: pathlib.Path) -> list[pathlib.Path]:
    found: list[pathlib.Path] = []
    search_roots = [root]
    if (root / "skills").is_dir():
        search_roots.append(root / "skills")
    seen: set[pathlib.Path] = set()
    for base in search_roots:
        for sub in sorted(base.iterdir()):
            if not sub.is_dir() or sub.name.startswith((".", "node_modules", "__pycache__")):
                continue
            for entry in sub.iterdir():
                if entry.is_file() and entry.name.lower() == "skill.md":
                    resolved = entry.resolve()
                    if resolved not in seen:
                        found.append(entry)
                        seen.add(resolved)
                    break
    return found


def check_brain_routing(brain_path: pathlib.Path, required_skills: list[str]) -> tuple[bool, list[str]]:
    issues: list[str] = []
    if not brain_path.is_file():
        return False, [f"brain.md missing at {brain_path}"]
    text = brain_path.read_text(encoding="utf-8")
    for s in required_skills:
        if s not in text:
            issues.append(f"core skill '{s}' is not registered in {brain_path.name}")
    low = text.lower()
    for token in ("1:1 reference-faithful", "font-variant-ligatures: none", "--no-branding", "-14 lufs"):
        if token not in low:
            issues.append(f"{brain_path.name} missing Studio Craft rule '{token}'")
    return len(issues) == 0, issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate SKILL.md YAML frontmatter, token budgets, and brain.md routing.")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Directory containing skill folders (default: repo root).")
    parser.add_argument(
        "--skills",
        nargs="+",
        help="Explicit skill folder names to strictly validate (space- or comma-separated); skips unlisted folders.",
    )
    parser.add_argument("--max-tokens", type=int, default=1800, help="Max token budget per root SKILL.md (default: 1800).")
    parser.add_argument("--fix", action="store_true", help="Auto-quote broken unquoted YAML colons in frontmatter.")
    parser.add_argument("--json", action="store_true", help="Print JSON validation report.")
    args = parser.parse_args()

    root = pathlib.Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"[FAIL] Root directory not found: {root}", file=sys.stderr)
        return 1

    skill_files = discover_skill_files(root)
    requested_skills: list[str] = []
    if args.skills:
        for raw_item in args.skills:
            for part in raw_item.split(","):
                name = part.strip()
                if name and name not in requested_skills:
                    requested_skills.append(name)

    if requested_skills:
        by_name = {p.parent.name: p for p in skill_files}
        results = []
        for sname in requested_skills:
            if sname in by_name:
                results.append(
                    validate_skill_file(
                        by_name[sname],
                        max_tokens=args.max_tokens,
                        apply_fix=args.fix,
                        enforce_studio_rules=True,
                    )
                )
            else:
                results.append(
                    {
                        "skill": sname,
                        "path": str(root / sname / "SKILL.md"),
                        "tokens": 0,
                        "max_tokens": args.max_tokens,
                        "core_studio": True,
                        "ok": False,
                        "issues": [f"requested skill '{sname}/SKILL.md' not found under {root}"],
                        "warnings": [],
                    }
                )
    else:
        if not skill_files:
            print(f"[FAIL] No SKILL.md files found under {root}", file=sys.stderr)
            return 1
        results = [validate_skill_file(p, max_tokens=args.max_tokens, apply_fix=args.fix) for p in skill_files]

    brain_report: dict[str, Any] | None = None
    brain_path = root / "brain.md"
    if root == REPO_ROOT or brain_path.is_file():
        checked_core = requested_skills if requested_skills else sorted(CORE_STUDIO_SKILLS | {
            r["skill"] for r in results if r.get("core_studio")
        })
        b_ok, b_issues = check_brain_routing(brain_path, checked_core)
        brain_report = {"path": str(brain_path), "ok": b_ok, "issues": b_issues, "checked_skills": checked_core}
    else:
        b_ok = True

    ok = all(r["ok"] for r in results) and b_ok

    if args.json:
        payload: dict[str, Any] = {"ok": ok, "root": str(root), "skills": results}
        if brain_report is not None:
            payload["brain"] = brain_report
        print(json.dumps(payload, indent=2))
    else:
        for r in results:
            if not r["ok"]:
                tag = "FAIL"
            elif r.get("warnings"):
                tag = "WARN"
            else:
                tag = "PASS"
            print(f"[{tag}] {r['skill']:<28} (~{r['tokens']}/{r['max_tokens']} tokens)")
            for iss in r["issues"]:
                print(f"       - {iss}")
            for warn in r.get("warnings", []):
                print(f"       [warn] {warn}")
        if brain_report is not None:
            b_tag = "PASS" if brain_report["ok"] else "FAIL"
            print(f"[{b_tag}] {'brain.md':<28} ({len(brain_report['checked_skills'])} core skills registered)")
            for b_iss in brain_report["issues"]:
                print(f"       - {b_iss}")
        warn_cnt = sum(1 for r in results if r["ok"] and r.get("warnings"))
        warn_suffix = f" ({warn_cnt} third-party warn)" if warn_cnt else ""
        print(f"\n[{'PASS' if ok else 'FAIL'}] Validated {len(results)} SKILL.md files{warn_suffix}.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
