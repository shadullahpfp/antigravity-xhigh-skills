#!/usr/bin/env python3
"""Preflight environment check for opus-xhigh-architect skill.

Validates required binaries, optional dependencies, and workspace readiness.
Outputs JSON status report when --json is supplied.
"""
import argparse
import json
import shutil
import subprocess
import sys
import os

REQUIRED_BINARIES = ["git", "python3", "node", "npm"]
OPTIONAL_BINARIES = {
    "ffmpeg": ["ffmpeg", "--version"],
    "ffprobe": ["ffprobe", "--version"],
    "gh": ["gh", "--version"],
}


def check_binary(name):
    return bool(shutil.which(name))


def run_cmd(cmd):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return result.returncode == 0, (result.stdout.strip() or result.stderr.strip())
    except Exception as e:
        return False, str(e)


def main():
    parser = argparse.ArgumentParser(description="Preflight environment check")
    parser.add_argument("--json", action="store_true", help="output JSON report")
    args = parser.parse_args()

    report = {"core": {}, "optional": {}, "antigravity": {}}

    for bin_name in REQUIRED_BINARIES:
        report["core"][bin_name] = check_binary(bin_name)

    for name, cmd in OPTIONAL_BINARIES.items():
        ok, out = run_cmd(" ".join(cmd))
        report["optional"][name] = ok

    ag_path = os.path.expanduser("~/.gemini")
    report["antigravity"]["gemini_dir_exists"] = os.path.isdir(ag_path)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for category, items in report.items():
            print(f"{category}:")
            for key, value in items.items():
                print(f"  {key}: {'OK' if value else 'MISSING'}")


if __name__ == "__main__":
    main()