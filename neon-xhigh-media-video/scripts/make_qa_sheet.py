#!/usr/bin/env python3
"""Render a 4x3 contact sheet PNG from a video and run volumedetect.
Fails with non-zero exit if mean_volume <= -70 dB (pure silence).

Usage: python3 make_qa_sheet.py <input.mp4> [--out contact.png] [--silence-threshold -70]
"""
import argparse, pathlib, shlex, shutil, subprocess, sys, re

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

def volumedetect(input_file, silence_threshold_db=-70):
    ffprobe = shutil.which('ffprobe')
    if not ffprobe:
        print('ffprobe not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    
    # Run volumedetect and parse mean_volume
    cmd = f'ffmpeg -i {input_file} -af volumedetect -f null - 2>&1'
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60)
        output = result.stdout + result.stderr
        print(output.strip())
        
        # Parse mean_volume from output
        match = re.search(r'mean_volume:\s*(-?\d+\.?\d*)\s*dB', output)
        if not match:
            print('WARNING: Could not parse mean_volume from volumedetect output')
            return
        
        mean_volume = float(match.group(1))
        print(f'Mean volume: {mean_volume} dB')
        
        if mean_volume <= silence_threshold_db:
            print(f'FAIL: Audio too quiet (mean_volume={mean_volume} dB <= {silence_threshold_db} dB threshold)')
            sys.exit(1)
        else:
            print(f'PASS: Audio level OK (mean_volume={mean_volume} dB > {silence_threshold_db} dB)')
            
    except Exception as e:
        print(f'volumedetect failed: {e}')
        sys.exit(1)

def main():
    ap = argparse.ArgumentParser(description='Make contact sheet + volume QA')
    ap.add_argument('input')
    ap.add_argument('--out', default='contact.png')
    ap.add_argument('--silence-threshold', type=float, default=-70.0,
                    help='Fail if mean_volume <= this dB (default: -70)')
    args = ap.parse_args()
    contact_sheet(args.input, args.out)
    volumedetect(args.input, args.silence_threshold)
    sys.exit(0)

if __name__ == '__main__':
    main()