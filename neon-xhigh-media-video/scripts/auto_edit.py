#!/usr/bin/env python3
"""Auto-edit video: EDL-driven cuts or auto silence-trimming, EBU R128 loudnorm,
outputs H.264 libx264 crf 17 yuv420p AAC 192k +faststart.
Usage: python3 auto_edit.py <input> --out <output.mp4> [--edl edl.json] [--resolution 1080x1920|1920x1080]
"""
import argparse, json, pathlib, shlex, shutil, subprocess, sys, re

def run(cmd):
    try:
        result = subprocess.run(shlex.split(cmd), capture_output=True, text=True, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f'Command failed: {cmd}\n{e.stderr}')
        sys.exit(1)

def probe_streams(input_file):
    """Get video/audio stream info via ffprobe."""
    ffprobe = shutil.which('ffprobe')
    if not ffprobe:
        print('ffprobe not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    cmd = (f'ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,codec_name,pix_fmt '
           f'-show_entries stream=codec_type,index -of json {input_file}')
    try:
        result = subprocess.run(shlex.split(cmd), capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        streams = data.get('streams', [])
        video = [s for s in streams if s.get('codec_type') == 'video'][0]
        has_audio = any(s.get('codec_type') == 'audio' for s in streams)
        return video, has_audio
    except Exception as e:
        print(f'ffprobe failed: {e}')
        sys.exit(1)

def detect_silence(input_file, noise_db=-30, min_duration=0.5):
    """Run ffmpeg silencedetect and return list of (start, end) non-silent segments."""
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        print('ffmpeg not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    cmd = f'ffmpeg -i {input_file} -af silencedetect=noise={noise_db}dB:d={min_duration} -f null -'
    result = subprocess.run(shlex.split(cmd), capture_output=True, text=True)
    output = result.stderr
    
    # Parse silencedetect output
    silence_starts = [float(m) for m in re.findall(r'silence_start: (\d+\.?\d*)', output)]
    silence_ends = [float(m) for m in re.findall(r'silence_end: (\d+\.?\d*)', output)]
    
    # Get total duration
    dur_cmd = f'ffprobe -v error -show_entries format=duration -of csv=p=0 {input_file}'
    dur_result = subprocess.run(shlex.split(dur_cmd), capture_output=True, text=True)
    total_duration = float(dur_result.stdout.strip() or 0)
    
    # Build non-silent segments
    segments = []
    prev_end = 0.0
    for s_start, s_end in zip(silence_starts, silence_ends):
        if s_start > prev_end:
            segments.append((prev_end, s_start))
        prev_end = s_end
    if prev_end < total_duration:
        segments.append((prev_end, total_duration))
    
    # If no silence detected, return full duration
    if not segments:
        segments = [(0.0, total_duration)]
    
    return segments

def build_edl_filter(segments):
    """Build FFmpeg filter_complex for concatenating segments."""
    if not segments:
        return ''
    filter_parts = []
    for i, (start, end) in enumerate(segments):
        filter_parts.append(f"[0:v]trim=start={start}:end={end},setpts=PTS-STARTPTS[v{i}];")
        filter_parts.append(f"[0:a]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[a{i}];")
    # Concat
    n = len(segments)
    v_concat = ''.join(f'[v{i}]' for i in range(n))
    a_concat = ''.join(f'[a{i}]' for i in range(n))
    filter_parts.append(f"{v_concat}concat=n={n}:v=1:a=0[outv];")
    filter_parts.append(f"{a_concat}concat=n={n}:v=0:a=1[outa]")
    return ''.join(filter_parts)

def auto_trim_silence(input_file, output_file):
    """Trim silence and write to output_file."""
    segments = detect_silence(input_file)
    if len(segments) == 1 and segments[0][0] == 0.0:
        # No silence detected, just copy
        shutil.copy(input_file, output_file)
        return
    
    filter_complex = build_edl_filter(segments)
    cmd = f'ffmpeg -y -i {input_file} -filter_complex "{filter_complex}" -map "[outv]" -map "[outa]" -c:v libx264 -crf 17 -pix_fmt yuv420p -c:a aac -b:a 192k {output_file}'
    run(cmd)

def parse_edl(edl_path):
    """Parse EDL JSON and return list of segments with optional motion overlay hooks."""
    with open(edl_path) as f:
        data = json.load(f)
    segments = []
    for entry in data.get('edl', []):
        seg = {
            'in': float(entry.get('in', 0)),
            'out': float(entry.get('out', 0)),
            'loudnorm': entry.get('loudnorm', True),
            'motion_overlay': entry.get('motion_overlay')
        }
        if seg['out'] > seg['in']:
            segments.append(seg)
    return segments

def edit_with_edl(input_file, output_file, edl_segments, resolution):
    """Apply EDL cuts with optional per-segment processing."""
    w, h = resolution.split('x')
    
    # Build filter for each segment
    filter_parts = []
    for i, seg in enumerate(edl_segments):
        filter_parts.append(f"[0:v]trim=start={seg['in']}:end={seg['out']},setpts=PTS-STARTPTS[v{i}];")
        filter_parts.append(f"[0:a]atrim=start={seg['in']}:end={seg['out']},asetpts=PTS-STARTPTS[a{i}];")
    
    n = len(edl_segments)
    v_concat = ''.join(f'[v{i}]' for i in range(n))
    a_concat = ''.join(f'[a{i}]' for i in range(n))
    filter_parts.append(f"{v_concat}concat=n={n}:v=1:a=0[vconcat];")
    filter_parts.append(f"{a_concat}concat=n={n}:v=0:a=1[aconcat];")
    
    # Scale/pad after concat
    filter_parts.append(f"[vconcat]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2[vscaled]")
    filter_str = ''.join(filter_parts)
    
    # Two-pass loudnorm
    pass1 = pathlib.Path(output_file).with_suffix('.pass1.mp4')
    cmd1 = f'ffmpeg -y -i {input_file} -filter_complex "{filter_str}" -map "[vscaled]" -map "[aconcat]" -c:v libx264 -crf 17 -pix_fmt yuv420p -preset fast -an -f mp4 -movflags +faststart {pass1}'
    run(cmd1)
    
    cmd2 = (f'ffmpeg -y -i {pass1} -i {input_file} -map 0:v:0 -map 0:a:0? '
            f'-c:v copy -c:a aac -b:a 192k -af loudnorm=I=-14:TP=-1.5:LRA=11 -movflags +faststart {output_file}')
    run(cmd2)
    pass1.unlink(missing_ok=True)

def edit(input_file, out_file, edl_path=None, resolution='1080x1920'):
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        print('ffmpeg not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    
    # Validate resolution
    valid_resolutions = ['1080x1920', '1920x1080']
    if resolution not in valid_resolutions:
        print(f'Invalid resolution: {resolution}. Must be one of: {valid_resolutions}')
        sys.exit(1)
    
    if edl_path:
        print(f'Applying EDL: {edl_path}')
        segments = parse_edl(edl_path)
        if not segments:
            print('No valid segments in EDL')
            sys.exit(1)
        edit_with_edl(input_file, out_file, segments, resolution)
    else:
        print('Auto-trimming silence...')
        trimmed = pathlib.Path(input_file).with_suffix('.trimmed.mp4')
        auto_trim_silence(input_file, trimmed)
        
        # Two-pass loudnorm on trimmed
        w, h = resolution.split('x')
        pass1 = pathlib.Path(out_file).with_suffix('.pass1.mp4')
        cmd1 = (f'ffmpeg -y -i {trimmed} -vf "scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2" '
                f'-c:v libx264 -crf 17 -pix_fmt yuv420p -preset fast -an -f mp4 -movflags +faststart {pass1}')
        run(cmd1)
        
        cmd2 = (f'ffmpeg -y -i {pass1} -i {trimmed} -map 0:v:0 -map 1:a:0? -c:v copy -c:a aac -b:a 192k '
                f'-af loudnorm=I=-14:TP=-1.5:LRA=11 -movflags +faststart {out_file}')
        run(cmd2)
        pass1.unlink(missing_ok=True)
        trimmed.unlink(missing_ok=True)
    
    print(f'Wrote {out_file}')
    sys.exit(0)

def main():
    ap = argparse.ArgumentParser(description='Auto-edit video pipeline')
    ap.add_argument('input')
    ap.add_argument('--out', required=True)
    ap.add_argument('--edl', default=None)
    ap.add_argument('--resolution', default='1080x1920', choices=['1080x1920', '1920x1080'])
    args = ap.parse_args()
    edit(args.input, args.out, edl_path=args.edl, resolution=args.resolution)

if __name__ == '__main__':
    main()