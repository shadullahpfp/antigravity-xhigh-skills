#!/usr/bin/env python3
"""Deterministic, model-adaptive task router for opus-xhigh-architect v4.0.

Accepts --task "<description>" (or --start), --mode lean|xhigh, --ref, --template,
and outputs the exact ordered skill chain, execution mode constraints (MCP limits,
atomic batch rules, 2-strike reset), interactive intake protocol, blueprint gate,
and executable Proof-of-Artifact verification gates.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
REPO_ROOT = SKILL_DIR.parent

PRESET_CHOICES = (
    "editorial-grid",
    "swiss-dark",
    "bold-magazine",
    "clean-saas",
    "sky-editorial",
    "cobalt-studio",
    "emerald-creator",
    "offwhite-electric",
)

SKILL_META: dict[str, dict[str, Any]] = {
    "opus-xhigh-architect": {
        "mode": "Universal Entry, Deep Intake & Architecture (Opus Mode)",
        "scripts": [
            'python3 "$OPUS_DIR/scripts/repo_mapper.py" --format md',
            'python3 "$OPUS_DIR/scripts/spec_linter.py" PLAN.md',
        ],
        "gate": "Deep docs/ blueprint locked + user confirmed + spec_linter.py PLAN.md exits 0",
    },
    "agency-web-designer": {
        "mode": "Agency Web Design, Token Extraction & 3-Viewport QA (Web Pillar)",
        "scripts": [
            'node "$AGENCY_WEB_DIR/scripts/web_responsive_qa.mjs" --url http://127.0.0.1:3000 --viewports 1440x900,768x1024,390x844 --out-dir qa-output',
            'node "$SONNET_DIR/scripts/visual_qa.mjs" --mode web --url http://127.0.0.1:3000 --out-dir qa-output',
        ],
        "gate": "web_responsive_qa.mjs (1440/768/390 clean) + visual_qa.mjs exit 0 + qa_*.png inspected",
    },
    "carbon-xhigh-engineer": {
        "mode": "Full-Stack Engineering, Version Gate & Security (Carbon Mode)",
        "scripts": [
            'node "$ROOT_SCRIPTS/pkg_version_gate.mjs" --package-json package.json',
            'bash "$ROOT_SCRIPTS/clean_dev.sh" --check-only',
            'python3 "$CARBON_DIR/scripts/security_audit.py" .',
            'python3 "$CARBON_DIR/scripts/loop_gate.py" .',
            'python3 "$CARBON_DIR/scripts/api_smoke.py" --url http://127.0.0.1:3000/api/health --expect-status 200',
            'bash "$ROOT_SCRIPTS/security_probe.sh" http://127.0.0.1:3000/api/health',
        ],
        "gate": "pkg_version_gate + security_audit.py + loop_gate.py + security_probe.sh exit 0",
    },
    "sonnet-xhigh-design-craft": {
        "mode": "Carousels, Thumbnails, Covers & Graphics Packs (Sonnet Mode)",
        "scripts": [
            'node "$SONNET_DIR/scripts/render_graphic.mjs" --preset ig-portrait --html slide.html --out exports/slide.png --scale 2',
            'node "$SONNET_DIR/scripts/render_carousel.mjs" --slides-dir slides --out-dir exports/carousel --preset ig-portrait',
            'node "$SONNET_DIR/scripts/visual_qa.mjs" --mode graphic --html slide.html --out-dir qa-output',
        ],
        "gate": "visual_qa.mjs exits 0; every PNG > 20KB with exact 2x pixel dimensions",
    },
    "neon-xhigh-media-video": {
        "mode": "Broadcast AI Video Editing & Motion Studio (Neon Mode)",
        "scripts": [
            'python3 "$NEON_DIR/scripts/probe_media.py" raw.mp4 --json',
            'python3 "$NEON_DIR/scripts/transcribe_captions.py" raw.mp4 --out-dir out --aspect 9:16',
            'python3 "$NEON_DIR/scripts/smart_cut_edl.py" raw.mp4 --out out/edl.json',
            'python3 "$NEON_DIR/scripts/auto_edit.py" --input raw.mp4 --edl out/edl.json --aspect 9:16 --out exports/final.mp4',
            'node "$NEON_DIR/scripts/motion_render.mjs" --scenes scenes.json --aspect 9:16 --out exports/motion.mp4',
            'python3 "$NEON_DIR/scripts/make_qa_sheet.py" exports/final.mp4 --out exports/qa_sheet.png',
        ],
        "gate": "docs/VIDEO_BLUEPRINT.md + docs/edl.json pre-render lock; make_qa_sheet.py + probe_media.py exit 0",
    },
}


def load_profile_config(mode: str) -> dict[str, Any]:
    candidates = [
        pathlib.Path.cwd() / ".agents" / "skills" / "configs" / "profiles" / f"{mode}.json",
        REPO_ROOT / "configs" / "profiles" / f"{mode}.json",
        pathlib.Path.home() / ".gemini" / "config" / "skills" / "configs" / "profiles" / f"{mode}.json",
    ]
    for ptr in (
        REPO_ROOT / ".xhigh_origin",
        pathlib.Path.cwd() / ".agents" / "skills" / ".xhigh_origin",
        pathlib.Path.home() / ".gemini" / "config" / "skills" / ".xhigh_origin",
    ):
        if ptr.is_file():
            raw = ptr.read_text(encoding="utf-8").strip()
            if raw:
                candidates.append(pathlib.Path(raw).expanduser().resolve() / "configs" / "profiles" / f"{mode}.json")

    for cand in candidates:
        if cand.is_file():
            try:
                return json.loads(cand.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass

    if mode == "lean":
        return {
            "mode": "lean",
            "active_mcps": ["context7", "chrome-devtools"],
            "max_active_mcps": 2,
            "lazy_load_pillars": 1,
            "max_files_per_turn": 3,
            "parallel_subagents": False,
            "two_strike_reset": {"enabled": True, "max_identical_errors": 2},
        }
    return {
        "mode": "xhigh",
        "active_mcps": ["context7", "chrome-devtools", "playwright"],
        "lazy_load_pillars": 4,
        "max_files_per_turn": 8,
        "parallel_subagents": True,
        "two_strike_reset": {"enabled": True, "max_identical_errors": 2},
    }


def route_task(
    task: str,
    ref: str | None = None,
    template: str | None = None,
    mode: str = "xhigh",
    is_start: bool = False,
) -> dict[str, Any]:
    t = task.strip().lower()
    profile = load_profile_config(mode)

    want_start_intake = is_start or t in ("start", "begin", "init", "new project", "help")
    want_video_raw = any(
        k in t
        for k in (
            "raw video",
            "edit video",
            "raw footage",
            "footage",
            "dead air",
            "caption",
            "subtitle",
            "loudnorm",
            "podcast clip",
            "reel edit",
            "jump cut",
            "trim",
            "youtube",
        )
    )
    want_motion = any(
        k in t
        for k in (
            "faceless",
            "motion graphic",
            "explainer video",
            "launch reel",
            "product launch",
            "kinetic",
            "hyperframes",
            "remotion",
            "animated video",
            "title card",
        )
    )
    want_video_any = want_motion or want_video_raw or any(k in t for k in ("video", "reel", "shorts", "tiktok", "mp4"))
    want_graphic = any(
        k in t
        for k in (
            "carousel",
            "thumbnail",
            "reel cover",
            "cover",
            "banner",
            "poster",
            "graphic",
            "slide deck",
            "svg diagram",
            "ig ",
            "instagram",
        )
    )
    want_web = any(
        k in t
        for k in (
            "website",
            "landing page",
            "portfolio",
            "dashboard",
            "frontend",
            "ui",
            "ux",
            "css",
            "tailwind",
            "homepage",
            "redesign",
            "responsive",
        )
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
    intake_protocols: list[str] = []

    if want_start_intake:
        profile_tags.append("universal-start-intake")
        intake_protocols.extend([
            "references/INTAKE_WEB_APP.md",
            "references/INTAKE_VIDEO.md",
            "references/INTAKE_GRAPHICS.md",
        ])

    if want_code or want_web:
        profile_tags.append("web-or-app")
        intake_protocols.append("references/INTAKE_WEB_APP.md")
    if want_graphic:
        profile_tags.append("graphic-or-carousel")
        intake_protocols.append("references/INTAKE_GRAPHICS.md")
    if want_video_raw:
        profile_tags.append("raw-video-edit")
        intake_protocols.append("references/INTAKE_VIDEO.md")
    if want_motion:
        profile_tags.append("faceless-motion-video")
        intake_protocols.append("references/INTAKE_VIDEO.md")
    if want_video_any and not (want_video_raw or want_motion):
        profile_tags.append("video-production")
        intake_protocols.append("references/INTAKE_VIDEO.md")

    if want_web and not want_code:
        chain.extend(["agency-web-designer", "carbon-xhigh-engineer"])
    elif want_code and want_web:
        chain.extend(["carbon-xhigh-engineer", "agency-web-designer"])
    elif want_code:
        chain.append("carbon-xhigh-engineer")

    if (want_graphic or want_motion) and "sonnet-xhigh-design-craft" not in chain:
        chain.append("sonnet-xhigh-design-craft")

    if want_video_any:
        chain.append("neon-xhigh-media-video")

    if len(chain) == 1 and not want_start_intake:
        profile_tags.append("general-engineering")
        chain.append("carbon-xhigh-engineer")

    # Model-adaptive MCP selection
    if mode == "lean":
        recommended_mcp = list(profile.get("active_mcps", ["context7", "chrome-devtools"]))[:2]
    else:
        mcp_set = set(profile.get("active_mcps", ["context7", "chrome-devtools", "playwright"]))
        if "carbon-xhigh-engineer" in chain:
            mcp_set.add("filesystem")
        recommended_mcp = sorted(mcp_set)

    ref_lock_cmds: list[str] = []
    if ref or template:
        if template:
            ref_lock_cmds.append(
                f'python3 "$ROOT_SCRIPTS/ref_lock.py" --template {template} --out style_lock.json --emit-css design_tokens.css'
            )
        else:
            ref_lock_cmds.append(
                f'python3 "$ROOT_SCRIPTS/ref_lock.py" --ref "{ref}" --out style_lock.json --emit-css design_tokens.css'
            )

    steps = []
    if ref_lock_cmds:
        steps.append(
            {
                "order": 1,
                "skill": "ref-lock",
                "mode": "Universal Reference & Smart Surface Lock",
                "commands": ref_lock_cmds,
                "verification_gate": "style_lock.json + WCAG-safe design_tokens.css emitted (exit 0)",
            }
        )

    start_order = len(steps) + 1
    for idx, skill in enumerate(chain, start=start_order):
        meta = SKILL_META[skill]
        chosen_scripts = list(meta["scripts"])
        if skill == "neon-xhigh-media-video":
            if want_video_raw and not want_motion:
                chosen_scripts = [s for s in chosen_scripts if "motion_render.mjs" not in s]
            elif want_motion and not want_video_raw:
                chosen_scripts = [
                    s for s in chosen_scripts if any(x in s for x in ("motion_render.mjs", "probe_media.py", "make_qa_sheet.py"))
                ]
            if ref or template:
                chosen_scripts = [
                    s.replace("--aspect 9:16", "--aspect 9:16 --style-lock style_lock.json")
                    if ("transcribe_captions.py" in s or "motion_render.mjs" in s)
                    else s
                    for s in chosen_scripts
                ]
        elif skill == "sonnet-xhigh-design-craft":
            if ref or template:
                chosen_scripts = [
                    s + " --ref style_lock.json" if ("render_graphic.mjs" in s or "render_carousel.mjs" in s) else s
                    for s in chosen_scripts
                ]
        elif skill == "agency-web-designer":
            if ref or template:
                chosen_scripts = [
                    'python3 "$ROOT_SCRIPTS/ref_lock.py" --ref style_lock.json --emit-css design_tokens.css',
                    *chosen_scripts,
                ]
        elif skill == "carbon-xhigh-engineer":
            if "api" not in t and "server" not in t and "endpoint" not in t and not want_code:
                chosen_scripts = [s for s in chosen_scripts if "api_smoke.py" not in s and "security_probe.sh" not in s]

        steps.append(
            {
                "order": idx,
                "skill": skill,
                "mode": meta["mode"],
                "commands": chosen_scripts,
                "verification_gate": meta["gate"],
            }
        )

    intake_protocols = list(dict.fromkeys(intake_protocols))
    blueprint_gate = (
        "Complete deep interactive intake, lock docs/ blueprints + PLAN.md, and wait for user 'build' or 'render' confirmation."
        if intake_protocols
        else "Run preflight check & spec_linter.py PLAN.md before implementation."
    )

    rules = [
        "Resolve each SKILL_DIR in order: .agents/skills/<skill> -> ~/.gemini/config/skills/<skill> -> ./<skill>",
        "Never write code, graphics, or video until deep intake & docs/ blueprint lock are confirmed by user.",
        f"Mode={mode}: active MCPs={', '.join(recommended_mcp)}; lazy_load_pillars={profile.get('lazy_load_pillars')}; max_files_per_turn={profile.get('max_files_per_turn')}.",
        "2-Strike Reset: If the same error repeats twice, STOP guessing -> run guardrail scripts + fetch live docs via context7.",
        "When --ref or --template is supplied, run scripts/ref_lock.py FIRST and propagate style_lock.json to every downstream skill.",
        "Never create or overwrite skill scripts inside a user project root; never claim done without terminal Proof-of-Artifact.",
    ]

    return {
        "version": "4.0",
        "task": task,
        "mode": mode,
        "reference": ref or template,
        "profiles": profile_tags or ["interactive-track-selection"],
        "skill_chain": chain,
        "intake_protocols": intake_protocols,
        "blueprint_gate": blueprint_gate,
        "recommended_mcp": recommended_mcp,
        "execution_constraints": {
            "active_mcps": recommended_mcp,
            "lazy_load_pillars": profile.get("lazy_load_pillars", 1 if mode == "lean" else 4),
            "max_files_per_turn": profile.get("max_files_per_turn", 3 if mode == "lean" else 8),
            "parallel_subagents": bool(profile.get("parallel_subagents", mode == "xhigh")),
            "two_strike_reset": profile.get("two_strike_reset", {"enabled": True, "max_identical_errors": 2}),
        },
        "steps": steps,
        "rules": rules,
    }


def print_human(plan: dict[str, Any]) -> None:
    print(f"Task: {plan['task']}  (mode={plan['mode']})")
    print(f"Profiles: {', '.join(plan['profiles'])}")
    print(f"Ordered Skill Chain: {' -> '.join(plan['skill_chain'])}")
    print(f"Recommended MCP ({len(plan['recommended_mcp'])}): {', '.join(plan['recommended_mcp'])}")
    ec = plan["execution_constraints"]
    print(
        f"Execution Constraints: lazy_load_pillars={ec['lazy_load_pillars']} | "
        f"max_files_per_turn={ec['max_files_per_turn']} | two_strike_reset=ON"
    )
    if plan["intake_protocols"]:
        print(f"Intake Protocols: {', '.join(plan['intake_protocols'])}")
    print(f"Blueprint Gate: {plan['blueprint_gate']}")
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
        description="Model-adaptive universal task router for antigravity-xhigh-skills v4.0."
    )
    parser.add_argument("--task", default="start", help="Natural-language task description (or 'start').")
    parser.add_argument("--start", action="store_true", help="Trigger universal interactive track selection & intake.")
    parser.add_argument("--mode", choices=["lean", "xhigh"], default="xhigh", help="Execution mode: lean (fast/free) | xhigh (frontier).")
    parser.add_argument("--ref", default=None, help="Optional reference image, HTML, URL, dir, or style_lock.json to lock DNA first.")
    parser.add_argument("--template", default=None, help=f"Optional preset kit: {' | '.join(PRESET_CHOICES)}.")
    parser.add_argument("--json", action="store_true", help="Output JSON routing plan.")
    args = parser.parse_args()

    plan = route_task(args.task, ref=args.ref, template=args.template, mode=args.mode, is_start=args.start)
    if args.json:
        print(json.dumps(plan, indent=2))
    else:
        print_human(plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
