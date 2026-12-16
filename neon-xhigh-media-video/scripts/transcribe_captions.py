#!/usr/bin/env python3
"""Offline transcription via faster-whisper.

Outputs word-level JSON and a styled .ass safe-zone subtitle file.
Graceful fallback to bootstrap.sh --media hint if faster-whisper is missing.
Usage: python3 transcribe_captions.py <audio_or_video> --out <dir>
"""
import argparse, json, pathlib, shutil, sys

def main():
    ap = argparse.ArgumentParser(description='Transcribe media to JSON + .ass')
    ap.add_argument('file')
    ap.add_argument('--out', default='.')
    args = ap.parse_args()
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print('faster-whisper not installed — run scripts/bootstrap.sh --media')
        sys.exit(1)
    model = WhisperModel('base', device='cpu', compute_type='int8')
    segments, info = model.transcribe(str(args.file), word_timestamps=True)
    out_dir = pathlib.Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    words = []
    for segment in segments:
        for w in (segment.words or []):
            words.append({'word': w.word, 'start': w.start, 'end': w.end})
    json_path = out_dir / 'transcript.json'
    json_path.write_text(json.dumps({'language': info.language, 'duration': info.duration, 'words': words}, indent=2))
    # Build .ass safe-zone subtitles
    ass_path = out_dir / 'captions.ass'
    lines = [
        '[Script Info]',
        'Title: xhigh-captions',
        'ScriptType: v4.00+',
        '',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
        'Style: Default,Arial,28,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,2,0,2,50,50,50,1',
        '',
        '[Events]',
        'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
    ]
    for w in words:
        start = format_ts(w['start'])
        end = format_ts(w['end'])
        lines.append(f'Dialogue: 0,{start},{end},Default,,0,0,0,,{w["word"]}')
    ass_path.write_text('\n'.join(lines) + '\n')
    print(f'Wrote {json_path} and {ass_path}')
    sys.exit(0)

def format_ts(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int((seconds - int(seconds)) * 100)
    return f'{h:01d}:{m:02d}:{s:02d}.{cs:02d}'

if __name__ == '__main__':
    main()
