#!/usr/bin/env python3
"""Render a 4x3 contact sheet PNG from a video and run volumedetect.

Usage: python3 make_qa_sheet.py <input.mp4> [--out contact.png]
"""
import argparse, pathlib, shlex, shutil, subprocess, sys

def run(cmd):
    try:
        result = subprocess.run(shlex.split(cmd), capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f'Command failed: {cmd}\n{e.stderr}')
        sys.exit(1)

def contact_sheet(input_file, out_png):
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        print('ffmpeg not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    # tile=4x3 frames sampled evenly, output single PNG
    cmd = (f'ffmpeg -y -i {input_file} -vf "select=not(mod(n\\,30)),scale=320:-2,tile=4x3" -frames:v 1 {out_png}')
    run(cmd)
    print(f'Wrote {out_png}')

def volumedetect(input_file):
    ffprobe = shutil.which('ffprobe')
    if not ffprobe:
        print('ffprobe not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    cmd = (f'ffmpeg -i {input_file} -af volumedetect -f null - 2>&1 | grep -E "mean_volume|max_volume"')
    try:
        out = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        print(out.stdout.strip() or out.stderr.strip())
    except Exception as e:
        print(f'volumedetect failed: {e}')
        sys.exit(1)

def main():
    ap = argparse.ArgumentParser(description='Make contact sheet + volume QA')
    ap.add_argument('input')
    ap.add_argument('--out', default='contact.png')
    args = ap.parse_args()
    contact_sheet(args.input, args.out)
    volumedetect(args.input)
    sys.exit(0)

if __name__ == '__main__':
    main()
