#!/usr/bin/env python3
"""Environment, dependency, and MCP plugin doctor for antigravity-xhigh-skills v3.

Checks Core runtimes, FFmpeg broadcast filters, Design/Playwright tooling,
Video Studio dependencies (faster-whisper, auto-editor, scenedetect,
hyperframes/remotion), Code QA linters, and open-source MCP configuration.
Supports --json and --fix-hints.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
INSTALL_ROOT = SCRIPT_DIR.parent

REQUIRED_MCP_SERVERS = (
    "playwright",
    "context7",
    "filesystem",
    "fetch",
    "github",
)

REQUIRED_FFMPEG_FILTERS = (
    "ass",
    "subtitles",
    "loudnorm",
    "acompressor",
    "sidechaincompress",
    "silencedetect",
    "blackdetect",
    "volumedetect",
    "overlay",
    "zoompan",
)


def resolve_origin_roots() -> list[pathlib.Path]:
    """Return candidate repo roots (install root + .xhigh_origin target if present)."""
    roots = [INSTALL_ROOT]
    for candidate in (
        INSTALL_ROOT / ".xhigh_origin",
        pathlib.Path.cwd() / ".agents" / "skills" / ".xhigh_origin",
        pathlib.Path.home() / ".gemini" / "config" / "skills" / ".xhigh_origin",
    ):
        if candidate.is_file():
            raw = candidate.read_text(encoding="utf-8").strip()
            if raw:
                origin_path = pathlib.Path(raw).expanduser().resolve()
                if origin_path.is_dir() and origin_path not in roots:
                    roots.append(origin_path)
    return roots


def run_cmd(args: list[str], timeout: int = 12, env: dict[str, str] | None = None) -> tuple[bool, str]:
    """Execute a command safely without shell=True."""
    try:
        res = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        out = (res.stdout or res.stderr).strip()
        return res.returncode == 0, out.splitlines()[0] if out else ""
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as exc:
        return False, str(exc)


def check_binary(name: str, version_args: list[str] | None = None) -> dict[str, Any]:
    path = shutil.which(name)
    if not path:
        return {"ok": False, "path": None, "version": None}
    version = None
    if version_args:
        ok, line = run_cmd([path, *version_args])
        version = line if ok or line else None
    return {"ok": True, "path": path, "version": version}


def find_venv_python(roots: list[pathlib.Path]) -> pathlib.Path | None:
    for root in roots:
        for rel in (".venv/bin/python3", ".venv/bin/python", ".venv/Scripts/python.exe"):
            cand = root / rel
            if cand.is_file():
                return cand
    return None


def find_venv_bin(name: str, roots: list[pathlib.Path]) -> pathlib.Path | None:
    for root in roots:
        for rel in (f".venv/bin/{name}", f".venv/Scripts/{name}.exe"):
            cand = root / rel
            if cand.is_file():
                return cand
    return None


def check_python_module(module: str, venv_python: pathlib.Path | None) -> dict[str, Any]:
    candidates: list[tuple[str, str]] = []
    if venv_python:
        candidates.append(("venv", str(venv_python)))
    sys_py = shutil.which("python3") or sys.executable
    candidates.append(("system", sys_py))
    for source, py_bin in candidates:
        ok, out = run_cmd([py_bin, "-c", f"import {module}; print(getattr({module}, '__version__', 'installed'))"])
        if ok:
            return {"ok": True, "source": source, "python": py_bin, "version": out or "installed"}
    return {"ok": False, "source": None, "python": None, "version": None}


def check_ffmpeg_filters() -> dict[str, Any]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"ok": False, "missing": list(REQUIRED_FFMPEG_FILTERS), "available": []}
    try:
        res = subprocess.run(
            [ffmpeg, "-hide_banner", "-filters"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        blob = (res.stdout or "") + "\n" + (res.stderr or "")
    except Exception as exc:
        return {"ok": False, "error": str(exc), "missing": list(REQUIRED_FFMPEG_FILTERS), "available": []}

    available = []
    missing = []
    for filt in REQUIRED_FFMPEG_FILTERS:
        if f" {filt} " in blob:
            available.append(filt)
        else:
            missing.append(filt)
    return {"ok": len(missing) == 0, "available": available, "missing": missing}


def check_playwright(roots: list[pathlib.Path]) -> dict[str, Any]:
    node = shutil.which("node")
    if not node:
        return {"ok": False, "package_path": None, "chromium_path": None, "chromium_exists": False, "resvg_ok": False}

    search_paths = [str(pathlib.Path.cwd() / "node_modules")]
    for root in roots:
        nm = root / "node_modules"
        if nm.is_dir():
            search_paths.append(str(nm))
    env_node_path = os.environ.get("NODE_PATH", "")
    if env_node_path:
        search_paths.extend(env_node_path.split(os.pathsep))

    probe_js = (
        "const fs=require('fs');"
        "const paths=JSON.parse(process.argv[1]);"
        "let pwPath=null, resvgOk=false;"
        "for (const base of [null, ...paths]) {"
        "  try {"
        "    const opts = base ? {paths:[base]} : undefined;"
        "    if (!pwPath) pwPath = require.resolve('playwright', opts);"
        "  } catch {}"
        "  try {"
        "    const opts = base ? {paths:[base]} : undefined;"
        "    if (!resvgOk) { require.resolve('@resvg/resvg-js', opts); resvgOk = true; }"
        "  } catch {}"
        "}"
        "let exe=null, exists=false;"
        "if (pwPath) {"
        "  try {"
        "    const pw = require(pwPath);"
        "    exe = pw.chromium.executablePath();"
        "    exists = Boolean(exe && fs.existsSync(exe));"
        "  } catch (e) { exe = String(e.message || e); }"
        "}"
        "console.log(JSON.stringify({pwPath, exe, exists, resvgOk}));"
    )
    try:
        res = subprocess.run(
            [node, "-e", probe_js, json.dumps(search_paths)],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout.strip().splitlines()[-1])
            return {
                "ok": bool(data.get("pwPath") and data.get("exists")),
                "package_path": data.get("pwPath"),
                "chromium_path": data.get("exe"),
                "chromium_exists": bool(data.get("exists")),
                "resvg_ok": bool(data.get("resvgOk")),
            }
    except Exception:
        pass
    return {"ok": False, "package_path": None, "chromium_path": None, "chromium_exists": False, "resvg_ok": False}


def check_node_tool(name: str, roots: list[pathlib.Path]) -> dict[str, Any]:
    path = shutil.which(name)
    if path:
        return {"ok": True, "path": path, "source": "path"}
    for root in roots:
        cand = root / "node_modules" / ".bin" / name
        if cand.is_file():
            return {"ok": True, "path": str(cand), "source": "local_node_modules"}
    cwd_cand = pathlib.Path.cwd() / "node_modules" / ".bin" / name
    if cwd_cand.is_file():
        return {"ok": True, "path": str(cwd_cand), "source": "cwd_node_modules"}
    return {"ok": False, "path": None, "source": None}


def check_mcp_configs(roots: list[pathlib.Path]) -> dict[str, Any]:
    recommended = None
    for root in roots:
        cand = root / "configs" / "recommended-mcp.json"
        if cand.is_file():
            recommended = cand
            break

    servers: list[str] = []
    missing_servers = list(REQUIRED_MCP_SERVERS)
    if recommended:
        try:
            data = json.loads(recommended.read_text(encoding="utf-8"))
            servers = sorted(data.get("mcpServers", {}).keys())
            missing_servers = [s for s in REQUIRED_MCP_SERVERS if s not in servers]
        except Exception:
            pass

    workspace_candidates = [
        pathlib.Path.cwd() / ".agents" / "mcp.json",
        pathlib.Path.cwd() / ".mcp.json",
        INSTALL_ROOT / ".agents" / "mcp.json",
    ]
    workspace_found = [str(p) for p in workspace_candidates if p.is_file()]
    gemini_dir = pathlib.Path.home() / ".gemini"
    return {
        "ok": bool(recommended and not missing_servers),
        "recommended_path": str(recommended) if recommended else None,
        "servers": servers,
        "missing_servers": missing_servers,
        "workspace_mcp_configs": workspace_found,
        "gemini_dir_exists": gemini_dir.is_dir(),
    }


def collect_report() -> tuple[dict[str, Any], list[str]]:
    roots = resolve_origin_roots()
    venv_py = find_venv_python(roots)

    core = {
        "git": check_binary("git", ["--version"]),
        "python3": check_binary("python3", ["--version"]),
        "node": check_binary("node", ["--version"]),
        "npm": check_binary("npm", ["--version"]),
        "ffmpeg": check_binary("ffmpeg", ["-version"]),
        "ffprobe": check_binary("ffprobe", ["-version"]),
        "gh": check_binary("gh", ["--version"]),
        "ffmpeg_filters": check_ffmpeg_filters(),
    }

    pw_status = check_playwright(roots)
    design = {
        "playwright": {
            "ok": pw_status["ok"],
            "package_path": pw_status["package_path"],
            "chromium_path": pw_status["chromium_path"],
            "chromium_exists": pw_status["chromium_exists"],
        },
        "resvg_js": {"ok": pw_status["resvg_ok"], "optional": True},
    }

    ae_bin = find_venv_bin("auto-editor", roots) or shutil.which("auto-editor")
    sd_bin = find_venv_bin("scenedetect", roots) or shutil.which("scenedetect")
    sd_mod = check_python_module("scenedetect", venv_py)
    fw_mod = check_python_module("faster_whisper", venv_py)
    video_studio = {
        "faster_whisper": fw_mod,
        "auto_editor": {"ok": bool(ae_bin), "path": str(ae_bin) if ae_bin else None},
        "scenedetect": {
            "ok": bool(sd_bin or sd_mod["ok"]),
            "path": str(sd_bin) if sd_bin else None,
            "module_source": sd_mod["source"],
        },
        "npx": check_binary("npx", ["--version"]),
        "hyperframes": check_node_tool("hyperframes", roots),
        "remotion": check_node_tool("remotion", roots),
        "playwright_ffmpeg_fallback": {"ok": bool(pw_status["ok"] and core["ffmpeg"]["ok"])},
    }

    code_qa = {
        "ruff": check_binary("ruff", ["--version"]),
        "pytest": check_binary("pytest", ["--version"]),
        "eslint": check_node_tool("eslint", roots),
    }

    mcp = check_mcp_configs(roots)

    hints: list[str] = []
    if not core["ffmpeg"]["ok"] or not core["ffprobe"]["ok"]:
        hints.append("Install FFmpeg + ffprobe: brew install ffmpeg  # or: sudo apt-get install -y ffmpeg")
    elif not core["ffmpeg_filters"]["ok"]:
        missing_f = ", ".join(core["ffmpeg_filters"]["missing"])
        hints.append(f"FFmpeg missing required filters ({missing_f}): reinstall full build (e.g. brew install ffmpeg)")
    if not core["node"]["ok"] or not core["npm"]["ok"]:
        hints.append("Install Node.js 20+ LTS: brew install node  # or via nvm")
    if not core["gh"]["ok"]:
        hints.append("Install GitHub CLI (optional): brew install gh")
    if not design["playwright"]["ok"]:
        hints.append(f"Install Playwright + Chromium: bash {INSTALL_ROOT / 'scripts' / 'bootstrap.sh'} --design")
    if not (video_studio["faster_whisper"]["ok"] and video_studio["auto_editor"]["ok"] and video_studio["scenedetect"]["ok"]):
        hints.append(f"Install Video Studio Python deps (.venv): bash {INSTALL_ROOT / 'scripts' / 'bootstrap.sh'} --media")
    if not (video_studio["hyperframes"]["ok"] or video_studio["remotion"]["ok"]):
        hints.append(
            f"Optional Hyperframes/Remotion motion engine check: bash {INSTALL_ROOT / 'scripts' / 'bootstrap.sh'} --motion "
            "(built-in playwright-ffmpeg fallback already works when Playwright + FFmpeg are present)"
        )
    if not code_qa["ruff"]["ok"]:
        hints.append("Install ruff linter: pipx install ruff  # or: brew install ruff")
    if not code_qa["pytest"]["ok"]:
        hints.append("Install pytest: pipx install pytest  # or: python3 -m pip install --user pytest")
    if not code_qa["eslint"]["ok"]:
        hints.append("Install eslint (per JS/TS project): npm install -D eslint")
    if not mcp["workspace_mcp_configs"]:
        hints.append(f"Merge recommended MCP pack into workspace: bash {INSTALL_ROOT / 'scripts' / 'bootstrap.sh'} --plugins")

    report = {
        "origin_roots": [str(r) for r in roots],
        "venv_python": str(venv_py) if venv_py else None,
        "core": core,
        "design": design,
        "video_studio": video_studio,
        "code_qa": code_qa,
        "mcp": mcp,
        "fix_hints": hints,
    }
    return report, hints


def print_human_report(report: dict[str, Any], show_hints: bool) -> None:
    def row(label: str, ok: bool, detail: str = "") -> None:
        tag = "[PASS]" if ok else "[MISS]"
        suffix = f"  ({detail})" if detail else ""
        print(f"  {tag} {label:<28}{suffix}")

    print("== Core Runtime ==")
    for key in ("git", "python3", "node", "npm", "ffmpeg", "ffprobe", "gh"):
        item = report["core"][key]
        row(key, item["ok"], item.get("version") or item.get("path") or "")
    ff = report["core"]["ffmpeg_filters"]
    row(
        "ffmpeg_filters",
        ff["ok"],
        "all required filters present" if ff["ok"] else f"missing: {', '.join(ff.get('missing', []))}",
    )

    print("\n== Design & Graphic Stack ==")
    pw = report["design"]["playwright"]
    row("playwright + chromium", pw["ok"], pw.get("chromium_path") or "")
    resvg = report["design"]["resvg_js"]
    row("@resvg/resvg-js (optional)", resvg["ok"], "installed" if resvg["ok"] else "optional")

    print("\n== Video & Motion Studio ==")
    vs = report["video_studio"]
    row("faster-whisper", vs["faster_whisper"]["ok"], vs["faster_whisper"].get("source") or "")
    row("auto-editor", vs["auto_editor"]["ok"], vs["auto_editor"].get("path") or "")
    row("scenedetect", vs["scenedetect"]["ok"], vs["scenedetect"].get("path") or vs["scenedetect"].get("module_source") or "")
    row("npx", vs["npx"]["ok"], vs["npx"].get("version") or "")
    row("hyperframes (preferred)", vs["hyperframes"]["ok"], vs["hyperframes"].get("path") or "optional")
    row("remotion (fallback #1)", vs["remotion"]["ok"], vs["remotion"].get("path") or "optional")
    row("playwright-ffmpeg (builtin)", vs["playwright_ffmpeg_fallback"]["ok"], "ready" if vs["playwright_ffmpeg_fallback"]["ok"] else "needs playwright + ffmpeg")

    print("\n== Code QA ==")
    for key in ("ruff", "pytest", "eslint"):
        item = report["code_qa"][key]
        row(key, item["ok"], item.get("path") or "")

    print("\n== MCP Pack ==")
    mcp = report["mcp"]
    row(
        "recommended-mcp.json",
        mcp["ok"],
        f"{len(mcp['servers'])} servers" if mcp["ok"] else f"missing: {', '.join(mcp['missing_servers'])}",
    )
    row(
        "workspace_mcp_config",
        bool(mcp["workspace_mcp_configs"]),
        ", ".join(mcp["workspace_mcp_configs"]) if mcp["workspace_mcp_configs"] else "not merged yet",
    )
    row("~/.gemini dir", mcp["gemini_dir_exists"], "exists" if mcp["gemini_dir_exists"] else "absent")

    if show_hints and report["fix_hints"]:
        print("\n== Fix Hints ==")
        for hint in report["fix_hints"]:
            print(f"  -> {hint}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check environment, open-source toolchains, and MCP configuration for antigravity-xhigh-skills v3."
    )
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    parser.add_argument("--fix-hints", action="store_true", help="Print one-line install commands for missing tools.")
    parser.add_argument(
        "--strict-core",
        action="store_true",
        help="Exit non-zero if a core runtime binary (git, python3, node, npm, ffmpeg, ffprobe) is missing.",
    )
    args = parser.parse_args()

    report, _ = collect_report()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_human_report(report, show_hints=args.fix_hints or True)

    if args.strict_core:
        required = ("git", "python3", "node", "npm", "ffmpeg", "ffprobe")
        missing = [k for k in required if not report["core"][k]["ok"]]
        if missing:
            print(f"ERROR: Missing core binaries: {', '.join(missing)}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
