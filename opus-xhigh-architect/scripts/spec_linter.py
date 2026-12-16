#!/usr/bin/env python3
"""Spec linter — validate PLAN.md structure against the architectural spec template.

Usage:
    python3 scripts/spec_linter.py [PLAN.md path] [--template TEMPLATE.md]
"""
import argparse
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = [
    "Goal & Non-Goals",
    "System Architecture",
    "Failure Mode Matrix",
    "Verification Contract",
]


def lint(plan_path: Path, template_path: Path | None = None):
    """Validate PLAN.md structure. Returns (ok, messages)."""
    if not plan_path.is_file():
        return False, [f"PLAN.md not found: {plan_path}"]

    content = plan_path.read_text(encoding="utf-8")
    messages = []

    if not content.strip():
        return False, ["PLAN.md is empty"]

    # Check for required top-level sections (case-insensitive heading match)
    headings = re.findall(r"^#+\s+(.+)$", content, flags=re.MULTILINE)
    heading_texts = [h.strip().lower() for h in headings]

    missing = []
    for section in REQUIRED_SECTIONS:
        if section.lower() not in " ".join(heading_texts):
            missing.append(section)

    if missing:
        messages.append(f"Missing required sections: {missing}")

    # Check Failure Mode Matrix has at least 5 entries
    if "failure mode matrix" in heading_texts:
        # Find content under that heading
        failure_idx = heading_texts.index("failure mode matrix")
        following_headings = headings[failure_idx + 1:]
        # Count bullet-like lines before next heading
        failure_section_start = content.find(headings[failure_idx])
        # crude count: look for '- ' or numbered items in the failure section
        failure_block = content[failure_section_start:]
        next_heading_pos = len(failure_block)
        for fh in following_headings:
            pos = failure_block.find(fh)
            if pos != -1 and pos < next_heading_pos:
                next_heading_pos = pos
        failure_body = failure_block[:next_heading_pos]
        bullet_count = len(re.findall(r"^\s*[-*]\s+", failure_body, flags=re.MULTILINE))
        # Also count markdown table rows (failure modes expressed as a table)
        table_rows = len(re.findall(r"^\s*\|[^|]+\|[^|]+\|", failure_body, flags=re.MULTILINE))
        if bullet_count < 5 and table_rows < 5:
            messages.append(f"Failure Mode Matrix needs at least 5 entries (found {bullet_count} bullets / {table_rows} table rows)")

    # Check Verification Contract has commands
    if "verification contract" in heading_texts:
        vc_idx = heading_texts.index("verification contract")
        following_headings = headings[vc_idx + 1:]
        vc_start = content.find(headings[vc_idx])
        vc_block = content[vc_start:]
        next_heading_pos = len(vc_block)
        for fh in following_headings:
            pos = vc_block.find(fh)
            if pos != -1 and pos < next_heading_pos:
                next_heading_pos = pos
        vc_body = vc_block[:next_heading_pos]
        code_blocks = re.findall(r"```(?:bash|sh|shell)?\n(.*?)\n```", vc_block, flags=re.DOTALL)
        if not code_blocks:
            messages.append("Verification Contract needs concrete terminal commands (code blocks)")

    ok = len(messages) == 0
    return ok, messages


def main():
    parser = argparse.ArgumentParser(description="Validate PLAN.md structure")
    parser.add_argument("plan", nargs="?", default="PLAN.md", help="Path to PLAN.md")
    parser.add_argument("--template", help="Path to template file (optional reference)")
    args = parser.parse_args()

    plan_path = Path(args.plan).resolve()
    template_path = Path(args.template).resolve() if args.template else None

    ok, messages = lint(plan_path, template_path)
    if ok:
        print(f"PLAN.md lint OK: {plan_path}")
        sys.exit(0)
    else:
        print(f"PLAN.md lint FAILED: {plan_path}")
        for msg in messages:
            print(f"  - {msg}")
        sys.exit(1)


if __name__ == "__main__":
    main()