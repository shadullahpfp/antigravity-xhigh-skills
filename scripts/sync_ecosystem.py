#!/usr/bin/env python3
"""Model-adaptive 25-tool open-source ecosystem sync engine (v4.0).

Supports:
  --mode lean|full               Sync lightweight 'core-lean' subset (7 repos) or all 25 entries
  --category <cat>               Filter single category: vibe-coding|ui-design|security|marketing|video-editing
  --pillar <pillar>              Filter single pillar skill
  --target-root <dir>            Project root containing .agents/ (default: .)
  --dry-run                      Preview planned sync without network or disk writes
  --verify                       Verify existing synced directories/CLI readiness offline
  --json                         Structured JSON report
  --help, -h                     Show help and exit
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))

import validate_skills  # noqa: E402

VALID_CATEGORIES = ("vibe-coding", "ui-design", "security", "marketing", "video-editing")


def find_registry(explicit: str | None) -> pathlib.Path:
    if explicit:
        p = pathlib.Path(explicit).expanduser().resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Registry not found: {p}")
        return p
    for cand in (
        REPO_ROOT / "configs" / "ecosystem_25_registry.json",
        pathlib.Path.cwd() / ".agents" / "skills" / "configs" / "ecosystem_25_registry.json",
    ):
        if cand.is_file():
            return cand
    raise FileNotFoundError("configs/ecosystem_25_registry.json not found.")


def find_venv_python(target_root: pathlib.Path) -> pathlib.Path | None:
    for base in (target_root, REPO_ROOT):
        cand = base / ".venv" / "bin" / "python3"
        if cand.is_file():
            return cand
    return None


def filter_tools(
    tools: list[dict[str, Any]],
    mode: str,
    category: str | None,
    pillar: str | None,
) -> list[dict[str, Any]]:
    selected = []
    for item in tools:
        if item.get("status") == "placeholder":
            continue
        if mode == "lean" and item.get("tier") != "core-lean":
            continue
        if category and item.get("category") != category:
            continue
        if pillar and item.get("pillar") != pillar:
            continue
        selected.append(item)
    return selected


def repair_cloned_skills(repo_dir: pathlib.Path) -> int:
    repaired = 0
    for skill_md in repo_dir.rglob("SKILL.md"):
        if ".git" in skill_md.parts:
            continue
        orig = skill_md.read_text(encoding="utf-8", errors="ignore")
        fixed, changed = validate_skills.fix_frontmatter_text(orig)
        if changed:
            skill_md.write_text(fixed, encoding="utf-8")
            repaired += 1
    return repaired


def sync_awesome_design_ref_link(target_root: pathlib.Path, dry_run: bool) -> None:
    src = target_root / ".agents" / "ecosystem" / "ui-design" / "awesome-design-md"
    ref_link = target_root / ".agents" / "references" / "awesome-design-md"
    if dry_run:
        return
    if src.is_dir():
        ref_link.parent.mkdir(parents=True, exist_ok=True)
        if ref_link.is_symlink() or ref_link.exists():
            return
        rel_target = pathlib.Path("..") / "ecosystem" / "ui-design" / "awesome-design-md"
        ref_link.symlink_to(rel_target)


def verify_tool(item: dict[str, Any], target_root: pathlib.Path) -> dict[str, Any]:
    method = item["install_method"]
    dest = target_root / item["target_dir"]
    if method == "git-shallow":
        ok = dest.is_dir() and any(p.name != ".git" for p in dest.iterdir())
        return {"id": item["id"], "pillar": item["pillar"], "method": method, "target": str(dest), "ok": ok, "detail": "cloned" if ok else "not synced"}
    if method in ("npx", "uvx"):
        bin_name = "npx" if method == "npx" else "uvx"
        bin_path = shutil.which(bin_name)
        manifest = dest / "manifest.json"
        ok = bool(bin_path)
        detail = f"{bin_name} present" + (", manifest recorded" if manifest.is_file() else "")
        return {"id": item["id"], "method": method, "target": str(dest), "ok": ok, "detail": detail if ok else f"{bin_name} not in PATH"}
    if method == "pip":
        mod_name = item["id"].replace("-", "_")
        venv_py = find_venv_python(target_root)
        ok = importlib.util.find_spec(mod_name) is not None
        source = "system" if ok else None
        if not ok and venv_py:
            res = subprocess.run([str(venv_py), "-c", f"import {mod_name}"], capture_output=True)
            if res.returncode == 0:
                ok = True
                source = f"venv ({venv_py})"
        return {"id": item["id"], "method": method, "target": str(dest), "ok": ok, "detail": source or "not installed (run bootstrap.sh --media)"}
    return {"id": item["id"], "method": method, "target": str(dest), "ok": False, "detail": "unknown install_method"}


def _sync_result(item: dict[str, Any], dest: pathlib.Path, ok: bool, action: str, **extra: Any) -> dict[str, Any]:
    res = {
        "id": item.get("id", "unknown"),
        "tier": item.get("tier", "extended-xhigh"),
        "category": item.get("category", "ecosystem"),
        "pillar": item.get("pillar", "ecosystem"),
        "method": item.get("install_method", "unknown"),
        "target": str(dest),
        "action": action,
        "ok": ok,
    }
    res.update(extra)
    return res


def sync_tool(item: dict[str, Any], target_root: pathlib.Path, dry_run: bool, fix_skills: bool) -> dict[str, Any]:
    method = item["install_method"]
    dest = target_root / item["target_dir"]

    if dry_run:
        return _sync_result(
            item,
            dest,
            ok=True,
            action=f"dry-run ({method}: {item.get('package') or item['repo_url']})",
        )

    dest.parent.mkdir(parents=True, exist_ok=True)
    if method == "git-shallow":
        has_checkout = (dest / ".git").is_dir() and any(p.name != ".git" for p in dest.iterdir())
        if has_checkout:
            action = "already synced (shallow clone present)"
        else:
            if not shutil.which("git"):
                return _sync_result(item, dest, ok=False, action="git binary missing")
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1")
            res = subprocess.run(
                [
                    "git",
                    "-c",
                    "filter.lfs.smudge=",
                    "-c",
                    "filter.lfs.clean=",
                    "-c",
                    "filter.lfs.process=",
                    "-c",
                    "filter.lfs.required=false",
                    "clone",
                    "--depth",
                    "1",
                    item["repo_url"],
                    str(dest),
                ],
                capture_output=True,
                text=True,
                env=env,
                timeout=120,
            )
            if res.returncode != 0:
                shutil.rmtree(dest, ignore_errors=True)
                return _sync_result(item, dest, ok=False, action=f"git clone failed: {res.stderr.strip()}")
            action = "git clone --depth 1"
        fixed_cnt = repair_cloned_skills(dest) if fix_skills else 0
        if item["id"] == "awesome-design-md":
            sync_awesome_design_ref_link(target_root, dry_run=False)
        return _sync_result(item, dest, ok=True, action=action, skills_yaml_fixed=fixed_cnt)

    if method in ("npx", "uvx"):
        dest.mkdir(parents=True, exist_ok=True)
        manifest = dest / "manifest.json"
        manifest.write_text(json.dumps(item, indent=2) + "\n", encoding="utf-8")
        bin_name = "npx" if method == "npx" else "uvx"
        has_bin = bool(shutil.which(bin_name))
        return _sync_result(
            item,
            dest,
            ok=True,
            action=f"manifest written ({bin_name}={'ready' if has_bin else 'missing'})",
        )

    if method == "pip":
        dest.mkdir(parents=True, exist_ok=True)
        manifest = dest / "manifest.json"
        manifest.write_text(json.dumps(item, indent=2) + "\n", encoding="utf-8")
        return _sync_result(
            item,
            dest,
            ok=True,
            action="manifest recorded (install python wheel via bootstrap.sh --media)",
        )

    return _sync_result(item, dest, ok=False, action=f"unsupported install_method: {method}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Model-adaptive 25-tool open-source ecosystem syncer into .agents/ecosystem/."
    )
    parser.add_argument("--mode", choices=["lean", "full"], default="lean", help="lean (7 core repos) | full (all 25 tools).")
    parser.add_argument("--category", choices=VALID_CATEGORIES, default=None, help="Sync/verify a single ecosystem category.")
    parser.add_argument("--pillar", default=None, help="Optional filter for a specific studio pillar skill.")
    parser.add_argument("--target-root", default=".", help="Target workspace root containing .agents/ (default: .).")
    parser.add_argument("--registry", default=None, help="Optional custom ecosystem_25_registry.json path.")
    parser.add_argument("--dry-run", action="store_true", help="Preview planned ecosystem sync without network/disk changes.")
    parser.add_argument("--verify", action="store_true", help="Verify installed folders/tools offline without cloning.")
    parser.add_argument("--no-fix-skills", action="store_true", help="Skip automatic YAML frontmatter repair on cloned SKILL.md files.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    args = parser.parse_args()

    reg_path = find_registry(args.registry)
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    tools = registry.get("tools", [])
    selected = filter_tools(tools, args.mode, args.category, args.pillar)
    target_root = pathlib.Path(args.target_root).expanduser().resolve()

    if args.verify:
        checks = [verify_tool(t, target_root) for t in selected]
        if args.json:
            print(json.dumps({"mode": args.mode, "count": len(checks), "results": checks}, indent=2))
        else:
            print(f"=== Ecosystem Verify (mode={args.mode}, selected={len(checks)}/{len(tools)}) ===")
            for c in checks:
                print(f"[{'PASS' if c['ok'] else 'MISS'}] {c['id']:<24} ({c['method']}) -> {c['detail']}")
        return 0

    results = [sync_tool(t, target_root, dry_run=args.dry_run, fix_skills=not args.no_fix_skills) for t in selected]
    ok = all(r["ok"] for r in results)
    if args.json:
        print(json.dumps({"ok": ok, "mode": args.mode, "dry_run": args.dry_run, "count": len(results), "results": results}, indent=2))
    else:
        tag = "DRY-RUN" if args.dry_run else ("PASS" if ok else "FAIL")
        print(f"[{tag}] Ecosystem Sync (mode={args.mode}, tools={len(results)}/{len(tools)}, target={target_root / '.agents/ecosystem'})")
        for r in results:
            print(f"  - {r.get('id', 'unknown'):<24} [{r.get('pillar', 'ecosystem')}] -> {r.get('action', '')}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
