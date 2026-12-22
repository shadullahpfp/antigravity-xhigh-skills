#!/usr/bin/env python3
"""Strict PLAN.md specification linter for opus-xhigh-architect v3.

Supports both bullet lists and Markdown tables. Fails non-zero unless ALL
required architectural contract sections exist and contain substantive content:
  1. Goals & Explicit Non-Goals
  2. System Architecture & File Tree
  3. Visual/Media Contract (mandatory when UI/design/video keywords appear)
  4. >= 5 concrete Failure Modes with Mitigations
  5. Executable Verification Contract (runnable commands + expected exit code)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

MEDIA_UI_KEYWORDS = (
    "ui",
    "ux",
    "website",
    "landing page",
    "frontend",
    "carousel",
    "thumbnail",
    "reel cover",
    "graphic",
    "video",
    "audio",
    "caption",
    "motion",
    "playwright",
    "lufs",
    "1080x1920",
    "1080x1350",
    "1280x720",
)


def parse_sections(text: str) -> list[tuple[str, str]]:
    """Split Markdown document into (heading_lower, body) tuples for ## and ### sections."""
    sections: list[tuple[str, str]] = []
    current_heading = ""
    buf: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            if current_heading or buf:
                sections.append((current_heading.strip().lower(), "\n".join(buf).strip()))
            current_heading = m.group(2)
            buf = []
        else:
            buf.append(line)
    if current_heading or buf:
        sections.append((current_heading.strip().lower(), "\n".join(buf).strip()))
    return sections


def find_section_body(sections: list[tuple[str, str]], patterns: tuple[str, ...]) -> str:
    hits = []
    for heading, body in sections:
        if any(re.search(pat, heading) for pat in patterns):
            hits.append(body)
    return "\n\n".join(h for h in hits if h)


def count_failure_modes(body: str) -> int:
    """Count concrete failure modes in Markdown tables OR bullet/numbered lists."""
    table_rows = 0
    bullet_rows = 0
    for line in body.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("|") and s.endswith("|"):
            # Skip separator rows (|---|---|) and header rows
            inner = s.strip("|")
            cells = [c.strip() for c in inner.split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) or c == "" for c in cells):
                continue
            low_first = cells[0].lower()
            low_blob = " ".join(c.lower() for c in cells)
            if low_first in ("#", "id", "no", "failure", "failure mode") or (
                "failure mode" in low_blob and "mitigation" in low_blob
            ):
                continue
            if len(cells) >= 3 and any(len(c) >= 6 for c in cells[-2:]):
                table_rows += 1
        elif re.match(r"^([-*]|\d+\.)\s+", s):
            if len(s) >= 24 and re.search(r"(mitigat|fix|fallback|guard|validate|retry|timeout|lock|prevent|fail fast|abort|reject)", s, re.I):
                bullet_rows += 1
    return max(table_rows, bullet_rows)


def lint_plan(text: str) -> dict[str, Any]:
    sections = parse_sections(text)
    low_full = text.lower()
    checks: list[dict[str, Any]] = []

    def add(name: str, ok: bool, detail: str, required: bool = True) -> None:
        checks.append({"check": name, "ok": ok, "required": required, "detail": detail})

    # 1. Goals & Explicit Non-Goals
    goals_body = find_section_body(sections, (r"\bgoals?\b", r"non-goals?", r"scope"))
    has_goal = bool(goals_body and re.search(r"\bgoal\b", goals_body, re.I))
    has_nongoal = bool(
        re.search(r"non-?goals?|out[- ]of[- ]scope|explicitly excluded", goals_body or low_full, re.I)
    )
    add(
        "goals_and_non_goals",
        has_goal and has_nongoal and len(goals_body) >= 40,
        "contains goals and explicit non-goals" if (has_goal and has_nongoal and len(goals_body) >= 40) else "missing Goals section, explicit Non-Goals, or sufficient detail",
    )

    # 2. System Architecture & File Tree
    arch_body = find_section_body(sections, (r"architecture", r"system design", r"file tree", r"layout", r"module"))
    has_tree = bool(
        re.search(r"(├──|└──|```|\./|[a-z0-9_-]+/[a-z0-9_.-]+)", arch_body, re.I)
        or find_section_body(sections, (r"file tree", r"directory structure"))
    )
    add(
        "architecture_and_file_tree",
        len(arch_body) >= 60 and has_tree,
        "architecture & file tree present" if (len(arch_body) >= 60 and has_tree) else "missing substantive System Architecture or concrete File Tree paths",
    )

    # 3. Visual/Media Contract (required if plan involves UI/design/video)
    needs_visual = any(kw in low_full for kw in MEDIA_UI_KEYWORDS)
    visual_body = find_section_body(
        sections,
        (r"visual", r"media", r"design contract", r"typography", r"safe[- ]?zone", r"audio", r"video spec"),
    )
    if needs_visual:
        ok_vis = len(visual_body) >= 40
        add(
            "visual_media_contract",
            ok_vis,
            "visual/media contract defined" if ok_vis else "UI/design/video detected in plan but Visual/Media Contract section is missing or too thin",
            required=True,
        )
    else:
        add(
            "visual_media_contract",
            True,
            "not triggered (no UI/design/video keywords detected)",
            required=False,
        )

    # 3b. Optional Reference Fidelity Contract (checked if --ref / Reference Fidelity section present)
    ref_body = find_section_body(sections, (r"reference fidelity", r"style lock"))
    if ref_body or re.search(r"\bstyle_lock\.json\b|--ref\b", low_full):
        ok_ref = bool(ref_body and ("style_lock" in ref_body.lower() or "wcag" in ref_body.lower() or "ref_lock" in ref_body.lower()))
        add(
            "reference_fidelity_contract",
            ok_ref,
            "reference fidelity contract locked to style_lock.json / WCAG"
            if ok_ref
            else "plan references --ref or style_lock.json but lacks substantive Reference Fidelity Contract section",
            required=bool(ref_body),
        )

    # 4. >= 5 Failure Modes with Mitigations
    fm_body = find_section_body(sections, (r"failure mode", r"risk", r"edge case", r"mitigation"))
    fm_count = count_failure_modes(fm_body)
    add(
        "failure_modes_min_5",
        fm_count >= 5,
        f"found {fm_count} concrete failure modes with mitigations (minimum 5)",
    )

    # 5. Executable Verification Contract
    ver_body = find_section_body(sections, (r"verification", r"test plan", r"acceptance", r"proof"))
    has_cmd_block = bool(re.search(r"```(?:bash|sh|shell|zsh|console)?\n.+?```", ver_body, re.S))
    has_inline_cmd = bool(re.search(r"`?(python3|node|npm|npx|pytest|ruff|bash|ffmpeg|ffprobe)\s+[^`\n]+", ver_body))
    has_exit_expect = bool(re.search(r"exit\s*(code)?\s*[:=]?\s*`?0`?|\[pass\]|non-zero", ver_body, re.I))
    ok_ver = bool(ver_body) and (has_cmd_block or has_inline_cmd) and has_exit_expect
    add(
        "executable_verification_contract",
        ok_ver,
        "runnable verification commands & expected exit code present"
        if ok_ver
        else "missing Verification Contract with runnable CLI commands and expected exit code 0",
    )

    failed = [c for c in checks if c["required"] and not c["ok"]]
    return {
        "ok": len(failed) == 0,
        "failure_mode_count": fm_count,
        "requires_visual_media_contract": needs_visual,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate PLAN.md against Opus XHigh architectural contract rules."
    )
    parser.add_argument("plan", help="Path to PLAN.md file.")
    parser.add_argument("--json", action="store_true", help="Output JSON validation report.")
    args = parser.parse_args()

    plan_path = pathlib.Path(args.plan).expanduser().resolve()
    if not plan_path.is_file():
        print(f"ERROR: Plan file not found: {plan_path}", file=sys.stderr)
        return 1

    result = lint_plan(plan_path.read_text(encoding="utf-8"))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for item in result["checks"]:
            tag = "PASS" if item["ok"] else "FAIL"
            print(f"[{tag}] {item['check']:<34} — {item['detail']}")
        print(f"\nResult: {'PASS' if result['ok'] else 'FAIL'} ({plan_path.name})")

    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
