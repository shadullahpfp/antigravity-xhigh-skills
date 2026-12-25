#!/usr/bin/env python3
"""Symlink-safe MCP & Serena headless configurator for antigravity-xhigh-skills v4.0.

Safely manages ~/.gemini/antigravity/mcp_config.json (preserving symlinks across
write/backup via resolved target), supports --mode lean|xhigh, --dry-run, --check,
creates timestamped .bak backups, and checks/enforces `web_dashboard_open_on_launch: false`
in ~/.serena/serena_config.yml whenever Serena MCP is configured.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import re
import shutil
import sys
from typing import Any

DEFAULT_MCP_CONFIG = pathlib.Path.home() / ".gemini" / "antigravity" / "mcp_config.json"
DEFAULT_SERENA_CONFIG = pathlib.Path.home() / ".serena" / "serena_config.yml"

LEAN_SERVERS = ("context7", "chrome-devtools")
XHIGH_CORE_SERVERS = ("context7", "chrome-devtools", "playwright")

BUILTIN_SERVER_DEFS: dict[str, dict[str, Any]] = {
    "context7": {
        "command": "npx",
        "args": ["-y", "@upstash/context7-mcp@latest"],
    },
    "chrome-devtools": {
        "command": "npx",
        "args": ["-y", "chrome-devtools-mcp@latest"],
    },
    "playwright": {
        "command": "npx",
        "args": ["-y", "@playwright/mcp@latest"],
    },
    "serena": {
        "command": "uvx",
        "args": ["--from", "git+https://github.com/oraios/serena", "serena", "start-mcp-server"],
    },
}


def resolve_symlink_target(path: pathlib.Path) -> tuple[pathlib.Path, bool, pathlib.Path]:
    expanded = path.expanduser()
    is_sym = expanded.is_symlink()
    resolved = expanded.resolve() if (expanded.exists() or is_sym) else expanded.absolute()
    return expanded, is_sym, resolved


def inspect_serena_headless(serena_path: pathlib.Path) -> dict[str, Any]:
    if not serena_path.is_file():
        return {"exists": False, "path": str(serena_path), "headless_ok": True, "current_value": None}
    txt = serena_path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"^\s*web_dashboard_open_on_launch\s*:\s*([^\s#]+)", txt, re.M)
    if not m:
        return {"exists": True, "path": str(serena_path), "headless_ok": False, "current_value": "missing"}
    val = m.group(1).strip().lower()
    return {
        "exists": True,
        "path": str(serena_path),
        "headless_ok": val == "false",
        "current_value": val,
    }


def make_timestamped_backup(target: pathlib.Path, dry_run: bool) -> pathlib.Path | None:
    if not target.exists():
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bak = target.with_name(f"{target.name}.{stamp}.bak")
    counter = 1
    while bak.exists():
        bak = target.with_name(f"{target.name}.{stamp}_{counter}.bak")
        counter += 1
    if not dry_run:
        shutil.copy2(target, bak)
    return bak


def atomic_write_preserving_target(resolved_target: pathlib.Path, text: str) -> None:
    resolved_target.parent.mkdir(parents=True, exist_ok=True)
    tmp = resolved_target.with_name(f".{resolved_target.name}.tmp.{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, resolved_target)


def apply_serena_headless(serena_path: pathlib.Path, dry_run: bool) -> dict[str, Any]:
    info = inspect_serena_headless(serena_path)
    if not info["exists"] or info["headless_ok"]:
        return {"changed": False, "backup": None, **info}

    orig = serena_path.read_text(encoding="utf-8", errors="ignore")
    if re.search(r"^\s*web_dashboard_open_on_launch\s*:", orig, re.M):
        updated = re.sub(
            r"^(\s*web_dashboard_open_on_launch\s*:\s*)[^\s#]+",
            r"\1false",
            orig,
            count=1,
            flags=re.M,
        )
    else:
        sep = "" if orig.endswith("\n") else "\n"
        updated = f"{orig}{sep}web_dashboard_open_on_launch: false\n"

    bak = make_timestamped_backup(serena_path, dry_run=dry_run)
    if not dry_run:
        atomic_write_preserving_target(serena_path.resolve(), updated)
    return {
        "changed": True,
        "backup": str(bak) if bak else None,
        "exists": True,
        "path": str(serena_path),
        "headless_ok": True,
        "previous_value": info["current_value"],
        "current_value": "false",
    }


def plan_mcp_servers(existing_servers: dict[str, Any], mode: str, with_serena: bool) -> dict[str, Any]:
    planned: dict[str, Any] = {}
    if mode == "lean":
        for name in LEAN_SERVERS:
            planned[name] = existing_servers.get(name, BUILTIN_SERVER_DEFS[name])
    else:
        for name in XHIGH_CORE_SERVERS:
            planned[name] = existing_servers.get(name, BUILTIN_SERVER_DEFS[name])
        if with_serena or "serena" in existing_servers:
            planned["serena"] = existing_servers.get("serena", BUILTIN_SERVER_DEFS["serena"])
        # Keep any non-studio custom servers added by the user untouched in xhigh mode
        for k, v in existing_servers.items():
            if k not in planned:
                planned[k] = v
    return planned


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Symlink-safe MCP & Serena headless configurator for antigravity-xhigh-skills v4.0."
    )
    parser.add_argument("--mode", choices=["lean", "xhigh"], default="lean", help="Target profile mode: lean (2 MCPs) | xhigh (full).")
    parser.add_argument("--config", default=str(DEFAULT_MCP_CONFIG), help="MCP config JSON path (default: ~/.gemini/antigravity/mcp_config.json).")
    parser.add_argument("--serena-config", default=str(DEFAULT_SERENA_CONFIG), help="Serena YAML config path (default: ~/.serena/serena_config.yml).")
    parser.add_argument("--with-serena", action="store_true", help="Include headless serena MCP when configuring xhigh mode.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes cleanly without writing files or backups.")
    parser.add_argument("--check", action="store_true", help="Read-only health check against --mode and Serena headless setting.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON report.")
    args = parser.parse_args()

    cfg_link, is_sym, cfg_resolved = resolve_symlink_target(pathlib.Path(args.config))
    serena_path = pathlib.Path(args.serena_config).expanduser()

    existing_doc: dict[str, Any] = {}
    if cfg_resolved.is_file():
        raw = cfg_resolved.read_text(encoding="utf-8").strip()
        if raw:
            try:
                existing_doc = json.loads(raw)
            except json.JSONDecodeError as exc:
                print(f"[FAIL] Invalid JSON in {cfg_resolved}: {exc}", file=sys.stderr)
                return 1

    existing_servers = dict(existing_doc.get("mcpServers", {}))
    existing_keys = sorted(existing_servers.keys())

    if args.check:
        serena_configured = "serena" in existing_servers
        serena_info = inspect_serena_headless(serena_path)
        expected = set(LEAN_SERVERS) if args.mode == "lean" else set(XHIGH_CORE_SERVERS)
        if args.mode == "lean":
            mode_ok = set(existing_keys) == set(LEAN_SERVERS)
        else:
            mode_ok = expected.issubset(set(existing_keys))
        serena_ok = (not serena_configured) or serena_info["headless_ok"]
        ok = bool(cfg_resolved.is_file() and mode_ok and serena_ok)
        report = {
            "ok": ok,
            "action": "check",
            "mode": args.mode,
            "config_path": str(cfg_link),
            "is_symlink": is_sym,
            "resolved_path": str(cfg_resolved),
            "active_servers": existing_keys,
            "mode_compliant": mode_ok,
            "serena_configured": serena_configured,
            "serena_check": serena_info,
        }
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(f"[{'PASS' if ok else 'WARN'}] mcp_doctor --check (mode={args.mode})")
            print(f"  Config: {cfg_link} (symlink={is_sym}, target={cfg_resolved})")
            print(f"  Active MCPs ({len(existing_keys)}): {', '.join(existing_keys) or '(none)'} | compliant={mode_ok}")
            print(f"  Serena configured={serena_configured} | headless_ok={serena_info['headless_ok']} (web_dashboard_open_on_launch={serena_info['current_value']})")
        return 0 if ok else 1

    planned_servers = plan_mcp_servers(existing_servers, args.mode, args.with_serena)
    planned_keys = sorted(planned_servers.keys())
    serena_configured = "serena" in planned_servers

    bak_path = make_timestamped_backup(cfg_resolved, dry_run=args.dry_run)
    new_doc = dict(existing_doc)
    new_doc["mcpServers"] = planned_servers
    if not args.dry_run:
        atomic_write_preserving_target(cfg_resolved, json.dumps(new_doc, indent=2) + "\n")

    serena_result: dict[str, Any] = {"checked": False, "headless_ok": True, "changed": False}
    if serena_configured:
        serena_result = {"checked": True, **apply_serena_headless(serena_path, dry_run=args.dry_run)}
    else:
        serena_probe = inspect_serena_headless(serena_path)
        serena_result = {
            "checked": True,
            "serena_in_mcp": False,
            "changed": False,
            **serena_probe,
        }

    report = {
        "ok": True,
        "action": "dry-run" if args.dry_run else "apply",
        "mode": args.mode,
        "config_path": str(cfg_link),
        "is_symlink": is_sym,
        "resolved_path": str(cfg_resolved),
        "symlink_preserved": is_sym,
        "backup_path": str(bak_path) if bak_path else None,
        "previous_servers": existing_keys,
        "planned_servers": planned_keys,
        "serena": serena_result,
    }
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        prefix = "[DRY-RUN]" if args.dry_run else "[PASS]"
        print(f"{prefix} mcp_doctor (mode={args.mode})")
        print(f"  Target: {cfg_link} (symlink={is_sym}, resolved={cfg_resolved})")
        if bak_path:
            print(f"  Backup: {bak_path}{' (would create)' if args.dry_run else ''}")
        print(f"  Previous MCPs: {', '.join(existing_keys) or '(none)'}")
        print(f"  Active MCPs:   {', '.join(planned_keys)}")
        if serena_configured:
            print(f"  Serena headless: changed={serena_result['changed']} (web_dashboard_open_on_launch=false)")
        elif serena_result.get("exists"):
            print(
                f"  Serena note: serena not active in {args.mode} mcpServers "
                f"(serena_config.yml web_dashboard_open_on_launch={serena_result.get('current_value')})"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
