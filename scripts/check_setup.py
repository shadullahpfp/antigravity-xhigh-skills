#!/usr/bin/env python3
"""Environment and plugin/MCP doctor.
Checks for required binaries and optional dependencies.
Outputs JSON status report.
"""
import argparse, json, shutil, subprocess, sys, os

def check_binary(name):
    path = shutil.which(name)
    return bool(path)

def run_cmd(cmd):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return result.returncode == 0, result.stdout.strip() or result.stderr.strip()
    except Exception as e:
        return False, str(e)

def main():
    parser = argparse.ArgumentParser(description='Check environment setup')
    parser.add_argument('--json', action='store_true', help='output JSON')
    args = parser.parse_args()
    binaries = ['git', 'python3', 'node', 'npm', 'ffmpeg', 'ffprobe']
    optional = {
        'playwright': ['playwright', '--version'],
        'faster-whisper': ['python3', '-c', "import faster_whisper"],
        'auto-editor': ['auto-editor', '--help'],
        'gh': ['gh', '--version']
    }
    report = {'core': {}, 'optional': {}, 'antigravity': {}}
    for bin in binaries:
        report['core'][bin] = check_binary(bin)
    for name, cmd in optional.items():
        ok, out = run_cmd(' '.join(cmd))
        report['optional'][name] = ok
    # Antigravity / workspace MCP plugin config detection (placeholder)
    ag_path = os.path.expanduser('~/.gemini')
    report['antigravity']['gemini_dir_exists'] = os.path.isdir(ag_path)
    # Output
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for cat, items in report.items():
            print(f"{cat}:")
            for k, v in items.items():
                print(f"  {k}: {'OK' if v else 'MISSING'}")

if __name__ == '__main__':
    main()
