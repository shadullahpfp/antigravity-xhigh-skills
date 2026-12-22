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
    "carbon-xhigh-engineer",
    "sonnet-xhigh-design-craft",
    "neon-xhigh-media-video",
]
SKILL_DIRS = [REPO_ROOT / name for name in SKILL_NAMES]
CHECK_SETUP = REPO_ROOT / "scripts" / "check_setup.py"
BOOTSTRAP = REPO_ROOT / "scripts" / "bootstrap.sh"
GATE = REPO_ROOT / "scripts" / "gate_check.py"
INSTALL_SH = REPO_ROOT / "install.sh"
RECOMMENDED_MCP = REPO_ROOT / "configs" / "recommended-mcp.json"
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
        for f in (INSTALL_SH, CHECK_SETUP, BOOTSTRAP, GATE, RECOMMENDED_MCP, OPEN_SOURCE_STACK, REPO_ROOT / ".gitignore"):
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

    checks.append(("phase1.layout", check_layout))
    checks.append(("phase1.mcp_pack", check_mcp_pack))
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


def run_phase3_smoke() -> bool:
    """Placeholder upgraded in Phase 3 with full real E2E stress tests."""
    print("\n=== Phase 3 E2E Smoke Tests ===", flush=True)
    emit("FAIL", "phase3.suite", "Phase 3 E2E stress suite not yet upgraded (run after Phase 2)")
    return False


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

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
