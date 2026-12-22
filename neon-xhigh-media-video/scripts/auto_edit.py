#!/usr/bin/env python3
"""Deterministic broadcast-grade FFmpeg video editor (neon-xhigh-media-video v3).

Features:
  - EDL-driven OR --auto-trim frame-accurate trim & concat (zero A/V drift)
  - Alternating punch-in zooms from edl.json
  - Smart aspect framing (9:16 -> 1080x1920, 16:9 -> 1920x1080, or source)
  - Optional ASS subtitle burn-in (--captions)
  - Optional corner logo PNG overlay (--logo) and B-roll windows from EDL
  - Optional background music bed with automatic sidechain ducking (--music)
  - Mastering chain: highpass=80Hz + subtle acompressor + EBU R128 loudnorm (-14 LUFS)
  - Universal delivery: libx264, crf 17, medium, yuv420p, 30fps, aac 192k, +faststart
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
from probe_media import probe_file  # noqa: E402
from smart_cut_edl import build_keep_segments, detect_silences, split_for_pacing_zoom  # noqa: E402


def escape_filter_path(path: pathlib.Path) -> str:
    """Escape path for FFmpeg filtergraph single-quoted arguments (ass='...')."""
    return str(path).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def target_dimensions(aspect: str, src_w: int, src_h: int) -> tuple[int, int]:
    if aspect == "9:16":
        return 1080, 1920
    if aspect == "16:9":
        return 1920, 1080
    # Ensure even dimensions for libx264 yuv420p
    w = src_w if src_w % 2 == 0 else src_w + 1
    h = src_h if src_h % 2 == 0 else src_h + 1
    return max(2, w), max(2, h)


def logo_overlay_expr(pos: str, pad: int = 36) -> str:
    if pos == "top-left":
        return f"{pad}:{pad}"
    if pos == "bottom-left":
        return f"{pad}:H-h-{pad}"
    if pos == "bottom-right":
        return f"W-w-{pad}:H-h-{pad}"
    return f"W-w-{pad}:{pad}"


def render_edit(
    input_path: pathlib.Path,
    out_path: pathlib.Path,
    edl: dict[str, Any],
    aspect: str,
    fit: str,
    captions_path: pathlib.Path | None,
    logo_path: pathlib.Path | None,
    logo_pos: str,
    music_path: pathlib.Path | None,
    music_db: float,
    fps: int,
    crf: int,
    preset: str,
    allow_sd: bool,
) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found. Install FFmpeg first.")

    info = probe_file(input_path, allow_sd=allow_sd)
    if not info["has_video"]:
        raise RuntimeError(f"Input has no video stream: {input_path}")
    if not allow_sd and min(info["width"], info["height"]) < 720:
        raise RuntimeError(
            f"SD resolution guardrail blocked {info['width']}x{info['height']} (< 720p short edge). "
            "Pass --allow-sd to override intentionally."
        )

    out_w, out_h = target_dimensions(aspect, info["width"], info["height"])
    raw_segments = edl.get("segments") or edl.get("edl") or []
    segments = [s for s in raw_segments if float(s.get("out", 0)) > float(s.get("in", 0))]
    if not segments:
        segments = [{"id": 1, "in": 0.0, "out": info["duration"], "zoom": 1.0}]

    # Resolve optional logo/music from EDL if CLI flags omitted
    if not logo_path and isinstance(edl.get("logo"), dict) and edl["logo"].get("path"):
        cand = pathlib.Path(edl["logo"]["path"]).expanduser().resolve()
        if cand.is_file():
            logo_path = cand
            logo_pos = edl["logo"].get("position", logo_pos)
    if not music_path and isinstance(edl.get("music"), dict) and edl["music"].get("path"):
        cand = pathlib.Path(edl["music"]["path"]).expanduser().resolve()
        if cand.is_file():
            music_path = cand
            music_db = float(edl["music"].get("gain_db", music_db))

    inputs: list[str] = ["-i", str(input_path)]
    next_idx = 1

    broll_entries: list[tuple[int, float, float, float]] = []
    for item in edl.get("broll") or []:
        bp = pathlib.Path(str(item.get("path", ""))).expanduser().resolve()
        if bp.is_file():
            inputs.extend(["-i", str(bp)])
            broll_entries.append(
                (next_idx, float(item.get("start", 0)), float(item.get("end", 0)), float(item.get("opacity", 1.0)))
            )
            next_idx += 1

    logo_idx: int | None = None
    if logo_path and logo_path.is_file():
        inputs.extend(["-i", str(logo_path)])
        logo_idx = next_idx
        next_idx += 1

    music_idx: int | None = None
    if music_path and music_path.is_file():
        inputs.extend(["-stream_loop", "-1", "-i", str(music_path)])
        music_idx = next_idx
        next_idx += 1

    has_audio = bool(info["has_audio"])
    filter_lines: list[str] = []

    if fit == "pad":
        base_scale = f"scale={out_w}:{out_h}:force_original_aspect_ratio=decrease,pad={out_w}:{out_h}:(ow-iw)/2:(oh-ih)/2:color=0x0A0A0C"
    else:
        base_scale = f"scale={out_w}:{out_h}:force_original_aspect_ratio=increase,crop={out_w}:{out_h}"

    concat_inputs: list[str] = []
    for i, seg in enumerate(segments):
        st = max(0.0, float(seg["in"]))
        en = min(info["duration"], float(seg["out"]))
        if en <= st:
            continue
        zoom = max(1.0, min(1.35, float(seg.get("zoom", 1.0))))
        if zoom > 1.005:
            zw = int(round(out_w * zoom / 2) * 2)
            zh = int(round(out_h * zoom / 2) * 2)
            zoom_chain = f",scale={zw}:{zh},crop={out_w}:{out_h}:(iw-{out_w})/2:(ih-{out_h})/2"
        else:
            zoom_chain = ""

        filter_lines.append(
            f"[0:v]trim=start={st:.3f}:end={en:.3f},setpts=PTS-STARTPTS,"
            f"fps={fps},{base_scale}{zoom_chain},setsar=1,format=yuv420p[v{i}]"
        )
        if has_audio:
            filter_lines.append(
                f"[0:a]atrim=start={st:.3f}:end={en:.3f},asetpts=PTS-STARTPTS,"
                f"aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]"
            )
            concat_inputs.append(f"[v{i}][a{i}]")
        else:
            concat_inputs.append(f"[v{i}]")

    n_seg = len(concat_inputs)
    if n_seg == 0:
        raise RuntimeError("No valid non-empty segments to render.")

    if has_audio:
        filter_lines.append(f"{''.join(concat_inputs)}concat=n={n_seg}:v=1:a=1[vcat][acat]")
    else:
        filter_lines.append(f"{''.join(concat_inputs)}concat=n={n_seg}:v=1:a=0[vcat]")

    cur_v = "vcat"
    # Optional B-roll windows
    for b_i, (inp_idx, b_start, b_end, opacity) in enumerate(broll_entries):
        if b_end <= b_start:
            continue
        br_lbl = f"br{b_i}"
        v_next = f"vbr{b_i}"
        alpha_chain = f",format=rgba,colorchannelmixer=aa={opacity:.2f}" if opacity < 0.99 else ""
        filter_lines.append(
            f"[{inp_idx}:v]scale={out_w}:{out_h}:force_original_aspect_ratio=increase,crop={out_w}:{out_h},setsar=1{alpha_chain}[{br_lbl}]"
        )
        filter_lines.append(
            f"[{cur_v}][{br_lbl}]overlay=0:0:enable='between(t,{b_start:.3f},{b_end:.3f})':eof_action=pass[{v_next}]"
        )
        cur_v = v_next

    # Optional captions burn-in (ASS)
    if captions_path:
        esc_ass = escape_filter_path(captions_path)
        filter_lines.append(f"[{cur_v}]ass='{esc_ass}'[vcap]")
        cur_v = "vcap"

    # Optional logo corner overlay
    if logo_idx is not None:
        logo_w = max(64, int(out_w * 0.11))
        filter_lines.append(f"[{logo_idx}:v]scale={logo_w}:-1[logo_s]")
        pos_expr = logo_overlay_expr(logo_pos, pad=max(28, int(out_w * 0.035)))
        filter_lines.append(f"[{cur_v}][logo_s]overlay={pos_expr}[vlogo]")
        cur_v = "vlogo"

    filter_lines.append(f"[{cur_v}]format=yuv420p[vfinal]")

    # Audio chain: optional sidechain music ducking + broadcast mastering (-14 LUFS)
    map_audio: list[str] = []
    if has_audio:
        if music_idx is not None:
            filter_lines.append("[acat]asplit=2[dlg_main][dlg_sc]")
            filter_lines.append(
                f"[{music_idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={music_db:.1f}dB[mus_pre]"
            )
            filter_lines.append(
                "[mus_pre][dlg_sc]sidechaincompress=threshold=0.05:ratio=6:attack=25:release=280:makeup=1[mus_duck]"
            )
            filter_lines.append("[dlg_main][mus_duck]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[amix]")
            audio_src = "amix"
        else:
            audio_src = "acat"
        filter_lines.append(
            f"[{audio_src}]highpass=f=80,acompressor=threshold=-18dB:ratio=3:attack=5:release=80,"
            "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[afinal]"
        )
        map_audio = ["-map", "[afinal]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    elif music_idx is not None:
        filter_lines.append(
            f"[{music_idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
            f"volume={music_db:.1f}dB,loudnorm=I=-14:TP=-1.5:LRA=11[afinal]"
        )
        map_audio = ["-map", "[afinal]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    filter_script_text = ";\n".join(filter_lines) + "\n"

    with tempfile.NamedTemporaryFile("w", suffix=".fffilter", delete=False, encoding="utf-8") as tf:
        tf.write(filter_script_text)
        filter_script_path = pathlib.Path(tf.name)

    try:
        cmd = [
            ffmpeg,
            "-y",
            "-hide_banner",
            *inputs,
            "-filter_complex_script",
            str(filter_script_path),
            "-map",
            "[vfinal]",
            *map_audio,
            "-c:v",
            "libx264",
            "-crf",
            str(crf),
            "-preset",
            preset,
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(fps),
            "-movflags",
            "+faststart",
            str(out_path),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg render failed (exit {res.returncode}):\n{res.stderr[-2000:]}")
    finally:
        filter_script_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic FFmpeg video editor with EDL/auto-trim, zoom pacing, captions, ducking, and -14 LUFS mastering."
    )
    parser.add_argument("input_pos", nargs="?", default=None, help="Raw input video path (positional alias for --input).")
    parser.add_argument("--input", dest="input_flag", default=None, help="Raw input video path.")
    parser.add_argument("--out", required=True, help="Output MP4 path.")
    parser.add_argument("--edl", default=None, help="Path to edl.json from smart_cut_edl.py.")
    parser.add_argument("--auto-trim", action="store_true", help="Automatically detect & strip dead-air silence + add subtle zoom pacing.")
    parser.add_argument("--aspect", choices=["9:16", "16:9", "source"], default="source", help="Output framing (default: source).")
    parser.add_argument("--fit", choices=["crop", "pad"], default="crop", help="Scale strategy for target aspect (default: crop).")
    parser.add_argument("--captions", default=None, help="Optional .ass subtitle file to burn in.")
    parser.add_argument("--logo", default=None, help="Optional corner logo PNG overlay.")
    parser.add_argument("--logo-pos", choices=["top-right", "top-left", "bottom-right", "bottom-left"], default="top-right")
    parser.add_argument("--music", default=None, help="Optional background music audio file (auto-ducked under speech).")
    parser.add_argument("--music-db", type=float, default=-20.0, help="Base music level in dB before ducking (default: -20).")
    parser.add_argument("--silence-db", type=float, default=-32.0, help="Silence threshold for --auto-trim (default: -32).")
    parser.add_argument("--min-silence", type=float, default=0.45, help="Min silence duration for --auto-trim (default: 0.45).")
    parser.add_argument("--fps", type=int, default=30, help="Output CFR frame rate (default: 30).")
    parser.add_argument("--crf", type=int, default=17, help="H.264 CRF quality (default: 17).")
    parser.add_argument("--preset", default="medium", help="x264 encode preset (default: medium).")
    parser.add_argument("--allow-sd", action="store_true", help="Allow inputs smaller than 720p short edge.")
    args = parser.parse_args()

    raw_input = args.input_flag or args.input_pos
    if not raw_input:
        print("ERROR: Provide --input <raw.mp4> (or positional input path).", file=sys.stderr)
        return 1

    input_path = pathlib.Path(raw_input).expanduser().resolve()
    if not input_path.is_file():
        print(f"ERROR: Input video not found: {input_path}", file=sys.stderr)
        return 1

    out_path = pathlib.Path(args.out).expanduser().resolve()
    captions_path = pathlib.Path(args.captions).expanduser().resolve() if args.captions else None
    if captions_path and not captions_path.is_file():
        print(f"ERROR: Captions file not found: {captions_path}", file=sys.stderr)
        return 1
    logo_path = pathlib.Path(args.logo).expanduser().resolve() if args.logo else None
    if logo_path and not logo_path.is_file():
        print(f"ERROR: Logo file not found: {logo_path}", file=sys.stderr)
        return 1
    music_path = pathlib.Path(args.music).expanduser().resolve() if args.music else None
    if music_path and not music_path.is_file():
        print(f"ERROR: Music file not found: {music_path}", file=sys.stderr)
        return 1

    try:
        if args.edl:
            edl_path = pathlib.Path(args.edl).expanduser().resolve()
            if not edl_path.is_file():
                raise RuntimeError(f"EDL not found: {edl_path}")
            edl = json.loads(edl_path.read_text(encoding="utf-8"))
        elif args.auto_trim:
            info = probe_file(input_path, allow_sd=args.allow_sd)
            silences = detect_silences(input_path, args.silence_db, args.min_silence, info["duration"])
            keeps = build_keep_segments(silences, info["duration"], pad=0.08)
            segs = split_for_pacing_zoom(keeps, zoom_interval=4.0, zoom_factor=1.08)
            edl = {"segments": segs}
        else:
            info = probe_file(input_path, allow_sd=args.allow_sd)
            edl = {"segments": [{"id": 1, "in": 0.0, "out": info["duration"], "zoom": 1.0}]}

        render_edit(
            input_path=input_path,
            out_path=out_path,
            edl=edl,
            aspect=args.aspect,
            fit=args.fit,
            captions_path=captions_path,
            logo_path=logo_path,
            logo_pos=args.logo_pos,
            music_path=music_path,
            music_db=args.music_db,
            fps=args.fps,
            crf=args.crf,
            preset=args.preset,
            allow_sd=args.allow_sd,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    out_info = probe_file(out_path, allow_sd=True)
    print(
        f"[PASS] Exported {out_path} | {out_info['width']}x{out_info['height']} @ {out_info['fps']}fps | "
        f"{out_info['pix_fmt']} | {out_info['duration']:.2f}s | audio={out_info['audio_codec']} | "
        f"{out_info['size_bytes'] / 1024:.1f} KB"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
