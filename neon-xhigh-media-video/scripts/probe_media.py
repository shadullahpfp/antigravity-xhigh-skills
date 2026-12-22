#!/usr/bin/env python3
"""Dual-stream media analyzer using ffprobe (neon-xhigh-media-video v3).

Always probes BOTH video and audio streams (never -select_streams v:0 only).
Reports dimensions, aspect ratio, FPS, VFR detection, codec, pix_fmt, duration,
audio codec/sample_rate/channels, bitrate, rotation, and broadcast guardrails.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import shutil
import subprocess
import sys
from typing import Any


def parse_rate(rate_str: str | None) -> float:
    if not rate_str or rate_str in ("0/0", "N/A"):
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        try:
            d = float(den)
            return float(num) / d if d != 0 else 0.0
        except ValueError:
            return 0.0
    try:
        return float(rate_str)
    except ValueError:
        return 0.0


def extract_rotation(stream: dict[str, Any]) -> int:
    tags = stream.get("tags", {}) or {}
    if "rotate" in tags:
        try:
            return int(float(tags["rotate"])) % 360
        except ValueError:
            pass
    for sd in stream.get("side_data_list", []) or []:
        if "rotation" in sd:
            try:
                return int(round(float(sd["rotation"]))) % 360
            except ValueError:
                pass
    return 0


def probe_file(media_path: pathlib.Path, allow_sd: bool = False) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("ffprobe not found. Install FFmpeg: brew install ffmpeg")

    cmd = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {media_path}: {res.stderr.strip()}")

    raw = json.loads(res.stdout or "{}")
    streams = raw.get("streams", []) or []
    fmt = raw.get("format", {}) or {}

    video_streams = [s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition", {}).get("attached_pic"))]
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]

    duration = float(fmt.get("duration") or 0.0)
    bit_rate = int(fmt.get("bit_rate") or 0) if fmt.get("bit_rate") else 0

    width = height = 0
    r_fps = avg_fps = 0.0
    is_vfr = False
    video_codec = pix_fmt = None
    rotation = 0
    aspect_ratio = None

    normalized_video = []
    for vs in video_streams:
        w = int(vs.get("width") or 0)
        h = int(vs.get("height") or 0)
        rot = extract_rotation(vs)
        rf = parse_rate(vs.get("r_frame_rate"))
        af = parse_rate(vs.get("avg_frame_rate"))
        vfr = bool(rf > 0 and af > 0 and abs(rf - af) > 0.5)
        normalized_video.append(
            {
                "index": vs.get("index"),
                "codec": vs.get("codec_name"),
                "width": w,
                "height": h,
                "pix_fmt": vs.get("pix_fmt"),
                "r_fps": round(rf, 3),
                "avg_fps": round(af, 3),
                "is_vfr": vfr,
                "rotation": rot,
                "bit_rate_kbps": round(int(vs.get("bit_rate") or 0) / 1000, 1) if vs.get("bit_rate") else None,
            }
        )

    if normalized_video:
        primary_v = normalized_video[0]
        width = primary_v["width"]
        height = primary_v["height"]
        rotation = primary_v["rotation"]
        r_fps = primary_v["r_fps"]
        avg_fps = primary_v["avg_fps"]
        is_vfr = primary_v["is_vfr"]
        video_codec = primary_v["codec"]
        pix_fmt = primary_v["pix_fmt"]
        if width > 0 and height > 0:
            disp_w, disp_h = (height, width) if rotation in (90, 270) else (width, height)
            g = math.gcd(disp_w, disp_h)
            aspect_ratio = f"{disp_w // g}:{disp_h // g}"

    normalized_audio = []
    for aus in audio_streams:
        normalized_audio.append(
            {
                "index": aus.get("index"),
                "codec": aus.get("codec_name"),
                "sample_rate": int(aus.get("sample_rate") or 0),
                "channels": int(aus.get("channels") or 0),
                "channel_layout": aus.get("channel_layout"),
                "bit_rate_kbps": round(int(aus.get("bit_rate") or 0) / 1000, 1) if aus.get("bit_rate") else None,
            }
        )

    audio_codec = normalized_audio[0]["codec"] if normalized_audio else None
    sample_rate = normalized_audio[0]["sample_rate"] if normalized_audio else 0
    channels = normalized_audio[0]["channels"] if normalized_audio else 0

    warnings: list[str] = []
    if not normalized_video:
        warnings.append("No video stream detected.")
    else:
        if pix_fmt and pix_fmt != "yuv420p":
            warnings.append(f"Non-universal pix_fmt '{pix_fmt}' (target yuv420p for social/QuickTime playback).")
        if is_vfr:
            warnings.append(f"Variable frame rate (VFR) detected (r_fps={r_fps}, avg_fps={avg_fps}); conform to CFR 30fps.")
        if not allow_sd and min(width, height) < 720:
            warnings.append(f"SD resolution guardrail: {width}x{height} (< 720p short edge). Pass --allow-sd to suppress.")
    if not normalized_audio:
        warnings.append("No audio stream detected.")

    return {
        "file": str(media_path),
        "format": fmt.get("format_name"),
        "duration": round(duration, 3),
        "size_bytes": media_path.stat().st_size,
        "bitrate_kbps": round(bit_rate / 1000, 1) if bit_rate else None,
        "has_video": bool(normalized_video),
        "has_audio": bool(normalized_audio),
        "width": width,
        "height": height,
        "aspect_ratio": aspect_ratio,
        "fps": r_fps,
        "avg_fps": avg_fps,
        "is_vfr": is_vfr,
        "video_codec": video_codec,
        "pix_fmt": pix_fmt,
        "rotation": rotation,
        "audio_codec": audio_codec,
        "sample_rate": sample_rate,
        "channels": channels,
        "warnings": warnings,
        "video": normalized_video,
        "audio": normalized_audio,
    }


def print_human(info: dict[str, Any]) -> None:
    print(f"Media Probe: {info['file']}")
    print(f"  Duration     : {info['duration']:.3f}s  ({info['size_bytes'] / 1024:.1f} KB, {info['bitrate_kbps'] or 0} kbps)")
    if info["has_video"]:
        print(
            f"  Video        : {info['width']}x{info['height']} ({info['aspect_ratio']}) "
            f"@ {info['fps']} fps (avg {info['avg_fps']}, VFR={info['is_vfr']}) | "
            f"{info['video_codec']} / {info['pix_fmt']} | rot={info['rotation']}°"
        )
    else:
        print("  Video        : NONE")
    if info["has_audio"]:
        print(f"  Audio        : {info['audio_codec']} | {info['sample_rate']} Hz | {info['channels']} ch")
    else:
        print("  Audio        : NONE")
    if info["warnings"]:
        print("  Warnings:")
        for w in info["warnings"]:
            print(f"    [WARN] {w}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analyze BOTH video and audio streams of a media file via ffprobe."
    )
    parser.add_argument("input", help="Path to video/audio file.")
    parser.add_argument("--json", action="store_true", help="Output structured JSON.")
    parser.add_argument("--allow-sd", action="store_true", help="Suppress SD (< 720p) guardrail warning.")
    args = parser.parse_args()

    media = pathlib.Path(args.input).expanduser().resolve()
    if not media.is_file():
        print(f"ERROR: Media file not found: {media}", file=sys.stderr)
        return 1

    try:
        info = probe_file(media, allow_sd=args.allow_sd)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(info, indent=2))
    else:
        print_human(info)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
