#!/usr/bin/env python3
"""Strict Master Gatekeeper for antigravity-xhigh-skills v3 Production Studio Edition.

Supports:
  --phase 1         Validate Phase 1 root engine, MCP pack, installer, syntax & anti-stub rules
  --phase 2         Validate all 4 studio skills (frontmatter, SKILL_DIR, Proof-of-Artifact, --help, anti-stub)
  --skill <name>    Validate a single skill thoroughly
  --all             Run Phase 1 + Phase 2 + full real E2E smoke tests
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Callable

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL_NAMES = [
    "opus-xhigh-architect",
    "agency-web-designer",
    "carbon-xhigh-engineer",
    "sonnet-xhigh-design-craft",
    "neon-xhigh-media-video",
]
SKILL_DIRS = [REPO_ROOT / name for name in SKILL_NAMES]
CHECK_SETUP = REPO_ROOT / "scripts" / "check_setup.py"
BOOTSTRAP = REPO_ROOT / "scripts" / "bootstrap.sh"
REF_LOCK = REPO_ROOT / "scripts" / "ref_lock.py"
VALIDATE_SKILLS = REPO_ROOT / "scripts" / "validate_skills.py"
MCP_DOCTOR = REPO_ROOT / "scripts" / "mcp_doctor.py"
SYNC_ECOSYSTEM = REPO_ROOT / "scripts" / "sync_ecosystem.py"
PKG_GATE = REPO_ROOT / "scripts" / "pkg_version_gate.mjs"
CLEAN_DEV = REPO_ROOT / "scripts" / "clean_dev.sh"
SEC_PROBE = REPO_ROOT / "scripts" / "security_probe.sh"
GATE = REPO_ROOT / "scripts" / "gate_check.py"
INSTALL_SH = REPO_ROOT / "install.sh"
START_PROMPT = REPO_ROOT / "START_PROMPT.md"
RECOMMENDED_MCP = REPO_ROOT / "configs" / "recommended-mcp.json"
ECOSYSTEM_REGISTRY = REPO_ROOT / "configs" / "ecosystem_25_registry.json"
STYLE_LOCK_SCHEMA = REPO_ROOT / "configs" / "style_lock.schema.json"
PROFILE_LEAN = REPO_ROOT / "configs" / "profiles" / "lean.json"
PROFILE_XHIGH = REPO_ROOT / "configs" / "profiles" / "xhigh.json"
OPEN_SOURCE_STACK = REPO_ROOT / "configs" / "OPEN_SOURCE_STACK.md"
README_MD = REPO_ROOT / "README.md"

REQUIRED_MCP_PACKAGES = {
    "playwright": "@playwright/mcp",
    "context7": "@upstash/context7-mcp",
    "filesystem": "@modelcontextprotocol/server-filesystem",
    "fetch": "@modelcontextprotocol/server-fetch",
    "github": "@modelcontextprotocol/server-github",
}

SMOKE_DIR = pathlib.Path("/tmp/xhigh_v3_smoke")
PORTABILITY_DIR = pathlib.Path("/tmp/xhigh_portability_check")


def emit(status: str, label: str, detail: str = "") -> None:
    suffix = f" — {detail}" if detail else ""
    print(f"[{status}] {label:<38}{suffix}", flush=True)


def run_args(args: list[str], cwd: pathlib.Path | None = None, timeout: int = 180) -> tuple[int, str, str]:
    try:
        res = subprocess.run(
            args,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return res.returncode, res.stdout.strip(), res.stderr.strip()
    except FileNotFoundError as exc:
        return 127, "", f"not found: {exc}"
    except subprocess.TimeoutExpired:
        return 124, "", f"timed out after {timeout}s"
    except Exception as exc:
        return 1, "", str(exc)


def check_json_file(path: pathlib.Path) -> tuple[bool, str]:
    try:
        json.loads(path.read_text(encoding="utf-8"))
        return True, "valid JSON"
    except Exception as exc:
        return False, f"invalid JSON in {path.name}: {exc}"


def check_py_syntax_and_stubs(path: pathlib.Path) -> tuple[bool, str]:
    try:
        py_compile.compile(str(path), doraise=True)
    except py_compile.PyCompileError as exc:
        return False, f"py_compile failed: {exc.msg}"

    text = path.read_text(encoding="utf-8")
    code_lines = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if len(code_lines) < 15:
        return False, f"too short / stub script ({len(code_lines)} non-comment lines < 15)"

    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return False, f"AST parse failed: {exc}"

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            body = list(node.body)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
                body = body[1:]
            if not body:
                return False, f"empty function stub: {node.name}"
            if len(body) == 1:
                stmt = body[0]
                if isinstance(stmt, ast.Pass):
                    return False, f"pass-only stub function: {node.name}"
                if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant) and stmt.value.value is Ellipsis:
                    return False, f"ellipsis stub function: {node.name}"
                if isinstance(stmt, ast.Raise) and isinstance(stmt.exc, ast.Call):
                    func = stmt.exc.func
                    if isinstance(func, ast.Name) and func.id == "NotImplementedError":
                        return False, f"NotImplementedError stub function: {node.name}"

    if re.search(r"#\s*(TODO|FIXME)\b", text):
        return False, "contains TODO/FIXME placeholder comment"
    return True, f"ok ({len(code_lines)} lines)"


def check_js_syntax_and_stubs(path: pathlib.Path) -> tuple[bool, str]:
    rc, _, err = run_args(["node", "--check", str(path)], timeout=20)
    if rc != 0:
        return False, f"node --check failed: {err}"
    text = path.read_text(encoding="utf-8")
    code_lines = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("//")]
    if len(code_lines) < 15:
        return False, f"too short / stub script ({len(code_lines)} non-comment lines < 15)"
    if re.search(r"//\s*(TODO|FIXME|STUB)\b", text):
        return False, "contains TODO/FIXME/STUB placeholder comment"
    if re.search(r"\bfunction\s+[A-Za-z0-9_]+\s*\([^)]*\)\s*\{\s*\}", text):
        return False, "contains empty function stub"
    return True, f"ok ({len(code_lines)} lines)"


def check_bash_syntax_and_stubs(path: pathlib.Path) -> tuple[bool, str]:
    rc, _, err = run_args(["bash", "-n", str(path)], timeout=20)
    if rc != 0:
        return False, f"bash -n failed: {err}"
    text = path.read_text(encoding="utf-8")
    code_lines = [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if len(code_lines) < 15:
        return False, f"too short / stub script ({len(code_lines)} non-comment lines < 15)"
    if re.search(r"#\s*(TODO|FIXME)\b", text):
        return False, "contains TODO/FIXME placeholder comment"
    return True, f"ok ({len(code_lines)} lines)"


def check_help_flag(path: pathlib.Path) -> tuple[bool, str]:
    if path.suffix == ".py":
        cmd = [sys.executable, str(path), "--help"]
    elif path.suffix in (".mjs", ".js"):
        cmd = ["node", str(path), "--help"]
    elif path.suffix == ".sh":
        cmd = ["bash", str(path), "--help"]
    else:
        return True, "skipped"
    rc, out, err = run_args(cmd, timeout=25)
    if rc != 0:
        return False, f"--help exited {rc}: {err or out}"
    if len((out + err).strip()) < 10:
        return False, "--help produced empty output"
    return True, "--help exit 0"


def check_yaml_frontmatter(skill_md: pathlib.Path, expected_name: str) -> tuple[bool, str]:
    text = skill_md.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return False, "missing opening --- YAML frontmatter"
    try:
        close_idx = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return False, "missing closing --- YAML frontmatter"

    front: dict[str, str] = {}
    current_key: str | None = None
    for raw in lines[1:close_idx]:
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        if not raw.startswith((" ", "\t")) and ":" in raw:
            k, v = raw.split(":", 1)
            current_key = k.strip()
            front[current_key] = v.strip().strip('"').strip("'")
        elif current_key:
            front[current_key] = (front[current_key] + " " + raw.strip()).strip()

    for key in ("name", "description"):
        if not front.get(key):
            return False, f"frontmatter missing non-empty '{key}'"
    if front["name"] != expected_name:
        return False, f"frontmatter name '{front['name']}' != '{expected_name}'"
    return True, "frontmatter valid"


def check_skill_contract(skill_path: pathlib.Path) -> tuple[bool, str]:
    skill_md = skill_path / "SKILL.md"
    if not skill_md.is_file():
        return False, "uppercase SKILL.md missing"
    # Verify exact uppercase case even on case-insensitive macOS APFS
    actual_names = {p.name for p in skill_path.iterdir()}
    if "SKILL.md" not in actual_names:
        return False, f"SKILL.md casing mismatch (found: {sorted(n for n in actual_names if n.lower() == 'skill.md')})"

    ok, msg = check_yaml_frontmatter(skill_md, skill_path.name)
    if not ok:
        return False, msg

    text = skill_md.read_text(encoding="utf-8")
    low = text.lower()
    expected_paths = [
        f".agents/skills/{skill_path.name}",
        f".gemini/config/skills/{skill_path.name}",
        f"./{skill_path.name}",
    ]
    for ep in expected_paths:
        if ep not in text:
            return False, f"SKILL.md missing SKILL_DIR resolution entry: {ep}"
    if "skill_dir" not in low:
        return False, "SKILL.md missing SKILL_DIR resolution block"
    if not ("forbid" in low or "never" in low) or "project root" not in low:
        return False, "SKILL.md missing rule forbidding creating/overwriting skill scripts in project root"
    if "proof-of-artifact" not in low and "proof of artifact" not in low:
        return False, "SKILL.md missing mandatory Proof-of-Artifact rule"
    return True, "SKILL.md contract verified"


def check_mcp_pack() -> tuple[bool, str]:
    if not RECOMMENDED_MCP.is_file():
        return False, "configs/recommended-mcp.json missing"
    try:
        raw = RECOMMENDED_MCP.read_text(encoding="utf-8")
        data = json.loads(raw)
    except Exception as exc:
        return False, f"invalid JSON: {exc}"
    servers = data.get("mcpServers", {})
    for key, pkg in REQUIRED_MCP_PACKAGES.items():
        if key not in servers:
            return False, f"missing MCP server '{key}'"
        args_blob = " ".join(str(a) for a in servers[key].get("args", []))
        if pkg not in args_blob:
            return False, f"MCP server '{key}' missing expected package '{pkg}'"
    # Zero hardcoded secrets check
    if re.search(r"(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,})", raw):
        return False, "hardcoded secret detected in recommended-mcp.json"
    return True, f"{len(servers)} MCP servers wired cleanly"


def run_phase1() -> bool:
    print("\n=== Phase 1 Gate: Root Engine, MCP Pack, Installer & Gatekeeper ===", flush=True)
    checks: list[tuple[str, Callable[[], tuple[bool, str]]]] = []

    def check_layout() -> tuple[bool, str]:
        missing = []
        for d in ("scripts", "configs", *SKILL_NAMES):
            if not (REPO_ROOT / d).is_dir():
                missing.append(d)
        for f in (
            INSTALL_SH,
            START_PROMPT,
            CHECK_SETUP,
            BOOTSTRAP,
            REF_LOCK,
            VALIDATE_SKILLS,
            MCP_DOCTOR,
            SYNC_ECOSYSTEM,
            PKG_GATE,
            CLEAN_DEV,
            SEC_PROBE,
            GATE,
            RECOMMENDED_MCP,
            ECOSYSTEM_REGISTRY,
            STYLE_LOCK_SCHEMA,
            PROFILE_LEAN,
            PROFILE_XHIGH,
            OPEN_SOURCE_STACK,
            REPO_ROOT / ".gitignore",
        ):
            if not f.is_file():
                missing.append(str(f.relative_to(REPO_ROOT)))
        for s in SKILL_DIRS:
            names = {p.name for p in s.iterdir()} if s.is_dir() else set()
            if "SKILL.md" not in names:
                missing.append(f"{s.name}/SKILL.md (exact uppercase)")
        return (len(missing) == 0, "layout complete" if not missing else f"missing: {', '.join(missing)}")

    def check_setup_json() -> tuple[bool, str]:
        rc, out, err = run_args([sys.executable, str(CHECK_SETUP), "--json"], timeout=30)
        if rc != 0:
            return False, f"exit {rc}: {err}"
        try:
            data = json.loads(out)
        except Exception as exc:
            return False, f"invalid JSON output: {exc}"
        for section in ("core", "design", "video_studio", "code_qa", "mcp", "fix_hints"):
            if section not in data:
                return False, f"missing section '{section}' in check_setup JSON"
        return True, "valid structured JSON"

    def check_bootstrap_plugins_merge() -> tuple[bool, str]:
        with tempfile.TemporaryDirectory(prefix="xhigh_mcp_test_") as td:
            target = pathlib.Path(td) / "mcp.json"
            existing = {"mcpServers": {"custom-user": {"command": "echo", "args": ["ok"]}}}
            target.write_text(json.dumps(existing), encoding="utf-8")
            rc, out, err = run_args(["bash", str(BOOTSTRAP), "--plugins", "--target", str(target)], timeout=20)
            if rc != 0:
                return False, f"bootstrap --plugins failed: {err or out}"
            merged = json.loads(target.read_text(encoding="utf-8"))
            servers = merged.get("mcpServers", {})
            if "custom-user" not in servers:
                return False, "bootstrap --plugins overwrote existing user MCP entry"
            for key in REQUIRED_MCP_PACKAGES:
                if key not in servers:
                    return False, f"bootstrap --plugins missed '{key}'"
        return True, "merge preserved existing user MCP entries"

    def check_ecosystem_registry() -> tuple[bool, str]:
        try:
            reg = json.loads(ECOSYSTEM_REGISTRY.read_text(encoding="utf-8"))
        except Exception as exc:
            return False, f"invalid ecosystem_25_registry.json: {exc}"
        tools = reg.get("tools", [])
        if len(tools) != 25:
            return False, f"expected 25 tools in ecosystem_25_registry.json, found {len(tools)}"
        valid_pillars = set(SKILL_NAMES)
        valid_cats = {"vibe-coding", "ui-design", "security", "marketing", "video-editing"}
        valid_tiers = {"core-lean", "extended-xhigh"}
        valid_methods = {"git-shallow", "npx", "uvx", "pip"}
        by_id = {}
        for t in tools:
            for k in ("id", "repo_url", "pillar", "category", "tier", "install_method", "target_dir", "status"):
                if not t.get(k):
                    return False, f"tool '{t.get('id')}' missing required field '{k}'"
            if t["pillar"] not in valid_pillars:
                return False, f"tool '{t['id']}' has invalid pillar '{t['pillar']}'"
            if t["category"] not in valid_cats:
                return False, f"tool '{t['id']}' has invalid category '{t['category']}'"
            if t["tier"] not in valid_tiers:
                return False, f"tool '{t['id']}' has invalid tier '{t['tier']}'"
            if t["install_method"] not in valid_methods:
                return False, f"tool '{t['id']}' has invalid install_method '{t['install_method']}'"
            by_id[t["id"]] = t
        for web_id in ("impeccable", "ui-ux-pro-max-skill", "awesome-design-md", "vercel-agent-skills"):
            if web_id not in by_id or by_id[web_id]["pillar"] != "agency-web-designer":
                return False, f"expected '{web_id}' mapped to 'agency-web-designer'"
        return True, "25 verified tools mapped across all 5 pillars"

    def check_brain_md() -> tuple[bool, str]:
        brain = REPO_ROOT / "brain.md"
        if not brain.is_file():
            return False, "brain.md missing at repo root"
        txt = brain.read_text(encoding="utf-8")
        low = txt.lower()
        missing_skills = [s for s in SKILL_NAMES if s not in txt]
        if missing_skills:
            return False, f"brain.md missing skill registrations: {', '.join(missing_skills)}"
        for token in ("1:1 reference-faithful", "font-variant-ligatures: none", "--no-branding", "-14 lufs"):
            if token not in low:
                return False, f"brain.md missing Studio Craft token: '{token}'"
        return True, f"brain.md verified ({len(SKILL_NAMES)} skills registered, 1:1 Reference-Faithful Craft)"

    def check_open_source_docs() -> tuple[bool, str]:
        required = (
            REPO_ROOT / "LICENSE",
            REPO_ROOT / "CONTRIBUTING.md",
            REPO_ROOT / "CHANGELOG.md",
            REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "bug_report.md",
            REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "new-skill.md",
            REPO_ROOT / ".github" / "workflows" / "ci.yml",
            REPO_ROOT / "neon-xhigh-media-video" / "references" / "audience-documentary-prompt.md",
        )
        missing = [str(p.relative_to(REPO_ROOT)) for p in required if not p.is_file()]
        if missing:
            return False, f"missing OSS governance/docs: {', '.join(missing)}"
        return True, "LICENSE, CONTRIBUTING, CHANGELOG, issue templates, CI & prompt present"

    def check_no_local_paths() -> tuple[bool, str]:
        forbidden_prefix = "/" + "Users/"
        forbidden_private = "".join(["med", "aviate"])
        skip_dirs = {".git", "node_modules", ".venv", "__pycache__", "exports", "qa-output", "tmp_qa"}
        skip_files = {"security_audit.py", "gate_check.py"}
        exts = {".py", ".sh", ".mjs", ".js", ".md", ".json", ".yml", ".yaml", ".css", ".html"}
        path_hits: list[str] = []
        priv_hits: list[str] = []
        for p in REPO_ROOT.rglob("*"):
            if any(part in skip_dirs for part in p.parts):
                continue
            if forbidden_private in p.name.lower():
                priv_hits.append(str(p.relative_to(REPO_ROOT)))
            if not p.is_file() or p.suffix.lower() not in exts or p.name in skip_files:
                continue
            txt = p.read_text(encoding="utf-8", errors="ignore")
            if forbidden_prefix in txt:
                path_hits.append(str(p.relative_to(REPO_ROOT)))
            if forbidden_private in txt.lower():
                priv_hits.append(str(p.relative_to(REPO_ROOT)))
        if path_hits:
            return False, f"hardcoded local paths found in: {', '.join(path_hits[:5])}"
        if priv_hits:
            return False, f"private client reference found in: {', '.join(priv_hits[:5])}"
        return True, "0 hardcoded local machine paths and 0 private client leaks"

    def check_readme_links() -> tuple[bool, str]:
        if not README_MD.is_file():
            return False, "README.md missing"
        raw = README_MD.read_text(encoding="utf-8")
        # Collect markdown links/images and HTML img src attributes
        targets: list[str] = []
        for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)|\[[^\]]+\]\(([^)]+)\)", raw):
            val = (m.group(1) or m.group(2) or "").strip()
            if val:
                targets.append(val)
        for m in re.finditer(r'<img[^>]+src=["\']([^"\']+)["\']', raw):
            targets.append(m.group(1).strip())
        broken: list[str] = []
        checked = 0
        for t in targets:
            if t.startswith(("http://", "https://", "mailto:", "#", "data:")):
                continue
            clean_ref = t.split("#", 1)[0].split("?", 1)[0].strip()
            if not clean_ref:
                continue
            checked += 1
            resolved = (REPO_ROOT / clean_ref).resolve()
            if not (resolved.is_file() or resolved.is_dir()):
                broken.append(clean_ref)
        if broken:
            return False, f"broken relative README links: {', '.join(broken[:6])}"
        return True, f"all {checked} relative README links resolve cleanly"

    def check_showcase_budget() -> tuple[bool, str]:
        sdir = REPO_ROOT / "docs" / "showcase"
        forbidden_private = "".join(["med", "aviate"])
        req = (
            "demo_16x9.gif",
            "frame_sheet.png",
        )
        if not sdir.is_dir():
            return False, "docs/showcase directory missing"
        bad_names = [p.name for p in sdir.iterdir() if forbidden_private in p.name.lower()]
        if bad_names:
            return False, f"private client asset in docs/showcase: {', '.join(bad_names)}"
        missing = [r for r in req if not (sdir / r).is_file() or (sdir / r).stat().st_size < 1024]
        if missing:
            return False, f"missing/empty showcase assets: {', '.join(missing)}"
        files = [p for p in sdir.rglob("*") if p.is_file()]
        total_bytes = sum(p.stat().st_size for p in files)
        mb = total_bytes / (1024 * 1024)
        if total_bytes >= 4.0 * 1024 * 1024:
            return False, f"docs/showcase exceeds 4.0 MB budget ({mb:.2f} MB)"
        return True, f"{len(files)} showcase assets verified ({mb:.2f} MB < 4.0 MB budget)"

    checks.append(("phase1.layout", check_layout))
    checks.append(("phase1.brain_md", check_brain_md))
    checks.append(("phase1.open_source_docs", check_open_source_docs))
    checks.append(("phase1.no_local_paths", check_no_local_paths))
    checks.append(("phase1.readme_links", check_readme_links))
    checks.append(("phase1.showcase_budget", check_showcase_budget))
    checks.append(("phase1.mcp_pack", check_mcp_pack))
    checks.append(("phase1.ecosystem_registry", check_ecosystem_registry))
    checks.append(("phase1.style_lock_schema", lambda: check_json_file(STYLE_LOCK_SCHEMA)))
    checks.append(("phase1.profile_lean", lambda: check_json_file(PROFILE_LEAN)))
    checks.append(("phase1.profile_xhigh", lambda: check_json_file(PROFILE_XHIGH)))
    checks.append(("phase1.ref_lock.syntax", lambda: check_py_syntax_and_stubs(REF_LOCK)))
    checks.append(("phase1.ref_lock.help", lambda: check_help_flag(REF_LOCK)))
    checks.append(("phase1.validate_skills.syntax", lambda: check_py_syntax_and_stubs(VALIDATE_SKILLS)))
    checks.append(("phase1.validate_skills.help", lambda: check_help_flag(VALIDATE_SKILLS)))
    checks.append(("phase1.mcp_doctor.syntax", lambda: check_py_syntax_and_stubs(MCP_DOCTOR)))
    checks.append(("phase1.mcp_doctor.help", lambda: check_help_flag(MCP_DOCTOR)))
    checks.append(("phase1.sync_ecosystem.syntax", lambda: check_py_syntax_and_stubs(SYNC_ECOSYSTEM)))
    checks.append(("phase1.sync_ecosystem.help", lambda: check_help_flag(SYNC_ECOSYSTEM)))
    checks.append(("phase1.pkg_gate.syntax", lambda: check_js_syntax_and_stubs(PKG_GATE)))
    checks.append(("phase1.pkg_gate.help", lambda: check_help_flag(PKG_GATE)))
    checks.append(("phase1.clean_dev.syntax", lambda: check_bash_syntax_and_stubs(CLEAN_DEV)))
    checks.append(("phase1.clean_dev.help", lambda: check_help_flag(CLEAN_DEV)))
    checks.append(("phase1.security_probe.syntax", lambda: check_bash_syntax_and_stubs(SEC_PROBE)))
    checks.append(("phase1.security_probe.help", lambda: check_help_flag(SEC_PROBE)))
    checks.append(("phase1.check_setup.syntax", lambda: check_py_syntax_and_stubs(CHECK_SETUP)))
    checks.append(("phase1.check_setup.help", lambda: check_help_flag(CHECK_SETUP)))
    checks.append(("phase1.check_setup.json", check_setup_json))
    checks.append(("phase1.bootstrap.syntax", lambda: check_bash_syntax_and_stubs(BOOTSTRAP)))
    checks.append(("phase1.bootstrap.help", lambda: check_help_flag(BOOTSTRAP)))
    checks.append(("phase1.bootstrap.plugins_merge", check_bootstrap_plugins_merge))
    checks.append(("phase1.install.syntax", lambda: check_bash_syntax_and_stubs(INSTALL_SH)))
    checks.append(("phase1.install.help", lambda: check_help_flag(INSTALL_SH)))
    checks.append(("phase1.gate_check.syntax", lambda: check_py_syntax_and_stubs(GATE)))
    checks.append(("phase1.gate_check.help", lambda: check_help_flag(GATE)))
    checks.append(("phase1.package_json", lambda: check_json_file(REPO_ROOT / "package.json")))

    all_ok = True
    for label, fn in checks:
        ok, detail = fn()
        emit("PASS" if ok else "FAIL", label, detail)
        if not ok:
            all_ok = False
    return all_ok


def run_skill_gate(skill_name: str) -> bool:
    skill_path = REPO_ROOT / skill_name
    print(f"\n=== Skill Gate: {skill_name} ===", flush=True)
    if skill_name not in SKILL_NAMES or not skill_path.is_dir():
        emit("FAIL", f"{skill_name}.exists", "unknown or missing skill directory")
        return False

    all_ok = True
    ok, msg = check_skill_contract(skill_path)
    emit("PASS" if ok else "FAIL", f"{skill_name}.SKILL.md", msg)
    if not ok:
        all_ok = False

    scripts_dir = skill_path / "scripts"
    if not scripts_dir.is_dir():
        emit("FAIL", f"{skill_name}.scripts", "scripts/ directory missing")
        return False

    script_files = sorted(
        p for p in scripts_dir.iterdir() if p.is_file() and p.suffix in (".py", ".mjs", ".js", ".sh") and not p.name.startswith("_")
    )
    if not script_files:
        emit("FAIL", f"{skill_name}.scripts", "no scripts found")
        return False

    for sf in script_files:
        if sf.suffix == ".py":
            s_ok, s_msg = check_py_syntax_and_stubs(sf)
        elif sf.suffix in (".mjs", ".js"):
            s_ok, s_msg = check_js_syntax_and_stubs(sf)
        else:
            s_ok, s_msg = check_bash_syntax_and_stubs(sf)
        emit("PASS" if s_ok else "FAIL", f"{skill_name}.{sf.name}.syntax", s_msg)
        if not s_ok:
            all_ok = False

        h_ok, h_msg = check_help_flag(sf)
        emit("PASS" if h_ok else "FAIL", f"{skill_name}.{sf.name}.help", h_msg)
        if not h_ok:
            all_ok = False

    for jf in sorted(skill_path.rglob("*.json")):
        j_ok, j_msg = check_json_file(jf)
        emit("PASS" if j_ok else "FAIL", f"{skill_name}.{jf.name}", j_msg)
        if not j_ok:
            all_ok = False

    return all_ok


def run_phase2() -> bool:
    all_ok = True
    for name in SKILL_NAMES:
        if not run_skill_gate(name):
            all_ok = False
    return all_ok


def _read_png_ihdr(path: pathlib.Path) -> tuple[int, int, int]:
    """Read raw PNG size, width, and height directly from IHDR header."""
    data = path.read_bytes()
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError(f"Invalid PNG header: {path}")
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    return len(data), width, height


def run_phase3_smoke() -> bool:
    """Execute real end-to-end stress tests across all 4 skills + portability."""
    import http.server
    import threading

    print("\n=== Phase 3 E2E Stress Suite (/tmp/xhigh_v3_smoke) ===", flush=True)
    if SMOKE_DIR.exists():
        shutil.rmtree(SMOKE_DIR)
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    if PORTABILITY_DIR.exists():
        shutil.rmtree(PORTABILITY_DIR)

    all_ok = True

    def check(label: str, fn: Callable[[], tuple[bool, str]]) -> None:
        nonlocal all_ok
        try:
            ok, msg = fn()
        except Exception as exc:
            ok, msg = False, f"exception: {exc}"
        emit("PASS" if ok else "FAIL", label, msg)
        if not ok:
            all_ok = False

    # 1. Setup Doctor
    def t_setup() -> tuple[bool, str]:
        rc, out, err = run_args([sys.executable, str(CHECK_SETUP), "--json"], timeout=30)
        if rc != 0:
            return False, f"exit {rc}: {err}"
        data = json.loads(out)
        if not data.get("core", {}).get("ffmpeg", {}).get("ok"):
            return False, "ffmpeg not detected in check_setup"
        return True, f"valid JSON ({len(data.get('mcp', {}).get('servers', []))} MCP servers configured)"

    check("e2e.setup.doctor", t_setup)

    # 2. Opus (repo_mapper, task_router, spec_linter positive + negative)
    def t_opus() -> tuple[bool, str]:
        opus_dir = REPO_ROOT / "opus-xhigh-architect"
        rc, out, err = run_args([sys.executable, str(opus_dir / "scripts" / "repo_mapper.py"), str(REPO_ROOT), "--format", "json"], timeout=40)
        if rc != 0:
            return False, f"repo_mapper failed: {err or out}"
        rmap = json.loads(out)
        if rmap.get("total_files", 0) < 15:
            return False, f"repo_mapper scanned too few files: {rmap.get('total_files')}"

        rc, out, err = run_args(
            [sys.executable, str(opus_dir / "scripts" / "task_router.py"), "--task", "edit raw video and make IG carousel", "--json"],
            timeout=20,
        )
        if rc != 0:
            return False, f"task_router failed: {err or out}"
        route = json.loads(out)
        chain = route.get("skill_chain", [])
        if "neon-xhigh-media-video" not in chain or "sonnet-xhigh-design-craft" not in chain:
            return False, f"unexpected skill_chain: {chain}"

        rc, out, err = run_args([sys.executable, str(opus_dir / "scripts" / "spec_linter.py"), str(opus_dir / "templates" / "PLAN_TEMPLATE.md")], timeout=20)
        if rc != 0:
            return False, f"spec_linter rejected PLAN_TEMPLATE.md: {out} {err}"

        bad_plan = SMOKE_DIR / "bad_plan.md"
        bad_plan.write_text("# Incomplete Plan\n\nJust a rough idea.\n", encoding="utf-8")
        rc, _, _ = run_args([sys.executable, str(opus_dir / "scripts" / "spec_linter.py"), str(bad_plan)], timeout=20)
        if rc == 0:
            return False, "spec_linter failed to reject broken plan"

        return True, f"mapped={rmap['total_files']} files, chain={' -> '.join(chain)}, neg-lint rejected"

    check("e2e.opus.map_route_lint", t_opus)

    # 3. Carbon (security_audit pos+neg, loop_gate --help, api_smoke real HTTP)
    def t_carbon() -> tuple[bool, str]:
        carbon_dir = REPO_ROOT / "carbon-xhigh-engineer"
        sec_dir = SMOKE_DIR / "carbon_sec"
        sec_dir.mkdir(parents=True, exist_ok=True)
        (sec_dir / ".gitignore").write_text(".env\n", encoding="utf-8")

        vuln = sec_dir / "vuln.py"
        vuln.write_text(
            'import subprocess\nAPI_KEY = "sk-1234567890abcdefghijklmn"\nsubprocess.run("ls", shell=True)\n',
            encoding="utf-8",
        )
        rc, _, _ = run_args([sys.executable, str(carbon_dir / "scripts" / "security_audit.py"), str(vuln)], timeout=20)
        if rc == 0:
            return False, "security_audit did NOT fail on vulnerable snippet"

        clean = sec_dir / "clean.py"
        clean.write_text('def greet(name: str) -> str:\n    return f"hello {name}"\n', encoding="utf-8")
        rc, out, err = run_args([sys.executable, str(carbon_dir / "scripts" / "security_audit.py"), str(clean)], timeout=20)
        if rc != 0:
            return False, f"security_audit failed on clean code: {out} {err}"

        rc, _, err = run_args([sys.executable, str(carbon_dir / "scripts" / "loop_gate.py"), "--help"], timeout=20)
        if rc != 0:
            return False, f"loop_gate --help failed: {err}"

        class HealthHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                payload = json.dumps({"ok": True, "version": "3.0"}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, format, *args):  # noqa: A002
                return

        server = http.server.HTTPServer(("127.0.0.1", 0), HealthHandler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            rc, out, err = run_args(
                [
                    sys.executable,
                    str(carbon_dir / "scripts" / "api_smoke.py"),
                    "--url",
                    f"http://127.0.0.1:{port}/health",
                    "--expect-status",
                    "200",
                    "--expect-keys",
                    "ok,version",
                ],
                timeout=20,
            )
            if rc != 0:
                return False, f"api_smoke failed: {out} {err}"
        finally:
            server.shutdown()
            server.server_close()

        return True, "vuln rejected, clean passed, loop_gate ok, api_smoke HTTP 200 ok"

    check("e2e.carbon.sec_loop_api", t_carbon)

    # 4. Sonnet (render_graphic ig-portrait/yt-thumb/ig-reel, render_carousel, visual_qa web + graphic)
    def t_sonnet() -> tuple[bool, str]:
        sonnet_dir = REPO_ROOT / "sonnet-xhigh-design-craft"
        tpl_dir = sonnet_dir / "templates"
        render_g = sonnet_dir / "scripts" / "render_graphic.mjs"
        render_c = sonnet_dir / "scripts" / "render_carousel.mjs"
        vqa = sonnet_dir / "scripts" / "visual_qa.mjs"

        ig_png = SMOKE_DIR / "ig_slide.png"
        rc, out, err = run_args(
            ["node", str(render_g), "--preset", "ig-portrait", "--html", str(tpl_dir / "carousel_slide_template.html"), "--out", str(ig_png), "--scale", "2", "--wait-fonts"],
            timeout=90,
        )
        if rc != 0:
            return False, f"render_graphic ig-portrait failed: {err or out}"
        sz, w, h = _read_png_ihdr(ig_png)
        if sz <= 20480 or (w, h) != (2160, 2700):
            return False, f"ig-portrait bad artifact: {w}x{h} {sz}B"

        yt_png = SMOKE_DIR / "yt_thumb.png"
        rc, out, err = run_args(
            ["node", str(render_g), "--preset", "yt-thumb", "--html", str(tpl_dir / "yt_thumbnail_template.html"), "--out", str(yt_png), "--scale", "2"],
            timeout=90,
        )
        if rc != 0:
            return False, f"render_graphic yt-thumb failed: {err or out}"
        sz2, w2, h2 = _read_png_ihdr(yt_png)
        if sz2 <= 20480 or (w2, h2) != (2560, 1440):
            return False, f"yt-thumb bad artifact: {w2}x{h2} {sz2}B"

        reel_png = SMOKE_DIR / "reel_cover.png"
        rc, out, err = run_args(
            ["node", str(render_g), "--preset", "ig-reel", "--html", str(tpl_dir / "reel_cover_safezone.html"), "--out", str(reel_png), "--scale", "2"],
            timeout=90,
        )
        if rc != 0:
            return False, f"render_graphic ig-reel failed: {err or out}"
        sz3, w3, h3 = _read_png_ihdr(reel_png)
        if sz3 <= 20480 or (w3, h3) != (2160, 3840):
            return False, f"ig-reel bad artifact: {w3}x{h3} {sz3}B"

        deck_path = SMOKE_DIR / "deck.json"
        deck_path.write_text(
            json.dumps(
                {
                    "slides": [
                        {
                            "kicker": "SMOKE TEST",
                            "title": "Zero Paid APIs. Real Proof.",
                            "body": "Deterministic 2x PNG carousel export validated by IHDR header.",
                            "metric": "2160x2700",
                            "metricLabel": "OUTPUT RESOLUTION",
                            "theme": "editorial-light",
                        },
                        {
                            "kicker": "VIDEO STUDIO",
                            "title": "Dead Air Cut Automatically",
                            "body": "Silence detection, zoom pacing, and -14 LUFS loudness mastering.",
                            "metric": "-14 LUFS",
                            "metricLabel": "EBU R128 TARGET",
                            "theme": "swiss-dark",
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )
        carousel_out = SMOKE_DIR / "carousel"
        rc, out, err = run_args(
            ["node", str(render_c), "--deck", str(deck_path), "--out-dir", str(carousel_out), "--preset", "ig-portrait"],
            timeout=90,
        )
        if rc != 0:
            return False, f"render_carousel failed: {err or out}"
        if not (carousel_out / "preview.html").is_file() or not (carousel_out / "slide_01.png").is_file() or not (carousel_out / "slide_02.png").is_file():
            return False, "render_carousel missing slide PNGs or preview.html"

        web_qa_dir = SMOKE_DIR / "web_qa"
        rc, out, err = run_args(
            ["node", str(vqa), "--mode", "web", "--html", str(tpl_dir / "website_editorial.html"), "--out-dir", str(web_qa_dir)],
            timeout=90,
        )
        if rc != 0:
            return False, f"visual_qa web failed: {err or out}"
        for f in ("desktop_qa.png", "mobile_qa.png", "qa_report.json"):
            if not (web_qa_dir / f).is_file():
                return False, f"visual_qa web missing {f}"

        gfx_qa_dir = SMOKE_DIR / "gfx_qa"
        rc, out, err = run_args(
            ["node", str(vqa), "--mode", "graphic", "--preset", "ig-reel", "--html", str(tpl_dir / "reel_cover_safezone.html"), "--out-dir", str(gfx_qa_dir)],
            timeout=90,
        )
        if rc != 0:
            return False, f"visual_qa graphic failed: {err or out}"

        return True, f"ig={w}x{h} ({sz // 1024}KB), yt={w2}x{h2} ({sz2 // 1024}KB), reel={w3}x{h3}, carousel+preview ok, web+gfx QA ok"

    check("e2e.sonnet.graphics_carousel_qa", t_sonnet)

    # 5. Neon (7s synthetic w/ 2s dead-air gap, probe, captions dedupe, smart_cut_edl, auto_edit, make_qa_sheet pos+neg, motion_render)
    raw_clip_path = SMOKE_DIR / "raw_7s_gap.mp4"

    def t_neon_raw_pipeline() -> tuple[bool, str]:
        neon_dir = REPO_ROOT / "neon-xhigh-media-video"
        probe = neon_dir / "scripts" / "probe_media.py"
        transcribe = neon_dir / "scripts" / "transcribe_captions.py"
        smart_cut = neon_dir / "scripts" / "smart_cut_edl.py"
        auto_edit = neon_dir / "scripts" / "auto_edit.py"
        qa_sheet = neon_dir / "scripts" / "make_qa_sheet.py"

        rc, _, err = run_args(
            [
                "ffmpeg", "-y", "-hide_banner",
                "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=7",
                "-f", "lavfi", "-i", "aevalsrc='if(between(t,2.5,4.5),0,0.4*sin(2*PI*440*t))':s=48000:d=7",
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                str(raw_clip_path),
            ],
            timeout=90,
        )
        if rc != 0 or not raw_clip_path.is_file():
            return False, f"synthetic raw clip failed: {err}"

        rc, out, err = run_args([sys.executable, str(probe), str(raw_clip_path), "--json"], timeout=30)
        if rc != 0:
            return False, f"probe_media failed: {err or out}"
        raw_info = json.loads(out)
        if not raw_info.get("has_video") or not raw_info.get("has_audio"):
            return False, "probe_media missed video or audio stream"

        fake_words = SMOKE_DIR / "words_raw.json"
        fake_words.write_text(
            json.dumps(
                [
                    {"word": "Build", "start": 0.1, "end": 0.4},
                    {"word": "clean", "start": 0.4, "end": 0.7},
                    {"word": "clean", "start": 0.7, "end": 0.9},
                    {"word": "thank", "start": 1.0, "end": 1.2},
                    {"word": "you", "start": 1.2, "end": 1.4},
                    {"word": "thank", "start": 1.4, "end": 1.6},
                    {"word": "you", "start": 1.6, "end": 1.8},
                    {"word": "videos", "start": 1.9, "end": 2.3},
                ]
            ),
            encoding="utf-8",
        )
        cap_dir = SMOKE_DIR / "captions"
        rc, out, err = run_args(
            [sys.executable, str(transcribe), "--from-words", str(fake_words), "--out-dir", str(cap_dir), "--aspect", "9:16"],
            timeout=30,
        )
        if rc != 0:
            return False, f"transcribe_captions --from-words failed: {err or out}"
        w_data = json.loads((cap_dir / "words.json").read_text(encoding="utf-8"))
        if w_data.get("hallucinations_removed", 0) < 3:
            return False, f"anti-repetition filter did not remove loops: {w_data}"
        ass_text = (cap_dir / "captions.ass").read_text(encoding="utf-8")
        if "PlayResX: 1080" not in ass_text or "PlayResY: 1920" not in ass_text:
            return False, "ASS captions missing 9:16 PlayRes safe-zone header"

        edl_path = SMOKE_DIR / "edl.json"
        rc, out, err = run_args(
            [sys.executable, str(smart_cut), str(raw_clip_path), "--out", str(edl_path), "--aspect", "9:16"],
            timeout=60,
        )
        if rc != 0:
            return False, f"smart_cut_edl failed: {err or out}"
        edl_data = json.loads(edl_path.read_text(encoding="utf-8"))
        if edl_data.get("removed_silence_s", 0) < 1.2:
            return False, f"smart_cut_edl did not trim dead air sufficiently: {edl_data.get('removed_silence_s')}s"

        final_mp4 = SMOKE_DIR / "edited_9x16.mp4"
        rc, out, err = run_args(
            [
                sys.executable, str(auto_edit),
                "--input", str(raw_clip_path),
                "--edl", str(edl_path),
                "--aspect", "9:16",
                "--out", str(final_mp4),
            ],
            timeout=180,
        )
        if rc != 0 or not final_mp4.is_file():
            return False, f"auto_edit failed: {err or out}"

        rc, out, err = run_args([sys.executable, str(probe), str(final_mp4), "--json"], timeout=30)
        if rc != 0:
            return False, f"probe edited failed: {err or out}"
        ed_info = json.loads(out)
        if (ed_info.get("width"), ed_info.get("height")) != (1080, 1920):
            return False, f"edited dimensions {ed_info.get('width')}x{ed_info.get('height')} != 1080x1920"
        if ed_info.get("pix_fmt") != "yuv420p":
            return False, f"edited pix_fmt {ed_info.get('pix_fmt')} != yuv420p"
        if not ed_info.get("has_audio"):
            return False, "edited video lost audio stream"
        if ed_info.get("duration", 99) >= 6.2:
            return False, f"edited duration {ed_info.get('duration')}s was NOT trimmed below 7s raw clip"

        sheet_png = SMOKE_DIR / "qa_sheet.png"
        rc, out, err = run_args([sys.executable, str(qa_sheet), str(final_mp4), "--out", str(sheet_png)], timeout=90)
        if rc != 0 or not sheet_png.is_file() or sheet_png.stat().st_size <= 20480:
            return False, f"make_qa_sheet failed on valid clip: {err or out}"

        silent_mp4 = SMOKE_DIR / "silent_clip.mp4"
        rc, _, err = run_args(
            [
                "ffmpeg", "-y", "-hide_banner",
                "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=4",
                "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo:d=4",
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                str(silent_mp4),
            ],
            timeout=60,
        )
        if rc != 0:
            return False, f"silent clip generation failed: {err}"
        rc_neg, _, _ = run_args([sys.executable, str(qa_sheet), str(silent_mp4), "--out", str(SMOKE_DIR / "silent_qa.png")], timeout=60)
        if rc_neg == 0:
            return False, "make_qa_sheet did NOT fail on pure silent audio clip"

        return True, (
            f"7.0s -> {ed_info['duration']:.2f}s (cut {edl_data['removed_silence_s']:.2f}s), "
            f"1080x1920 yuv420p, qa={sheet_png.stat().st_size // 1024}KB, dedupe={w_data['hallucinations_removed']} stripped, silent rejected"
        )

    check("e2e.neon.raw_edit_and_qa", t_neon_raw_pipeline)

    def t_neon_motion() -> tuple[bool, str]:
        neon_dir = REPO_ROOT / "neon-xhigh-media-video"
        motion_js = neon_dir / "scripts" / "motion_render.mjs"
        probe = neon_dir / "scripts" / "probe_media.py"
        qa_sheet = neon_dir / "scripts" / "make_qa_sheet.py"

        scenes_path = SMOKE_DIR / "motion_2s.json"
        scenes_path.write_text(
            json.dumps(
                {
                    "title": "Motion Smoke",
                    "brand": "ANTIGRAVITY V3",
                    "scenes": [
                        {"kicker": "01", "headline": "Zero API Motion", "body": "Playwright to H.264.", "stat": "30 FPS", "statLabel": "FRAME LOCK", "duration": 1.0, "theme": "swiss-dark"},
                        {"kicker": "02", "headline": "Broadcast Ready", "body": "Mastered audio verified.", "stat": "-14 LUFS", "statLabel": "EBU R128", "duration": 1.0, "theme": "editorial-light"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        motion_mp4 = SMOKE_DIR / "motion_2s.mp4"
        rc, out, err = run_args(
            ["node", str(motion_js), "--scenes", str(scenes_path), "--out", str(motion_mp4), "--aspect", "9:16", "--renderer", "playwright-ffmpeg", "--fps", "24"],
            timeout=180,
        )
        if rc != 0 or not motion_mp4.is_file():
            return False, f"motion_render failed: {err or out}"
        rc, out, err = run_args([sys.executable, str(probe), str(motion_mp4), "--json"], timeout=30)
        if rc != 0:
            return False, f"probe motion mp4 failed: {err or out}"
        mi = json.loads(out)
        if mi.get("pix_fmt") != "yuv420p" or not mi.get("has_audio") or (mi.get("width"), mi.get("height")) != (1080, 1920):
            return False, f"motion mp4 invalid stream spec: {mi}"
        rc, out, err = run_args([sys.executable, str(qa_sheet), str(motion_mp4), "--out", str(SMOKE_DIR / "motion_qa.png")], timeout=60)
        if rc != 0:
            return False, f"make_qa_sheet failed on motion mp4: {err or out}"
        return True, f"1080x1920 yuv420p {mi['duration']:.2f}s audio={mi['audio_codec']} ({mi['size_bytes'] // 1024}KB)"

    check("e2e.neon.motion_render", t_neon_motion)

    # 6. v3.1 Universal Reference Lock all modes (preset, html, png image)
    lock_editorial_path = SMOKE_DIR / "lock_editorial.json"
    lock_swiss_path = SMOKE_DIR / "lock_swiss.json"

    def t_ref_lock_all_modes() -> tuple[bool, str]:
        # Mode A: --template editorial-grid
        ed_css = SMOKE_DIR / "editorial_tokens.css"
        rc, out, err = run_args(
            [sys.executable, str(REF_LOCK), "--template", "editorial-grid", "--out", str(lock_editorial_path), "--emit-css", str(ed_css)],
            timeout=30,
        )
        if rc != 0:
            return False, f"ref_lock --template editorial-grid failed: {err or out}"
        ed_data = json.loads(lock_editorial_path.read_text(encoding="utf-8"))
        if ed_data.get("wcag", {}).get("raw_accent_text_allowed") is not False:
            return False, f"editorial-grid yellow accent should NOT be raw-text-allowed: {ed_data.get('wcag')}"
        if "--accent-text-safe:" not in ed_css.read_text(encoding="utf-8"):
            return False, "emitted design_tokens.css missing --accent-text-safe"

        # Mode B: --template swiss-dark (saved for Neon sync test)
        rc, out, err = run_args(
            [sys.executable, str(REF_LOCK), "--template", "swiss-dark", "--out", str(lock_swiss_path)],
            timeout=30,
        )
        if rc != 0:
            return False, f"ref_lock --template swiss-dark failed: {err or out}"

        # Mode C: --ref <html_file>
        html_lock = SMOKE_DIR / "lock_html.json"
        html_css = SMOKE_DIR / "html_tokens.css"
        web_tpl = REPO_ROOT / "sonnet-xhigh-design-craft" / "templates" / "website_editorial.html"
        rc, out, err = run_args(
            [sys.executable, str(REF_LOCK), "--ref", str(web_tpl), "--out", str(html_lock), "--emit-css", str(html_css)],
            timeout=30,
        )
        if rc != 0:
            return False, f"ref_lock --ref html failed: {err or out}"
        hd = json.loads(html_lock.read_text(encoding="utf-8"))
        if hd.get("source_type") != "html" or not hd.get("palette", {}).get("accent_text_safe"):
            return False, f"invalid html style_lock: {hd}"

        # Mode D: --ref <rendered_png_image>
        img_lock = SMOKE_DIR / "lock_img.json"
        img_css = SMOKE_DIR / "img_tokens.css"
        ig_png = SMOKE_DIR / "ig_slide.png"
        rc, out, err = run_args(
            [sys.executable, str(REF_LOCK), "--ref", str(ig_png), "--out", str(img_lock), "--emit-css", str(img_css)],
            timeout=30,
        )
        if rc != 0:
            return False, f"ref_lock --ref image failed: {err or out}"
        im_d = json.loads(img_lock.read_text(encoding="utf-8"))
        if im_d.get("source_type") != "image" or not im_d.get("visual_reference_checklist"):
            return False, f"image style_lock missing source_type/checklist: {im_d}"
        if im_d.get("theme_mode") not in ("light", "monochrome"):
            return False, f"unexpected theme_mode for light ig_slide.png: {im_d.get('theme_mode')}"

        return True, (
            f"preset safe_accent={ed_data['palette']['accent_text_safe']}, "
            f"html mode={hd['theme_mode']}, image mode={im_d['theme_mode']} bg={im_d['palette']['bg']} accent={im_d['palette']['accent']}"
        )

    check("e2e.ref_lock.all_modes", t_ref_lock_all_modes)

    # 7. v3.1 Strict visual QA detectors (4 presets positive + SVG collision neg + WCAG contrast neg)
    def t_strict_qa_detectors() -> tuple[bool, str]:
        sonnet_dir = REPO_ROOT / "sonnet-xhigh-design-craft"
        vqa = sonnet_dir / "scripts" / "visual_qa.mjs"
        presets_root = sonnet_dir / "templates" / "presets"

        for preset_name in ("editorial-grid", "swiss-dark", "bold-magazine", "clean-saas"):
            slide_html = presets_root / preset_name / "carousel_slide.html"
            rc, out, err = run_args(
                ["node", str(vqa), "--mode", "graphic", "--preset", "ig-portrait", "--html", str(slide_html), "--out-dir", str(SMOKE_DIR / f"qa_{preset_name}")],
                timeout=60,
            )
            if rc != 0:
                return False, f"preset '{preset_name}' failed strict visual_qa: {err or out}"

        # Negative test 1: SVG <text> overflow & sibling collision
        bad_svg = SMOKE_DIR / "bad_svg.html"
        bad_svg.write_text(
            """<!DOCTYPE html><html><body style="margin:0;width:1080px;height:1350px;background:#FFFFFF;color:#111113;">
            <h1>SVG Overflow Collision Test</h1>
            <svg viewBox="0 0 300 120" width="300" height="120">
              <rect x="10" y="10" width="90" height="50" fill="#F2F0EA" stroke="#111113"/>
              <text x="55" y="40" text-anchor="middle" font-size="22" fill="#111113">WAY TOO LONG OVERFLOW TEXT</text>
              <text x="55" y="42" text-anchor="middle" font-size="22" fill="#111113">COLLIDING SIBLING</text>
            </svg>
            </body></html>""",
            encoding="utf-8",
        )
        rc_svg, out_svg, err_svg = run_args(
            ["node", str(vqa), "--mode", "graphic", "--preset", "ig-portrait", "--html", str(bad_svg), "--out-dir", str(SMOKE_DIR / "qa_bad_svg")],
            timeout=60,
        )
        if rc_svg == 0:
            return False, "visual_qa did NOT reject overflowing/colliding SVG <text>"
        if "SVG" not in (out_svg + err_svg):
            return False, f"visual_qa failed bad_svg for unexpected reason: {err_svg or out_svg}"

        # Negative test 2: WCAG contrast failure (#F4C430 yellow text on #FFFFFF white background)
        bad_wcag = SMOKE_DIR / "bad_wcag.html"
        bad_wcag.write_text(
            """<!DOCTYPE html><html><body style="margin:0;width:1080px;height:1350px;background:#FFFFFF;padding:80px;font-family:sans-serif;">
            <h1 style="color:#111113;">WCAG Contrast Regression Test</h1>
            <p style="color:#F4C430;font-size:18px;">This light yellow label on pure white must fail WCAG 4.5:1.</p>
            </body></html>""",
            encoding="utf-8",
        )
        rc_wcag, out_wcag, err_wcag = run_args(
            ["node", str(vqa), "--mode", "graphic", "--preset", "ig-portrait", "--html", str(bad_wcag), "--out-dir", str(SMOKE_DIR / "qa_bad_wcag")],
            timeout=60,
        )
        if rc_wcag == 0:
            return False, "visual_qa did NOT reject #F4C430 yellow text on #FFFFFF background"
        if "WCAG" not in (out_wcag + err_wcag):
            return False, f"visual_qa failed bad_wcag for unexpected reason: {err_wcag or out_wcag}"

        return True, "all 4 presets clean; bad SVG overflow/collision rejected; #F4C430-on-#FFFFFF rejected"

    check("e2e.sonnet.strict_qa_detectors", t_strict_qa_detectors)

    # 8. v3.1 Neon style_lock sync test (captions ASS + motion_render)
    def t_neon_style_lock_sync() -> tuple[bool, str]:
        neon_dir = REPO_ROOT / "neon-xhigh-media-video"
        transcribe = neon_dir / "scripts" / "transcribe_captions.py"
        motion_js = neon_dir / "scripts" / "motion_render.mjs"
        qa_sheet = neon_dir / "scripts" / "make_qa_sheet.py"

        # ASS captions synced to swiss-dark (#E5FF47 -> BGR 47FFE5)
        fake_words = SMOKE_DIR / "words_raw.json"
        cap_sync_dir = SMOKE_DIR / "captions_sync"
        rc, out, err = run_args(
            [sys.executable, str(transcribe), "--from-words", str(fake_words), "--out-dir", str(cap_sync_dir), "--aspect", "9:16", "--style-lock", str(lock_swiss_path)],
            timeout=30,
        )
        if rc != 0:
            return False, f"transcribe_captions --style-lock failed: {err or out}"
        ass_sync = (cap_sync_dir / "captions.ass").read_text(encoding="utf-8")
        if "47FFE5" not in ass_sync:
            return False, "captions.ass did NOT receive swiss-dark highlight BGR 47FFE5 from style_lock.json"

        # Motion video synced to editorial-grid style_lock.json (omit per-scene theme so lock takes effect)
        sync_scenes = SMOKE_DIR / "motion_sync_scenes.json"
        sync_scenes.write_text(
            json.dumps(
                {
                    "title": "Style-Lock Sync Test",
                    "brand": "ANTIGRAVITY V3.1",
                    "scenes": [
                        {"kicker": "LOCKED", "headline": "Editorial Grid Sync", "body": "Colors driven directly by style_lock.json.", "stat": "4.5:1", "statLabel": "WCAG AA FLOOR", "duration": 1.0},
                        {"kicker": "VERIFIED", "headline": "Unified Across Assets", "body": "Web, carousels, captions & motion match.", "stat": "EXIT 0", "statLabel": "QA GATE", "duration": 1.0},
                    ],
                }
            ),
            encoding="utf-8",
        )
        sync_mp4 = SMOKE_DIR / "motion_synced.mp4"
        rc, out, err = run_args(
            ["node", str(motion_js), "--scenes", str(sync_scenes), "--style-lock", str(lock_editorial_path), "--out", str(sync_mp4), "--aspect", "9:16", "--renderer", "playwright-ffmpeg", "--fps", "24"],
            timeout=180,
        )
        if rc != 0 or not sync_mp4.is_file():
            return False, f"motion_render --style-lock failed: {err or out}"
        rc, out, err = run_args([sys.executable, str(qa_sheet), str(sync_mp4), "--out", str(SMOKE_DIR / "motion_synced_qa.png")], timeout=60)
        if rc != 0:
            return False, f"make_qa_sheet failed on style-locked motion mp4: {err or out}"
        return True, "ASS BGR=47FFE5 synced from swiss-dark; editorial-grid motion MP4 passed 4x3 QA"

    check("e2e.neon.style_lock_sync", t_neon_style_lock_sync)

    # 9. Fresh-project cross-folder portability test (v3.1: includes ref_lock + render + strict visual_qa)
    def t_portability() -> tuple[bool, str]:
        rc, out, err = run_args(["bash", str(INSTALL_SH), "--project", str(PORTABILITY_DIR)], timeout=40)
        if rc != 0:
            return False, f"install.sh --project failed: {err or out}"
        if (PORTABILITY_DIR / "node_modules").exists() or (PORTABILITY_DIR / ".agents" / "skills" / "node_modules").exists():
            return False, "fresh project should NOT contain copied node_modules"
        for req_f in (
            PORTABILITY_DIR / ".agents" / "skills" / ".xhigh_origin",
            PORTABILITY_DIR / ".agents" / "skills" / "XHIGH_ORCHESTRATOR.md",
            PORTABILITY_DIR / ".agents" / "skills" / "scripts" / "ref_lock.py",
            PORTABILITY_DIR / ".agents" / "skills" / "configs" / "style_lock.schema.json",
        ):
            if not req_f.is_file():
                return False, f"missing installed file: {req_f}"

        # Run ref_lock --template editorial-grid from inside fresh project
        rc, out, err = run_args(
            [sys.executable, ".agents/skills/scripts/ref_lock.py", "--template", "editorial-grid", "--out", "style_lock.json", "--emit-css", "design_tokens.css"],
            cwd=PORTABILITY_DIR,
            timeout=30,
        )
        if rc != 0:
            return False, f"portable ref_lock failed: {err or out}"

        port_png = PORTABILITY_DIR / "exports" / "portable_test.png"
        port_html = PORTABILITY_DIR / ".agents" / "skills" / "sonnet-xhigh-design-craft" / "templates" / "presets" / "editorial-grid" / "carousel_slide.html"
        rc, out, err = run_args(
            [
                "node",
                ".agents/skills/sonnet-xhigh-design-craft/scripts/render_graphic.mjs",
                "--preset", "ig-portrait",
                "--ref", "style_lock.json",
                "--html", str(port_html),
                "--out", str(port_png),
                "--scale", "2",
            ],
            cwd=PORTABILITY_DIR,
            timeout=90,
        )
        if rc != 0:
            return False, f"portable render_graphic failed: {err or out}"
        sz, w, h = _read_png_ihdr(port_png)
        if sz <= 20480 or (w, h) != (2160, 2700):
            return False, f"portable PNG invalid: {w}x{h} {sz}B"

        rc, out, err = run_args(
            ["node", ".agents/skills/sonnet-xhigh-design-craft/scripts/visual_qa.mjs", "--mode", "graphic", "--preset", "ig-portrait", "--html", str(port_html), "--out-dir", "qa-output"],
            cwd=PORTABILITY_DIR,
            timeout=60,
        )
        if rc != 0:
            return False, f"portable visual_qa failed: {err or out}"

        rc, out, err = run_args(
            [sys.executable, ".agents/skills/neon-xhigh-media-video/scripts/probe_media.py", str(raw_clip_path), "--json"],
            cwd=PORTABILITY_DIR,
            timeout=30,
        )
        if rc != 0:
            return False, f"portable probe_media failed: {err or out}"
        pi = json.loads(out)
        if not pi.get("has_video") or not pi.get("has_audio"):
            return False, "portable probe_media returned incomplete streams"
        return True, f"cross-project ref_lock + render ({w}x{h}, {sz // 1024}KB) + strict QA + probe ok"

    check("e2e.portability.fresh_project", t_portability)

    # 10. v3.2 Creator Signature Themes Pack & Smart Surface Separation
    def t_ref_lock_signature_presets() -> tuple[bool, str]:
        expected = {
            "sky-editorial": ("#54A8E8", "#F7F9FC", "#1565D8"),
            "cobalt-studio": ("#0E46C7", "#F6F4EE", "#0E46C7"),
            "emerald-creator": ("#159A7D", "#F5F8F7", "#0D7A63"),
            "offwhite-electric": ("#1463FF", "#F2F1EC", "#1463FF"),
        }
        for name, (exp_hero, exp_content, exp_hl) in expected.items():
            out_json = SMOKE_DIR / f"sig_{name}.json"
            out_css = SMOKE_DIR / f"sig_{name}.css"
            rc, out, err = run_args(
                [sys.executable, str(REF_LOCK), "--template", name, "--out", str(out_json), "--emit-css", str(out_css)],
                timeout=30,
            )
            if rc != 0:
                return False, f"ref_lock --template {name} failed: {err or out}"
            data = json.loads(out_json.read_text(encoding="utf-8"))
            pal = data.get("palette", {})
            typo = data.get("typography", {})
            if pal.get("hero_bg") != exp_hero or pal.get("content_bg") != exp_content or pal.get("headline_accent") != exp_hl:
                return False, f"{name} palette mismatch: {pal}"
            if pal.get("bg") != exp_content:
                return False, f"{name} bg ({pal.get('bg')}) must equal readable content_bg ({exp_content})"
            if data.get("wcag", {}).get("ink_on_bg_ratio", 0) < 7.0:
                return False, f"{name} low ink contrast: {data.get('wcag')}"
            if "Anton" not in typo.get("masthead", "") or "Plus Jakarta Sans" not in typo.get("headline", ""):
                return False, f"{name} missing signature typography: {typo}"
            css_txt = out_css.read_text(encoding="utf-8")
            for tok in ("--hero-bg:", "--content-bg:", "--masthead-pill-bg:", "--font-masthead:", "--font-headline:", ".floating-badge", ".accent-word"):
                if tok not in css_txt:
                    return False, f"{name} CSS missing {tok}"

        # Smart Surface Separation test on saturated Sky Blue (#54A8E8) and Cobalt (#0E46C7) cover images
        for cover_name, hex_col in (("sky_cover", "#54A8E8"), ("cobalt_cover", "#0E46C7")):
            cov_png = SMOKE_DIR / f"{cover_name}.png"
            rc, _, err = run_args(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", f"color=c={hex_col}:s=540x675:d=1",
                    "-vf", "drawbox=x=70:y=220:w=400:h=210:color=#FFFFFF:t=fill",
                    "-frames:v", "1", str(cov_png),
                ],
                timeout=30,
            )
            if rc != 0:
                return False, f"synthetic {cover_name} failed: {err}"
            cov_lock = SMOKE_DIR / f"{cover_name}_lock.json"
            rc, out, err = run_args([sys.executable, str(REF_LOCK), "--ref", str(cov_png), "--out", str(cov_lock)], timeout=30)
            if rc != 0:
                return False, f"ref_lock --ref {cover_name} failed: {err or out}"
            cd = json.loads(cov_lock.read_text(encoding="utf-8"))
            cp = cd.get("palette", {})
            if cp.get("hero_bg") == cp.get("content_bg"):
                return False, f"{cover_name} failed Smart Surface Separation: hero_bg == content_bg ({cp.get('bg')})"
            if cp.get("bg") != cp.get("content_bg") or cd.get("theme_mode") != "light":
                return False, f"{cover_name} dumped saturated hero as light content bg: {cd.get('theme_mode')} {cp}"

        return True, "all 4 signature tokens verified + saturated cover hero/content auto-split verified"

    check("e2e.ref_lock.signature_presets", t_ref_lock_signature_presets)

    def t_sonnet_signature_qa() -> tuple[bool, str]:
        sonnet_dir = REPO_ROOT / "sonnet-xhigh-design-craft"
        presets_root = sonnet_dir / "templates" / "presets"
        render_g = sonnet_dir / "scripts" / "render_graphic.mjs"
        render_c = sonnet_dir / "scripts" / "render_carousel.mjs"
        vqa = sonnet_dir / "scripts" / "visual_qa.mjs"

        rendered_count = 0
        for name in ("sky-editorial", "cobalt-studio", "emerald-creator", "offwhite-electric"):
            for fname in ("carousel_slide.html", "carousel_inner_slide.html"):
                html_p = presets_root / name / fname
                out_png = SMOKE_DIR / f"sig_{name}_{fname.replace('.html', '.png')}"
                rc, out, err = run_args(
                    ["node", str(render_g), "--preset", "ig-portrait", "--html", str(html_p), "--out", str(out_png), "--scale", "2"],
                    timeout=90,
                )
                if rc != 0:
                    return False, f"render_graphic failed for {name}/{fname}: {err or out}"
                sz, w, h = _read_png_ihdr(out_png)
                if sz <= 20480 or (w, h) != (2160, 2700):
                    return False, f"{name}/{fname} invalid PNG: {w}x{h} {sz}B"
                qa_dir = SMOKE_DIR / f"sig_qa_{name}_{fname.replace('.html', '')}"
                rc, out, err = run_args(
                    ["node", str(vqa), "--mode", "graphic", "--preset", "ig-portrait", "--html", str(html_p), "--out-dir", str(qa_dir)],
                    timeout=60,
                )
                if rc != 0:
                    return False, f"visual_qa failed for {name}/{fname}: {err or out}"
                rendered_count += 1

        # Structured deck.json carousel generation using --template sky-editorial (cover + clean inner slide)
        sig_deck = SMOKE_DIR / "sig_deck.json"
        sig_deck.write_text(
            json.dumps(
                {
                    "slides": [
                        {
                            "kicker": "SIGNATURE COVER",
                            "masthead": "CREATOR STUDIO",
                            "title": "Stop editing reels manually.",
                            "accentWord": "reels manually.",
                            "body": "Two-color headlines and crisp cover diagrams with zero portrait dependency.",
                            "metric": "-14 LUFS",
                            "metricLabel": "MASTER TARGET",
                        },
                        {
                            "kicker": "CONTENT SLIDE",
                            "masthead": "CREATOR STUDIO",
                            "title": "Readable inner cards never flood white tables.",
                            "body": "Hero accent drops to a crisp header bar while tables remain bright.",
                            "metric": "18.2:1",
                            "metricLabel": "CONTRAST RATIO",
                        },
                    ]
                }
            ),
            encoding="utf-8",
        )
        sig_car_dir = SMOKE_DIR / "sig_carousel"
        rc, out, err = run_args(
            ["node", str(render_c), "--deck", str(sig_deck), "--template", "sky-editorial", "--out-dir", str(sig_car_dir), "--preset", "ig-portrait", "--scale", "2"],
            timeout=90,
        )
        if rc != 0:
            return False, f"render_carousel --template sky-editorial failed: {err or out}"
        for slide_name in ("slide_01.png", "slide_02.png"):
            sp = sig_car_dir / slide_name
            sz, w, h = _read_png_ihdr(sp)
            if sz <= 20480 or (w, h) != (2160, 2700):
                return False, f"signature deck {slide_name} invalid: {w}x{h} {sz}B"

        return True, f"{rendered_count} cover+inner slides 2160x2700 QA ok (0 overflow/svg/wcag) + deck render ok"

    check("e2e.sonnet.signature_qa", t_sonnet_signature_qa)

    def t_neon_signature_sync() -> tuple[bool, str]:
        neon_dir = REPO_ROOT / "neon-xhigh-media-video"
        opus_dir = REPO_ROOT / "opus-xhigh-architect"
        transcribe = neon_dir / "scripts" / "transcribe_captions.py"
        motion_js = neon_dir / "scripts" / "motion_render.mjs"
        probe = neon_dir / "scripts" / "probe_media.py"
        qa_sheet = neon_dir / "scripts" / "make_qa_sheet.py"
        router = opus_dir / "scripts" / "task_router.py"

        fake_words = SMOKE_DIR / "words_raw.json"
        for tpl, exp_bgr in (("sky-editorial", "E8A854"), ("emerald-creator", "A3C824")):
            cdir = SMOKE_DIR / f"sig_cap_{tpl}"
            rc, out, err = run_args(
                [sys.executable, str(transcribe), "--from-words", str(fake_words), "--out-dir", str(cdir), "--aspect", "9:16", "--template", tpl],
                timeout=30,
            )
            if rc != 0:
                return False, f"transcribe_captions --template {tpl} failed: {err or out}"
            ass_txt = (cdir / "captions.ass").read_text(encoding="utf-8")
            if exp_bgr not in ass_txt:
                return False, f"{tpl} captions.ass missing highlight BGR {exp_bgr}"

        sig_scenes = SMOKE_DIR / "sig_motion_scenes.json"
        sig_scenes.write_text(
            json.dumps(
                {
                    "title": "Cobalt Signature Motion",
                    "brand": "ANTIGRAVITY V3.2",
                    "scenes": [
                        {
                            "kicker": "COBALT STUDIO",
                            "masthead": "CREATOR STUDIO",
                            "headline": "Two-color headlines lock attention.",
                            "accentWord": "lock attention.",
                            "body": "Readable cream surface paired with deep cobalt header bands.",
                            "stat": "7.72:1",
                            "statLabel": "COBALT CONTRAST",
                            "duration": 1.0,
                        },
                        {
                            "kicker": "EMERALD CREATOR",
                            "masthead": "ZERO-API VIDEO",
                            "headline": "Ship mastered vertical reels faster.",
                            "accentWord": "reels faster.",
                            "body": "EBU R128 loudness and clean captions synced to brand lock.",
                            "stat": "-14 LUFS",
                            "statLabel": "AUDIO MASTER",
                            "duration": 1.0,
                            "theme": "emerald-creator",
                        },
                    ],
                }
            ),
            encoding="utf-8",
        )
        sig_mp4 = SMOKE_DIR / "sig_cobalt_motion.mp4"
        rc, out, err = run_args(
            ["node", str(motion_js), "--scenes", str(sig_scenes), "--template", "cobalt-studio", "--out", str(sig_mp4), "--aspect", "9:16", "--renderer", "playwright-ffmpeg", "--fps", "24"],
            timeout=180,
        )
        if rc != 0 or not sig_mp4.is_file():
            return False, f"motion_render --template cobalt-studio failed: {err or out}"
        rc, out, err = run_args([sys.executable, str(probe), str(sig_mp4), "--json"], timeout=30)
        if rc != 0:
            return False, f"probe sig_cobalt_motion failed: {err or out}"
        mi = json.loads(out)
        if mi.get("pix_fmt") != "yuv420p" or not mi.get("has_audio") or (mi.get("width"), mi.get("height")) != (1080, 1920):
            return False, f"sig motion mp4 invalid streams: {mi}"
        rc, out, err = run_args([sys.executable, str(qa_sheet), str(sig_mp4), "--out", str(SMOKE_DIR / "sig_motion_qa.png")], timeout=60)
        if rc != 0:
            return False, f"make_qa_sheet failed on sig_cobalt_motion: {err or out}"

        rc, out, err = run_args(
            [sys.executable, str(router), "--task", "make IG carousel and vertical reel", "--template", "offwhite-electric", "--json"],
            timeout=20,
        )
        if rc != 0:
            return False, f"task_router --template offwhite-electric failed: {err or out}"
        rjson = json.loads(out)
        if rjson.get("reference") != "offwhite-electric":
            return False, f"task_router dropped template ref: {rjson}"

        return True, f"captions E8A854/A3C824 + cobalt motion 1080x1920 ({mi['size_bytes'] // 1024}KB) + task_router ok"

    check("e2e.neon.signature_sync", t_neon_signature_sync)

    # 11. v4.0 Model-Adaptive Guardrails, Symlink MCP Doctor, Responsive QA, Security Probe & Installer Modes
    def t_v4_guardrails_and_modes() -> tuple[bool, str]:
        # A. validate_skills.py positive + negative unquoted colon auto-fix check
        rc, out, err = run_args([sys.executable, str(VALIDATE_SKILLS)], timeout=20)
        if rc != 0:
            return False, f"validate_skills failed on repo: {err or out}"
        bad_skill_root = SMOKE_DIR / "bad_skills"
        bs = bad_skill_root / "demo-broken"
        bs.mkdir(parents=True, exist_ok=True)
        (bs / "SKILL.md").write_text(
            "---\nname: demo-broken\ndescription: broken: unquoted colon description\n---\n"
            ".agents/skills/demo-broken ~/.gemini/config/skills/demo-broken ./demo-broken\n"
            "Never copy to project root.\nProof-of-Artifact.\n",
            encoding="utf-8",
        )
        rc_bad, _, _ = run_args([sys.executable, str(VALIDATE_SKILLS), "--root", str(bad_skill_root)], timeout=20)
        if rc_bad == 0:
            return False, "validate_skills did NOT fail on unquoted ': ' YAML description"
        rc_fix, out_fix, err_fix = run_args(
            [sys.executable, str(VALIDATE_SKILLS), "--root", str(bad_skill_root), "--fix"], timeout=20
        )
        if rc_fix != 0:
            return False, f"validate_skills --fix did not repair YAML colon: {err_fix or out_fix}"

        # B. mcp_doctor.py dry-run + real temp symlink + Serena headless auto-fix check
        for m in ("lean", "xhigh"):
            rc, out, err = run_args([sys.executable, str(MCP_DOCTOR), "--mode", m, "--dry-run"], timeout=20)
            if rc != 0:
                return False, f"mcp_doctor --mode {m} --dry-run failed: {err or out}"

        mcp_tmp = SMOKE_DIR / "mcp_sym_test"
        mcp_tmp.mkdir(parents=True, exist_ok=True)
        real_cfg = mcp_tmp / "real_mcp_config.json"
        link_cfg = mcp_tmp / "mcp_config.json"
        real_cfg.write_text(
            json.dumps({"mcpServers": {"context7": {"command": "npx", "args": ["-y", "@upstash/context7-mcp@latest"]}}}),
            encoding="utf-8",
        )
        link_cfg.symlink_to(real_cfg)
        serena_yml = mcp_tmp / "serena_config.yml"
        serena_yml.write_text("web_dashboard: true\nweb_dashboard_open_on_launch: true\n", encoding="utf-8")

        rc, out, err = run_args(
            [
                sys.executable,
                str(MCP_DOCTOR),
                "--mode",
                "xhigh",
                "--with-serena",
                "--config",
                str(link_cfg),
                "--serena-config",
                str(serena_yml),
                "--json",
            ],
            timeout=20,
        )
        if rc != 0:
            return False, f"mcp_doctor --mode xhigh symlink write failed: {err or out}"
        if not link_cfg.is_symlink():
            return False, "mcp_doctor broke symlink on mcp_config.json"
        if not list(mcp_tmp.glob("real_mcp_config.json.*.bak")):
            return False, "mcp_doctor did not create timestamped .bak backup"
        if "web_dashboard_open_on_launch: false" not in serena_yml.read_text(encoding="utf-8"):
            return False, "mcp_doctor did not enforce web_dashboard_open_on_launch: false"

        rc, out, err = run_args(
            [sys.executable, str(MCP_DOCTOR), "--mode", "lean", "--config", str(link_cfg), "--serena-config", str(serena_yml), "--json"],
            timeout=20,
        )
        if rc != 0:
            return False, f"mcp_doctor --mode lean symlink write failed: {err or out}"
        lean_servers = sorted(json.loads(real_cfg.read_text(encoding="utf-8")).get("mcpServers", {}).keys())
        if lean_servers != ["chrome-devtools", "context7"]:
            return False, f"mcp_doctor --mode lean unexpected servers: {lean_servers}"

        # C. pkg_version_gate.mjs offline + clean_dev.sh --check-only
        rc, out, err = run_args(
            ["node", str(PKG_GATE), "--package-json", str(REPO_ROOT / "package.json"), "--offline", "--json"],
            timeout=20,
        )
        if rc != 0 or len(json.loads(out).get("checked", [])) < 4:
            return False, f"pkg_version_gate --offline failed: {err or out}"

        rc, out, err = run_args(["bash", str(CLEAN_DEV), "--dir", str(REPO_ROOT), "--check-only"], timeout=20)
        if rc != 0:
            return False, f"clean_dev --check-only failed: {err or out}"

        # D. security_probe.sh real HTTP 401 pass + 200 reject check
        class AuthProbeHandler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                code = 401 if self.path == "/protected" else 200
                self.send_response(code)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, format, *args):  # noqa: A002
                return

        srv = http.server.HTTPServer(("127.0.0.1", 0), AuthProbeHandler)
        p_port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            rc_401, out_401, err_401 = run_args(["bash", str(SEC_PROBE), f"http://127.0.0.1:{p_port}/protected"], timeout=15)
            if rc_401 != 0:
                return False, f"security_probe failed on 401 protected route: {err_401 or out_401}"
            rc_200, _, _ = run_args(["bash", str(SEC_PROBE), f"http://127.0.0.1:{p_port}/open"], timeout=15)
            if rc_200 == 0:
                return False, "security_probe did NOT reject unprotected 200 route"
        finally:
            srv.shutdown()
            srv.server_close()

        # E. agency-web-designer/scripts/web_responsive_qa.mjs (3 viewports clean + intentional overflow fail)
        awd_qa = REPO_ROOT / "agency-web-designer" / "scripts" / "web_responsive_qa.mjs"
        rqa_out = SMOKE_DIR / "v4_resp_qa"
        rc, out, err = run_args(
            [
                "node",
                str(awd_qa),
                "--html",
                str(REPO_ROOT / "sonnet-xhigh-design-craft" / "templates" / "website_editorial.html"),
                "--viewports",
                "1440x900,768x1024,390x844",
                "--out-dir",
                str(rqa_out),
            ],
            timeout=90,
        )
        if rc != 0:
            return False, f"agency-web-designer web_responsive_qa failed: {err or out}"
        for shot in ("qa_desktop.png", "qa_tablet.png", "qa_mobile.png", "responsive_qa_report.json"):
            if not (rqa_out / shot).is_file():
                return False, f"web_responsive_qa missing {shot}"

        bad_overflow = SMOKE_DIR / "bad_overflow.html"
        bad_overflow.write_text(
            '<!DOCTYPE html><html><body style="margin:0;"><h1>Wide</h1><div style="width:1800px;height:80px;">overflow</div><p>Body text > 20 characters.</p></body></html>',
            encoding="utf-8",
        )
        rc_ov, _, _ = run_args(
            ["node", str(awd_qa), "--html", str(bad_overflow), "--viewports", "390x844", "--out-dir", str(SMOKE_DIR / "v4_bad_ov")],
            timeout=60,
        )
        if rc_ov == 0:
            return False, "agency-web-designer web_responsive_qa did NOT reject horizontal overflow"

        # Verify agency-web-designer token budget < 1400 via validate_skills --json
        rc_vs, out_vs, err_vs = run_args([sys.executable, str(VALIDATE_SKILLS), "--max-tokens", "1400", "--json"], timeout=20)
        if rc_vs != 0:
            return False, f"validate_skills --max-tokens 1400 failed: {err_vs or out_vs}"

        # F. sync_ecosystem.py --dry-run (lean=7, full=25) & --verify
        rc, out, err = run_args([sys.executable, str(SYNC_ECOSYSTEM), "--mode", "lean", "--dry-run", "--json"], timeout=20)
        if rc != 0 or json.loads(out).get("count") != 7:
            return False, f"sync_ecosystem --mode lean --dry-run unexpected: {err or out}"
        rc, out, err = run_args([sys.executable, str(SYNC_ECOSYSTEM), "--mode", "full", "--dry-run", "--json"], timeout=20)
        if rc != 0 or json.loads(out).get("count") != 25:
            return False, f"sync_ecosystem --mode full --dry-run unexpected: {err or out}"
        rc, out, err = run_args([sys.executable, str(SYNC_ECOSYSTEM), "--category", "ui-design", "--verify"], timeout=20)
        if rc != 0:
            return False, f"sync_ecosystem --verify failed: {err or out}"

        # G. task_router 5-pillar routing + install.sh --mode lean (--dry-run + isolated --target --skip-mcp --ecosystem none)
        router = REPO_ROOT / "opus-xhigh-architect" / "scripts" / "task_router.py"
        rc, out, err = run_args([sys.executable, str(router), "--start", "--mode", "lean", "--json"], timeout=20)
        if rc != 0:
            return False, f"task_router --mode lean failed: {err or out}"
        rt = json.loads(out)
        if sorted(rt.get("recommended_mcp", [])) != ["chrome-devtools", "context7"] or rt.get("execution_constraints", {}).get("lazy_load_pillars") != 1:
            return False, f"task_router lean constraints mismatch: {rt}"

        rc, out, err = run_args([sys.executable, str(router), "--task", "redesign website landing page responsive UI", "--json"], timeout=20)
        if rc != 0 or "agency-web-designer" not in json.loads(out).get("skill_chain", []):
            return False, f"task_router web task missed agency-web-designer: {err or out}"

        rc, out, err = run_args([sys.executable, str(router), "--task", "make 4:5 carousel and thumbnail", "--json"], timeout=20)
        if rc != 0 or "sonnet-xhigh-design-craft" not in json.loads(out).get("skill_chain", []):
            return False, f"task_router carousel task missed sonnet-xhigh-design-craft: {err or out}"

        rc, out, err = run_args(["bash", str(INSTALL_SH), "--dry-run"], timeout=20)
        if rc != 0:
            return False, f"install.sh --dry-run (default) failed: {err or out}"

        rc, out, err = run_args(["bash", str(INSTALL_SH), "--mode", "lean", "--dry-run"], timeout=20)
        if rc != 0:
            return False, f"install.sh --mode lean --dry-run failed: {err or out}"

        inst_v4 = SMOKE_DIR / "v4_install_target"
        tp_dir = inst_v4 / ".agents" / "skills" / "third-party-demo"
        tp_dir.mkdir(parents=True, exist_ok=True)
        (tp_dir / "SKILL.md").write_text(
            "---\nname: third-party-demo\ndescription: \"Valid third-party skill without studio boilerplate.\"\n---\n\n# Third Party Demo\n",
            encoding="utf-8",
        )
        (inst_v4 / "AGENTS.md").write_text("# Custom User Agents File\nKeep this user rule intact.\n", encoding="utf-8")
        (inst_v4 / "user_app.py").write_text("print('user file')\n", encoding="utf-8")

        for _ in range(2):
            rc, out, err = run_args(
                ["bash", str(INSTALL_SH), "--mode", "lean", "--ecosystem", "none", "--target", str(inst_v4), "--preset", "all", "--skip-mcp"],
                timeout=30,
            )
            if rc != 0:
                return False, f"install.sh --mode lean --target (with pre-existing third-party skill) failed: {err or out}"
        agents_txt = (inst_v4 / "AGENTS.md").read_text(encoding="utf-8")
        if agents_txt.count("ANTIGRAVITY-XHIGH-SKILLS:START") != 1 or "Keep this user rule intact." not in agents_txt:
            return False, f"AGENTS.md idempotency failed:\n{agents_txt}"
        rc_tp, out_tp, err_tp = run_args(
            [sys.executable, str(VALIDATE_SKILLS), "--root", str(inst_v4 / ".agents" / "skills"), "--json"], timeout=20
        )
        if rc_tp != 0:
            return False, f"validate_skills --root <with third-party> failed unexpectedly: {err_tp or out_tp}"
        tp_report = json.loads(out_tp)
        tp_entry = next((s for s in tp_report.get("skills", []) if s.get("skill") == "third-party-demo"), None)
        if not tp_entry or not tp_entry.get("ok") or not tp_entry.get("warnings"):
            return False, f"expected valid [WARN] report for third-party-demo, got: {tp_entry}"
        for req_p in (
            inst_v4 / "START_PROMPT.md",
            inst_v4 / "brain.md",
            inst_v4 / ".agents" / "rules" / "start-router.md",
            inst_v4 / ".agents" / "skills" / "agency-web-designer" / "SKILL.md",
            inst_v4 / ".agents" / "skills" / "configs" / "ecosystem_25_registry.json",
            inst_v4 / ".agents" / "skills" / "configs" / "profiles" / "lean.json",
            inst_v4 / ".agents" / "skills" / "scripts" / "sync_ecosystem.py",
        ):
            if not req_p.is_file():
                return False, f"v4 install missing {req_p}"

        # Uninstall cleans studio artifacts while preserving user files + third-party skills
        rc_un, out_un, err_un = run_args(["bash", str(INSTALL_SH), "--target", str(inst_v4), "--uninstall"], timeout=20)
        if rc_un != 0:
            return False, f"install.sh --uninstall failed: {err_un or out_un}"
        if (inst_v4 / "brain.md").exists() or (inst_v4 / ".agents" / "skills" / "neon-xhigh-media-video").exists():
            return False, "install.sh --uninstall left studio artifacts behind"
        if not (inst_v4 / "user_app.py").is_file() or not (tp_dir / "SKILL.md").is_file():
            return False, "install.sh --uninstall deleted user files or pre-existing third-party skills"
        agents_after = (inst_v4 / "AGENTS.md").read_text(encoding="utf-8")
        if "Keep this user rule intact." not in agents_after or "ANTIGRAVITY-XHIGH-SKILLS:START" in agents_after:
            return False, f"AGENTS.md uninstall failed:\n{agents_after}"

        # Test video preset cleanly on separate temp dir
        inst_vid = SMOKE_DIR / "v4_preset_video"
        rc_vid, out_vid, err_vid = run_args(
            ["bash", str(INSTALL_SH), "--target", str(inst_vid), "--preset", "video"], timeout=30
        )
        if rc_vid != 0:
            return False, f"install.sh --preset video failed: {err_vid or out_vid}"
        if not (inst_vid / ".agents" / "skills" / "neon-xhigh-media-video" / "SKILL.md").is_file() or (
            inst_vid / ".agents" / "skills" / "agency-web-designer"
        ).exists():
            return False, "install.sh --preset video did not scope skills cleanly"

        return True, "5 pillars validated (<1400 tok), 25-tool ecosystem sync, symlink mcp_doctor+serena, pkg_gate, clean_dev, 401/200 probe, 3-viewport QA (+overflow fail), router & installer ok"

    check("e2e.v4.guardrails_and_modes", t_v4_guardrails_and_modes)

    if all_ok:
        shutil.rmtree(SMOKE_DIR, ignore_errors=True)
        shutil.rmtree(PORTABILITY_DIR, ignore_errors=True)
    return all_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Strict master gatekeeper for antigravity-xhigh-skills v3.")
    parser.add_argument("--phase", choices=["1", "2", "3", "4"], help="Run a specific phase gate.")
    parser.add_argument("--skill", type=str, help="Validate a single skill folder.")
    parser.add_argument("--all", action="store_true", help="Run Phase 1 + Phase 2 + full E2E smoke tests.")
    args = parser.parse_args()

    if args.phase == "1":
        ok = run_phase1()
        emit("PASS" if ok else "FAIL", "GATE SUMMARY (phase 1)", "exit 0" if ok else "exit 1")
        return 0 if ok else 1
    if args.phase == "2":
        ok = run_phase2()
        emit("PASS" if ok else "FAIL", "GATE SUMMARY (phase 2)", "exit 0" if ok else "exit 1")
        return 0 if ok else 1
    if args.phase in ("3", "4"):
        ok1 = run_phase1()
        ok2 = run_phase2()
        ok3 = run_phase3_smoke()
        ok = ok1 and ok2 and ok3
        emit("PASS" if ok else "FAIL", f"GATE SUMMARY (phase {args.phase})", "exit 0" if ok else "exit 1")
        return 0 if ok else 1
    if args.skill:
        ok = run_skill_gate(args.skill)
        emit("PASS" if ok else "FAIL", f"GATE SUMMARY ({args.skill})", "exit 0" if ok else "exit 1")
        return 0 if ok else 1
    if args.all:
        ok1 = run_phase1()
        ok2 = run_phase2()
        ok3 = run_phase3_smoke()
        ok = ok1 and ok2 and ok3
        emit("PASS" if ok else "FAIL", "GATE SUMMARY (all)", "exit 0" if ok else "exit 1")
        return 0 if ok else 1

    ok1 = run_phase1()
    ok2 = run_phase2()
    ok = ok1 and ok2
    emit("PASS" if ok else "FAIL", "GATE SUMMARY (core)", "exit 0" if ok else "exit 1")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
