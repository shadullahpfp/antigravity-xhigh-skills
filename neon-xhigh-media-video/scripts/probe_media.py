#!/usr/bin/env python3
"""Probe media files with ffprobe — clean JSON output.

Prints resolution, fps, codec, pix_fmt, duration, and audio stream presence.
Flags non-yuv420p pix_fmt and missing audio stream as warnings.
Usage: python3 probe_media.py <file> [--json]
"""
import argparse, json, pathlib, shlex, shutil, subprocess, sys

def probe(path):
    ffprobe = shutil.which('ffprobe')
    if not ffprobe:
        print('ffprobe not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    cmd = [
        ffprobe, '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,r_frame_rate,codec_name,pix_fmt',
        '-show_entries', 'format=duration',
        '-show_entries', 'stream=codec_type,index',
        '-of', 'json', str(path),
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as e:
        print(f'ffprobe failed: {e.stderr.strip()}')
        sys.exit(1)
    data = json.loads(result.stdout)
    streams = data.get('streams', [])
    video_streams = [s for s in streams if s.get('codec_type') == 'video']
    audio_streams = [s for s in streams if s.get('codec_type') == 'audio']
    format_info = data.get('format', {})
    report = {
        'file': str(path),
        'duration': format_info.get('duration'),
        'video': [],
        'audio_count': len(audio_streams),
    }
    warnings = []
    for s in video_streams:
        entry = {
            'width': s.get('width'),
            'height': s.get('height'),
            'fps': s.get('r_frame_rate'),
            'codec': s.get('codec_name'),
            'pix_fmt': s.get('pix_fmt'),
        }
        report['video'].append(entry)
        if entry['pix_fmt'] != 'yuv420p':
            warnings.append(f"pix_fmt is {entry['pix_fmt']}, expected yuv420p")
    if audio_streams:
        report['has_audio'] = True
    else:
        report['has_audio'] = False
        warnings.append('No audio stream detected')
    if warnings:
        report['warnings'] = warnings
    return report

def main():
    ap = argparse.ArgumentParser(description='Probe media file metadata')
    ap.add_argument('file')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    report = probe(pathlib.Path(args.file))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for k, v in report.items():
            print(f'{k}: {v}')
    if report.get('warnings'):
        sys.exit(1)
    sys.exit(0)

if __name__ == '__main__':
    main()
