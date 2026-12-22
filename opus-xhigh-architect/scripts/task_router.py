#!/usr/bin/env python3
"""Deterministic task router for opus-xhigh-architect v3.

Accepts --task "<description>" and outputs the exact ordered skill chain,
executable scripts to invoke (with SKILL_DIR resolution), recommended open-source
MCP tools, and required Proof-of-Artifact verification gates.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

SKILL_META: dict[str, dict[str, Any]] = {
    "opus-xhigh-architect": {
        "mode": "Architecture & Planning (Opus 5.5 Mode)",
        "scripts": [
            "python3 \"$OPUS_DIR/scripts/repo_mapper.py\" --format md",
            "python3 \"$OPUS_DIR/scripts/spec_linter.py\" PLAN.md",
        ],
        "gate": "spec_linter.py PLAN.md exits 0",
    },
    "carbon-xhigh-engineer": {
        "mode": "Full-Stack Engineering, Debugging & Security (Gemini 4 Carbon Mode)",
        "scripts": [
            "python3 \"$CARBON_DIR/scripts/security_audit.py\" .",
            "python3 \"$CARBON_DIR/scripts/loop_gate.py\" .",
            "python3 \"$CARBON_DIR/scripts/api_smoke.py\" --url http://127.0.0.1:3000/api/health --expect-status 200",
        ],
        "gate": "security_audit.py + loop_gate.py exit 0",
    },
    "sonnet-xhigh-design-craft": {
        "mode": "High-Craft Websites, UI/UX, Carousels & Graphics (Sonnet 5.5 Mode)",
        "scripts": [
            "node \"$SONNET_DIR/scripts/render_graphic.mjs\" --preset ig-portrait --html slide.html --out exports/slide.png --scale 2",
            "node \"$SONNET_DIR/scripts/render_carousel.mjs\" --slides-dir slides --out-dir exports/carousel --preset ig-portrait",
            "node \"$SONNET_DIR/scripts/visual_qa.mjs\" --mode web --html index.html --out-dir qa-output",
        ],
        "gate": "visual_qa.mjs exits 0; every PNG > 20KB with exact 2x pixel dimensions",
    },
    "neon-xhigh-media-video": {
        "mode": "Broadcast AI Video Editing & Motion Studio (Gemini 4 Neon Mode)",
        "scripts": [
            "python3 \"$NEON_DIR/scripts/probe_media.py\" raw.mp4 --json",
            "python3 \"$NEON_DIR/scripts/transcribe_captions.py\" raw.mp4 --out-dir out --aspect 9:16",
            "python3 \"$NEON_DIR/scripts/smart_cut_edl.py\" raw.mp4 --out out/edl.json",
            "python3 \"$NEON_DIR/scripts/auto_edit.py\" --input raw.mp4 --edl out/edl.json --aspect 9:16 --out exports/final.mp4",
            "node \"$NEON_DIR/scripts/motion_render.mjs\" --scenes scenes.json --aspect 9:16 --out exports/motion.mp4",
            "python3 \"$NEON_DIR/scripts/make_qa_sheet.py\" exports/final.mp4 --out exports/qa_sheet.png",
        ],
        "gate": "make_qa_sheet.py exits 0 (non-silent, non-black, yuv420p) + probe_media.py proof",
    },
}


def route_task(task: str) -> dict[str, Any]:
    t = task.lower()
    want_video_raw = any(
        k in t
        for k in ("raw video", "edit video", "raw footage", "footage", "dead air", "caption", "subtitle", "loudnorm", "podcast clip", "reel edit", "jump cut", "trim")
    )
    want_motion = any(
        k in t for k in ("faceless", "motion graphic", "explainer video", "kinetic", "hyperframes", "remotion", "animated video", "title card")
    )
    want_video_any = want_motion or want_video_raw or any(k in t for k in ("video", "reel", "shorts", "tiktok", "mp4"))
    want_graphic = any(
        k in t for k in ("carousel", "thumbnail", "reel cover", "cover", "banner", "poster", "graphic", "slide deck", "svg diagram", "ig ", "instagram")
    )
    want_web = any(
        k in t for k in ("website", "landing page", "portfolio", "dashboard", "frontend", "ui", "ux", "css", "tailwind", "homepage")
    )
    want_code = any(
        k in t
        for k in (
            "api",
            "backend",
            "saas",
            "app",
            "next.js",
            "nextjs",
            "react",
            "fastapi",
            "database",
            "auth",
            "bug",
            "debug",
            "security",
            "refactor",
            "ci",
            "test",
            "server",
            "endpoint",
        )
    )

    chain: list[str] = ["opus-xhigh-architect"]
    profile_tags: list[str] = []
    mcp_tools: list[str] = ["context7", "filesystem"]

    if want_code or want_web:
        profile_tags.append("web-or-app")
    if want_graphic:
        profile_tags.append("graphic-or-carousel")
    if want_video_raw:
        profile_tags.append("raw-video-edit")
    if want_motion:
        profile_tags.append("faceless-motion-video")
    if want_video_any and not (want_video_raw or want_motion):
        profile_tags.append("video-production")

    # Determine optimal ordered skill chain
    if want_web and not want_code:
        chain.extend(["sonnet-xhigh-design-craft", "carbon-xhigh-engineer"])
        mcp_tools.append("playwright")
    elif want_code and want_web:
        chain.extend(["carbon-xhigh-engineer", "sonnet-xhigh-design-craft"])
        mcp_tools.extend(["playwright", "github"])
    elif want_code:
        chain.append("carbon-xhigh-engineer")
        mcp_tools.append("github")

    if (want_graphic or want_motion) and "sonnet-xhigh-design-craft" not in chain:
        chain.append("sonnet-xhigh-design-craft")
        mcp_tools.append("playwright")

    if want_video_any:
        chain.append("neon-xhigh-media-video")

    # Default fallback if prompt is ambiguous
    if len(chain) == 1:
        profile_tags.append("general-engineering")
        chain.append("carbon-xhigh-engineer")

    steps = []
    for idx, skill in enumerate(chain, start=1):
        meta = SKILL_META[skill]
        chosen_scripts = list(meta["scripts"])
        if skill == "neon-xhigh-media-video":
            if want_video_raw and not want_motion:
                chosen_scripts = [s for s in chosen_scripts if "motion_render.mjs" not in s]
            elif want_motion and not want_video_raw:
                chosen_scripts = [
                    s for s in chosen_scripts if any(x in s for x in ("motion_render.mjs", "probe_media.py", "make_qa_sheet.py"))
                ]
        elif skill == "sonnet-xhigh-design-craft":
            if want_graphic and not want_web:
                chosen_scripts = [
                    s
                    for s in chosen_scripts
                    if ("render_graphic.mjs" in s or "render_carousel.mjs" in s or "visual_qa.mjs" in s)
                ]
                chosen_scripts = [s.replace("--mode web", "--mode graphic") for s in chosen_scripts]
            elif want_web and not want_graphic:
                chosen_scripts = [s for s in chosen_scripts if "visual_qa.mjs" in s]
        elif skill == "carbon-xhigh-engineer" and "api" not in t and "server" not in t and "endpoint" not in t:
            chosen_scripts = [s for s in chosen_scripts if "api_smoke.py" not in s]

        steps.append(
            {
                "order": idx,
                "skill": skill,
                "mode": meta["mode"],
                "commands": chosen_scripts,
                "verification_gate": meta["gate"],
            }
        )

    return {
        "task": task,
        "profiles": profile_tags,
        "skill_chain": chain,
        "recommended_mcp": sorted(set(mcp_tools)),
        "steps": steps,
        "rules": [
            "Resolve each SKILL_DIR in order: .agents/skills/<skill> -> ~/.gemini/config/skills/<skill> -> ./<skill>",
            "Never create or overwrite skill scripts inside a user project root.",
            "Do not report completion without real terminal Proof-of-Artifact output.",
        ],
    }


def print_human(plan: dict[str, Any]) -> None:
    print(f"Task: {plan['task']}")
    print(f"Profiles: {', '.join(plan['profiles'])}")
    print(f"Ordered Skill Chain: {' -> '.join(plan['skill_chain'])}")
    print(f"Recommended MCP: {', '.join(plan['recommended_mcp'])}")
    print("\nExecution Plan:")
    for step in plan["steps"]:
        print(f"  {step['order']}. {step['skill']}  [{step['mode']}]")
        for cmd in step["commands"]:
            print(f"       $ {cmd}")
        print(f"       Gate: {step['verification_gate']}")
    print("\nMandatory Rules:")
    for rule in plan["rules"]:
        print(f"  - {rule}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Route a user task to the exact ordered xhigh v3 skill chain and verification gates."
    )
    parser.add_argument("--task", required=True, help="Natural-language task description.")
    parser.add_argument("--json", action="store_true", help="Output JSON routing plan.")
    args = parser.parse_args()

    plan = route_task(args.task)
    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        print_human(plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
