import json
import subprocess
import sys

def probe_media(file_path):
    cmd = [
        'ffprobe', '-v', 'quiet', '-print_format', 'json',
        '-show_format', '-show_streams', file_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        return {"error": "ffprobe failed"}
    
    data = json.loads(result.stdout)
    video_stream = next((s for s in data['streams'] if s['codec_type'] == 'video'), None)
    audio_stream = next((s for s in data['streams'] if s['codec_type'] == 'audio'), None)
    
    return {
        "resolution": f"{video_stream.get('width')}x{video_stream.get('height')}" if video_stream else None,
        "fps": video_stream.get('r_frame_rate') if video_stream else None,
        "codec": video_stream.get('codec_name') if video_stream else None,
        "pix_fmt": video_stream.get('pix_fmt') if video_stream else None,
        "duration": data['format'].get('duration'),
        "has_audio": audio_stream is not None
    }

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python probe_media.py <file>")
        sys.exit(1)
    print(json.dumps(probe_media(sys.argv[1]), indent=2))
