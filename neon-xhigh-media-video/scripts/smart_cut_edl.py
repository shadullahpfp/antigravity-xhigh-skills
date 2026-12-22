#!/usr/bin/env python3
"""Smart silence-cut Edit Decision List (EDL) builder (neon-xhigh-media-video v3).

Analyzes raw footage with FFmpeg silencedetect (plus optional words.json and
PySceneDetect boundaries) and emits a human-editable edl.json with:
  - Keep segments (dead air removed, syllable safety padding applied)
  - Alternating punch-in zooms (1.0x <-> 1.08x) every 3-5 seconds for pacing
  - Optional B-roll, logo overlay coordinates, and background music ducking spec
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Any


def get_duration(media_path: pathlib.Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found. Install FFmpeg first.")
    res = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(media_path)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    if res.returncode != 0 or not res.stdout.strip():
        raise RuntimeError(f"Could not read duration for {media_path}: {res.stderr.strip()}")
    return float(res.stdout.strip())


def detect_silences(media_path: pathlib.Path, silence_db: float, min_silence: float, total_duration: float) -> list[tuple[float, float]]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found. Install FFmpeg first.")
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-i",
        str(media_path),
        "-af",
        f"silencedetect=noise={silence_db}dB:d={min_silence}",
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    log = res.stderr or ""

    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", log)]

    silences: list[tuple[float, float]] = []
    for idx, st in enumerate(starts):
        en = ends[idx] if idx < len(ends) else total_duration
        if en > st:
            silences.append((max(0.0, st), min(total_duration, en)))
    return silences


def build_keep_segments(
    silences: list[tuple[float, float]],
    total_duration: float,
    pad: float,
    min_keep: float = 0.2,
) -> list[tuple[float, float]]:
    raw_keeps: list[tuple[float, float]] = []
    cursor = 0.0
    for s_start, s_end in silences:
        if s_start > cursor:
            raw_keeps.append((cursor, s_start))
        cursor = max(cursor, s_end)
    if cursor < total_duration:
        raw_keeps.append((cursor, total_duration))

    if not silences:
        return [(0.0, round(total_duration, 3))]

    # Apply syllable safety padding and merge overlaps
    padded: list[tuple[float, float]] = []
    for st, en in raw_keeps:
        p_st = max(0.0, st - pad)
        p_en = min(total_duration, en + pad)
        if p_en - p_st < min_keep:
            continue
        if padded and p_st <= padded[-1][1] + 0.02:
            padded[-1] = (padded[-1][0], max(padded[-1][1], p_en))
        else:
            padded.append((p_st, p_en))

    if not padded:
        return [(0.0, round(total_duration, 3))]
    return [(round(st, 3), round(en, 3)) for st, en in padded]


def split_for_pacing_zoom(
    keeps: list[tuple[float, float]],
    zoom_interval: float,
    zoom_factor: float,
) -> list[dict[str, Any]]:
    segments: list[dict[str, Any]] = []
    seg_id = 1
    zoom_toggle = False
    for st, en in keeps:
        dur = en - st
        if zoom_interval > 0 and dur > zoom_interval * 1.4:
            cur = st
            while cur < en - 0.15:
                nxt = min(en, cur + zoom_interval)
                if en - nxt < 0.8:
                    nxt = en
                segments.append(
                    {
                        "id": seg_id,
                        "in": round(cur, 3),
                        "out": round(nxt, 3),
                        "zoom": round(zoom_factor if zoom_toggle else 1.0, 3),
                        "label": "punch-in" if zoom_toggle else "wide",
                    }
                )
                seg_id += 1
                zoom_toggle = not zoom_toggle
                cur = nxt
        else:
            segments.append(
                {
                    "id": seg_id,
                    "in": round(st, 3),
                    "out": round(en, 3),
                    "zoom": round(zoom_factor if zoom_toggle else 1.0, 3),
                    "label": "punch-in" if zoom_toggle else "wide",
                }
            )
            seg_id += 1
            zoom_toggle = not zoom_toggle
    return segments


def maybe_detect_scenes(media_path: pathlib.Path) -> list[float]:
    try:
        from scenedetect import ContentDetector, detect  # type: ignore[import-not-found]
    except ImportError:
        return []
    try:
        scene_list = detect(str(media_path), ContentDetector(threshold=27.0))
        return [round(float(start.get_seconds()), 3) for start, _ in scene_list]
    except Exception:
        return []


def annotate_words(segments: list[dict[str, Any]], words_path: pathlib.Path) -> None:
    payload = json.loads(words_path.read_text(encoding="utf-8"))
    words = payload.get("words", payload) if isinstance(payload, dict) else payload
    for seg in segments:
        matched = [
            str(w.get("word", "")).strip()
            for w in words
            if float(w.get("start", -1)) >= seg["in"] - 0.05 and float(w.get("end", 0)) <= seg["out"] + 0.05
        ]
        if matched:
            seg["transcript"] = " ".join(matched)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build an editable edl.json with dead-air silence cuts and alternating punch-in zooms."
    )
    parser.add_argument("input", help="Source raw video path.")
    parser.add_argument("--out", required=True, help="Output edl.json path.")
    parser.add_argument("--silence-db", type=float, default=-32.0, help="Silence threshold in dB (default: -32).")
    parser.add_argument("--min-silence", type=float, default=0.45, help="Minimum silence gap in seconds to cut (default: 0.45).")
    parser.add_argument("--pad", type=float, default=0.08, help="Syllable safety padding in seconds (default: 0.08).")
    parser.add_argument("--zoom-interval", type=float, default=4.0, help="Seconds between zoom alternation (default: 4.0).")
    parser.add_argument("--zoom-factor", type=float, default=1.08, help="Subtle punch-in zoom scale (default: 1.08).")
    parser.add_argument("--aspect", choices=["9:16", "16:9", "source"], default="9:16", help="Target aspect preset.")
    parser.add_argument("--words", default=None, help="Optional words.json to annotate segment transcripts.")
    parser.add_argument("--scenedetect", action="store_true", help="Attach PySceneDetect cut points if installed.")
    parser.add_argument("--music", default=None, help="Optional background music audio path.")
    parser.add_argument("--music-db", type=float, default=-20.0, help="Background music bed gain in dB (default: -20).")
    parser.add_argument("--logo", default=None, help="Optional corner logo PNG path.")
    parser.add_argument("--logo-pos", choices=["top-right", "top-left", "bottom-right", "bottom-left"], default="top-right")
    args = parser.parse_args()

    media_path = pathlib.Path(args.input).expanduser().resolve()
    if not media_path.is_file():
        print(f"ERROR: Input video not found: {media_path}", file=sys.stderr)
        return 1

    try:
        total_dur = get_duration(media_path)
        silences = detect_silences(media_path, args.silence_db, args.min_silence, total_dur)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    keeps = build_keep_segments(silences, total_dur, pad=max(0.0, args.pad))
    segments = split_for_pacing_zoom(keeps, args.zoom_interval, args.zoom_factor)

    if args.words:
        wp = pathlib.Path(args.words).expanduser().resolve()
        if wp.is_file():
            annotate_words(segments, wp)

    kept_dur = round(sum(s["out"] - s["in"] for s in segments), 3)
    cut_dur = round(max(0.0, total_dur - kept_dur), 3)
    scene_cuts = maybe_detect_scenes(media_path) if args.scenedetect else []

    edl = {
        "version": "3.0",
        "source": str(media_path),
        "source_duration_s": round(total_dur, 3),
        "kept_duration_s": kept_dur,
        "removed_silence_s": cut_dur,
        "silence_params": {
            "silence_db": args.silence_db,
            "min_silence_s": args.min_silence,
            "pad_s": args.pad,
        },
        "scene_boundaries_s": scene_cuts,
        "segments": segments,
        "broll": [],
        "logo": {"path": args.logo, "position": args.logo_pos, "scale_width_pct": 10} if args.logo else None,
        "music": {"path": args.music, "gain_db": args.music_db, "ducking": True} if args.music else None,
        "output": {
            "aspect": args.aspect,
            "resolution": "1080x1920" if args.aspect == "9:16" else ("1920x1080" if args.aspect == "16:9" else "source"),
            "codec": "libx264",
            "crf": 17,
            "preset": "medium",
            "pix_fmt": "yuv420p",
            "fps": 30,
            "audio_codec": "aac",
            "audio_bitrate": "192k",
            "loudnorm": "I=-14:TP=-1.5:LRA=11",
            "faststart": True,
        },
    }

    out_path = pathlib.Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(edl, indent=2) + "\n", encoding="utf-8")
    print(
        f"[PASS] Wrote {out_path}: {len(segments)} keep segments "
        f"(raw={total_dur:.2f}s -> kept={kept_dur:.2f}s, cut={cut_dur:.2f}s dead air)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
