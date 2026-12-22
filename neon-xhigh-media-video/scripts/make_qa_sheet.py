#!/usr/bin/env python3
"""Strict video & audio QA contact-sheet verifier (neon-xhigh-media-video v3).

Generates a timestamped 4x3 high-res QA contact sheet PNG AND validates:
  - ffprobe video & audio stream presence
  - duration > 0
  - universal pix_fmt == yuv420p
  - volumedetect: FAILS non-zero on silent audio (mean_volume <= -60 dB)
  - blackdetect: FAILS non-zero if > 35% of frames are solid black
  - contact sheet PNG exists and is > 20KB
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from probe_media import probe_file  # noqa: E402


def find_font_file() -> str | None:
    for cand in (
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ):
        if pathlib.Path(cand).is_file():
            return cand
    return None


def measure_audio_volume(media_path: pathlib.Path) -> tuple[float | None, float | None]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    res = subprocess.run(
        [ffmpeg, "-hide_banner", "-i", str(media_path), "-af", "volumedetect", "-vn", "-f", "null", "-"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    log = res.stderr or ""
    mean_m = re.search(r"mean_volume:\s*(-?[0-9.]+|-inf)\s*dB", log)
    max_m = re.search(r"max_volume:\s*(-?[0-9.]+|-inf)\s*dB", log)

    def parse_db(m: re.Match[str] | None) -> float | None:
        if not m:
            return None
        raw = m.group(1)
        if raw == "-inf":
            return -999.0
        return float(raw)

    return parse_db(mean_m), parse_db(max_m)


def measure_black_ratio(media_path: pathlib.Path, duration: float) -> float:
    if duration <= 0:
        return 1.0
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    res = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-i",
            str(media_path),
            "-vf",
            "blackdetect=d=0.15:pix_th=0.08",
            "-an",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    log = res.stderr or ""
    black_total = sum(float(x) for x in re.findall(r"black_duration:\s*([0-9.]+)", log))
    return min(1.0, black_total / duration)


def has_ffmpeg_filter(name: str) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    res = subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=10)
    return f" {name} " in ((res.stdout or "") + "\n" + (res.stderr or ""))


def write_timestamp_ass(path: pathlib.Path, label: str) -> None:
    content = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 420\n"
        "PlayResY: 420\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: TS,Helvetica Neue,24,&H00FFFFFF,&H00FFFFFF,&H000A0A0C,&HB0000000,-1,0,0,0,100,100,0,0,3,2,0,7,10,10,10,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        f"Dialogue: 0,0:00:00.00,0:00:10.00,TS,,0,0,0,,{label}\n"
    )
    path.write_text(content, encoding="utf-8")


def generate_contact_sheet(media_path: pathlib.Path, out_path: pathlib.Path, duration: float, cols: int = 4, rows: int = 3) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found")
    n_tiles = cols * rows
    out_path.parent.mkdir(parents=True, exist_ok=True)
    font_path = find_font_file()
    use_drawtext = bool(font_path and has_ffmpeg_filter("drawtext"))
    use_ass = (not use_drawtext) and has_ffmpeg_filter("ass")

    with tempfile.TemporaryDirectory(prefix="xhigh_qa_frames_") as td:
        tmp = pathlib.Path(td)
        for idx in range(n_tiles):
            frac = (idx + 0.5) / n_tiles
            ts = max(0.0, min(max(0.0, duration - 0.05), duration * frac))
            frame_out = tmp / f"f_{idx:02d}.png"
            plain_label = f"{int(ts // 60):02d}:{int(ts % 60):02d}.{int((ts % 1) * 10)}"
            vf_parts = ["scale=420:-1:force_original_aspect_ratio=decrease"]
            if use_drawtext and font_path:
                esc_label = plain_label.replace(":", "\\:")
                esc_font = font_path.replace("\\", "\\\\").replace(":", "\\:")
                vf_parts.append(
                    f"drawtext=fontfile='{esc_font}':text='{esc_label}':x=10:y=10:fontsize=20:"
                    "fontcolor=white:box=1:boxcolor=black@0.72:boxborderw=6"
                )
            elif use_ass:
                ts_ass = tmp / f"ts_{idx:02d}.ass"
                write_timestamp_ass(ts_ass, plain_label)
                esc_ass = str(ts_ass).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
                vf_parts.append(f"ass='{esc_ass}'")
            cmd = [
                ffmpeg,
                "-y",
                "-hide_banner",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(media_path),
                "-frames:v",
                "1",
                "-vf",
                ",".join(vf_parts),
                str(frame_out),
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if res.returncode != 0 or not frame_out.is_file():
                cmd_fb = [
                    ffmpeg,
                    "-y",
                    "-hide_banner",
                    "-ss",
                    f"{ts:.3f}",
                    "-i",
                    str(media_path),
                    "-frames:v",
                    "1",
                    "-vf",
                    "scale=420:-1:force_original_aspect_ratio=decrease",
                    str(frame_out),
                ]
                subprocess.run(cmd_fb, capture_output=True, text=True, timeout=30, check=True)

        tile_cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-framerate",
            "1",
            "-i",
            str(tmp / "f_%02d.png"),
            "-vf",
            f"tile={cols}x{rows}:margin=10:padding=8:color=0x0A0A0C",
            "-frames:v",
            "1",
            str(out_path),
        ]
        res = subprocess.run(tile_cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not out_path.is_file():
            raise RuntimeError(f"Contact sheet tiling failed: {res.stderr[-1000:]}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate 4x3 timestamped QA contact sheet and enforce strict video/audio quality gates."
    )
    parser.add_argument("input", help="Input video file to QA.")
    parser.add_argument("--out", default="qa_sheet.png", help="Output contact sheet PNG path (default: qa_sheet.png).")
    parser.add_argument("--min-mean-db", type=float, default=-60.0, help="Fail if mean_volume <= this dB (default: -60.0).")
    parser.add_argument("--max-black-ratio", type=float, default=0.35, help="Fail if black frames ratio > this value (default: 0.35).")
    parser.add_argument("--min-sheet-bytes", type=int, default=20480, help="Minimum contact sheet size in bytes (default: 20480).")
    parser.add_argument("--json", action="store_true", help="Output structured JSON QA report.")
    args = parser.parse_args()

    media_path = pathlib.Path(args.input).expanduser().resolve()
    if not media_path.is_file():
        print(f"ERROR: Media file not found: {media_path}", file=sys.stderr)
        return 1

    out_path = pathlib.Path(args.out).expanduser().resolve()
    failures: list[str] = []

    try:
        info = probe_file(media_path, allow_sd=True)
    except Exception as exc:
        print(f"[FAIL] ffprobe error: {exc}", file=sys.stderr)
        return 1

    if info["duration"] <= 0:
        failures.append(f"invalid duration: {info['duration']}s")
    if not info["has_video"]:
        failures.append("missing video stream")
    elif info["pix_fmt"] != "yuv420p":
        failures.append(f"non-yuv420p pix_fmt: {info['pix_fmt']}")

    mean_db: float | None = None
    max_db: float | None = None
    if not info["has_audio"]:
        failures.append("missing audio stream")
    else:
        try:
            mean_db, max_db = measure_audio_volume(media_path)
            if mean_db is None or mean_db <= args.min_mean_db:
                failures.append(f"silent/inaudible audio: mean_volume={mean_db} dB (must be > {args.min_mean_db} dB)")
        except Exception as exc:
            failures.append(f"volumedetect failed: {exc}")

    black_ratio = 0.0
    if info["has_video"] and info["duration"] > 0:
        try:
            black_ratio = measure_black_ratio(media_path, info["duration"])
            if black_ratio > args.max_black_ratio:
                failures.append(
                    f"excessive black frames: {black_ratio * 100:.1f}% > {args.max_black_ratio * 100:.1f}% limit"
                )
        except Exception as exc:
            failures.append(f"blackdetect failed: {exc}")

    sheet_bytes = 0
    if info["has_video"] and info["duration"] > 0:
        try:
            generate_contact_sheet(media_path, out_path, info["duration"])
            sheet_bytes = out_path.stat().st_size
            if sheet_bytes < args.min_sheet_bytes:
                failures.append(f"contact sheet too small: {sheet_bytes} bytes < {args.min_sheet_bytes}")
        except Exception as exc:
            failures.append(f"contact sheet generation failed: {exc}")

    report: dict[str, Any] = {
        "file": str(media_path),
        "qa_sheet": str(out_path),
        "qa_sheet_bytes": sheet_bytes,
        "duration": info["duration"],
        "resolution": f"{info['width']}x{info['height']}",
        "pix_fmt": info["pix_fmt"],
        "has_audio": info["has_audio"],
        "mean_volume_db": mean_db,
        "max_volume_db": max_db,
        "black_ratio": round(black_ratio, 4),
        "ok": len(failures) == 0,
        "failures": failures,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        tag = "PASS" if report["ok"] else "FAIL"
        print(f"[{tag}] QA Sheet: {out_path} ({sheet_bytes / 1024:.1f} KB)")
        print(
            f"       {report['resolution']} | {report['pix_fmt']} | {report['duration']:.2f}s | "
            f"mean_vol={mean_db} dB | max_vol={max_db} dB | black={black_ratio * 100:.1f}%"
        )
        for fail in failures:
            print(f"       - {fail}", file=sys.stderr)

    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
