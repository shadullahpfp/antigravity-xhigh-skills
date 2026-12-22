#!/usr/bin/env python3
"""Offline word-level transcription & anti-repetition ASS subtitle generator.

Auto-resolves isolated .venv Python (from $SKILL_DIR, repo root, or .xhigh_origin)
to run faster-whisper locally with zero paid APIs. Strips Whisper silence
hallucination loops before emitting words.json and broadcast-styled .ass captions
positioned safely inside 9:16 (above bottom 22% UI overlay & clear of right rail)
or 16:9 safe zones, with active-word color pop highlighting (3-4 words/line max).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import re
import sys
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent


def find_venv_python() -> pathlib.Path | None:
    roots: list[pathlib.Path] = [SKILL_DIR.parent]
    origin_candidates = [
        pathlib.Path.cwd() / ".agents" / "skills" / ".xhigh_origin",
        SKILL_DIR.parent / ".xhigh_origin",
        pathlib.Path.home() / ".gemini" / "config" / "skills" / ".xhigh_origin",
    ]
    for oc in origin_candidates:
        if oc.is_file():
            raw = oc.read_text(encoding="utf-8").strip()
            if raw:
                p = pathlib.Path(raw).expanduser().resolve()
                if p.is_dir() and p not in roots:
                    roots.append(p)
    for root in roots:
        for rel in (".venv/bin/python3", ".venv/bin/python", ".venv/Scripts/python.exe"):
            cand = root / rel
            if cand.is_file():
                return cand
    return None


def maybe_reexec_in_venv() -> None:
    if os.environ.get("XHIGH_VENV_REEXEC") == "1":
        return
    if importlib.util.find_spec("faster_whisper") is not None:
        return
    venv_py = find_venv_python()
    if not venv_py:
        return
    if pathlib.Path(sys.executable).resolve() == venv_py.resolve():
        return
    env = dict(os.environ)
    env["XHIGH_VENV_REEXEC"] = "1"
    os.execve(str(venv_py), [str(venv_py), str(pathlib.Path(__file__).resolve()), *sys.argv[1:]], env)


def norm_token(word: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", word.lower())


def dedupe_word_hallucinations(words: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Strip consecutive identical words and repeated 2..4-word Whisper hallucination loops."""
    if not words:
        return [], 0

    cleaned: list[dict[str, Any]] = []
    removed = 0
    for w in words:
        token = norm_token(str(w.get("word", "")))
        if not token:
            removed += 1
            continue
        if cleaned and norm_token(str(cleaned[-1]["word"])) == token:
            # Drop repeated identical consecutive word hallucinations
            removed += 1
            continue
        cleaned.append(
            {
                "word": str(w["word"]).strip(),
                "start": round(float(w["start"]), 3),
                "end": round(max(float(w["end"]), float(w["start"]) + 0.04), 3),
            }
        )

    # Collapse repeated consecutive n-gram phrases (lengths 4, 3, 2)
    i = 0
    final_words: list[dict[str, Any]] = []
    while i < len(cleaned):
        skipped = False
        for n in (4, 3, 2):
            if i + n <= len(cleaned) and len(final_words) >= n:
                prev_gram = [norm_token(x["word"]) for x in final_words[-n:]]
                curr_gram = [norm_token(x["word"]) for x in cleaned[i : i + n]]
                if prev_gram == curr_gram and all(prev_gram):
                    i += n
                    removed += n
                    skipped = True
                    break
        if not skipped:
            final_words.append(cleaned[i])
            i += 1
    return final_words, removed


def format_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hrs}:{mins:02d}:{secs:05.2f}"


def ass_escape(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")")


def chunk_words(words: list[dict[str, Any]], max_words: int, max_gap: float = 0.65) -> list[list[dict[str, Any]]]:
    groups: list[list[dict[str, Any]]] = []
    buf: list[dict[str, Any]] = []
    for w in words:
        if buf and (len(buf) >= max_words or (w["start"] - buf[-1]["end"]) > max_gap):
            groups.append(buf)
            buf = []
        buf.append(w)
    if buf:
        groups.append(buf)
    return groups


def rgb_hex_to_ass_bgr(hex_color: str, fallback: str = "30C4F4") -> str:
    s = (hex_color or "").strip().lstrip("#")
    if len(s) == 6 and all(c in "0123456789abcdefABCDEF" for c in s):
        rr, gg, bb = s[0:2], s[2:4], s[4:6]
        return f"{bb}{gg}{rr}".upper()
    return fallback


def load_style_lock_caption_cfg(style_lock_path: str | None, template: str | None) -> dict[str, str]:
    if not style_lock_path and not template:
        return {}
    if style_lock_path:
        p = pathlib.Path(style_lock_path).expanduser().resolve()
        if not p.is_file():
            raise RuntimeError(f"style_lock.json not found: {p}")
        lock = json.loads(p.read_text(encoding="utf-8"))
    else:
        import subprocess
        import tempfile
        candidates = [
            pathlib.Path.cwd() / ".agents" / "skills" / "scripts" / "ref_lock.py",
            SKILL_DIR.parent / "scripts" / "ref_lock.py",
            pathlib.Path.home() / ".gemini" / "config" / "skills" / "scripts" / "ref_lock.py",
        ]
        for oc in (
            pathlib.Path.cwd() / ".agents" / "skills" / ".xhigh_origin",
            SKILL_DIR.parent / ".xhigh_origin",
            pathlib.Path.home() / ".gemini" / "config" / "skills" / ".xhigh_origin",
        ):
            if oc.is_file():
                raw = oc.read_text(encoding="utf-8").strip()
                if raw:
                    candidates.append(pathlib.Path(raw).expanduser().resolve() / "scripts" / "ref_lock.py")
        ref_lock_py = next((c for c in candidates if c.is_file()), None)
        if not ref_lock_py:
            raise RuntimeError("scripts/ref_lock.py not found to resolve --template")
        with tempfile.TemporaryDirectory(prefix="xhigh_cap_lock_") as td:
            out_json = pathlib.Path(td) / "style_lock.json"
            subprocess.run([sys.executable, str(ref_lock_py), "--template", str(template), "--out", str(out_json)], check=True, capture_output=True)
            lock = json.loads(out_json.read_text(encoding="utf-8"))

    vs = lock.get("video_sync", {}) or {}
    pal = lock.get("palette", {}) or {}
    return {
        "font": str(vs.get("caption_font") or "Plus Jakarta Sans"),
        "primary_bgr": rgb_hex_to_ass_bgr(str(vs.get("caption_primary_hex") or "#FFFFFF"), "FFFFFF"),
        "highlight_bgr": rgb_hex_to_ass_bgr(str(vs.get("caption_highlight_hex") or pal.get("accent") or "#F4C430"), "30C4F4"),
        "source_ref": str(lock.get("source_ref") or ""),
        "motion_theme": str(vs.get("motion_theme") or lock.get("theme_mode") or ""),
    }


def build_ass(
    words: list[dict[str, Any]],
    aspect: str,
    max_words: int,
    highlight_bgr: str,
    primary_bgr: str = "FFFFFF",
    font_name: str = "Helvetica Neue",
) -> str:
    if aspect == "9:16":
        play_x, play_y = 1080, 1920
        font_size = 70
        margin_l, margin_r, margin_v = 76, 152, 460  # bottom 24% clear & right rail clear
        outline = 5
    else:
        play_x, play_y = 1920, 1080
        font_size = 60
        margin_l, margin_r, margin_v = 110, 110, 88
        outline = 4

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {play_x}
PlayResY: {play_y}
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},&H00{primary_bgr},&H00{primary_bgr},&H000A0A0C,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},2,2,{margin_l},{margin_r},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines: list[str] = []
    for group in chunk_words(words, max_words=max(1, min(6, max_words))):
        for idx, active in enumerate(group):
            t_start = format_ass_time(active["start"])
            end_val = group[idx + 1]["start"] if idx + 1 < len(group) else active["end"] + 0.12
            t_end = format_ass_time(max(end_val, active["start"] + 0.08))
            tokens = []
            for j, token in enumerate(group):
                safe = ass_escape(token["word"]).upper()
                if j == idx:
                    tokens.append(f"{{\\c&H00{highlight_bgr}&\\fscx108\\fscy108}}{safe}{{\\c&H00{primary_bgr}&\\fscx100\\fscy100}}")
                else:
                    tokens.append(safe)
            lines.append(f"Dialogue: 0,{t_start},{t_end},Default,,0,0,0,,{' '.join(tokens)}")
    return header + "\n".join(lines) + "\n"


def transcribe_with_faster_whisper(media_path: pathlib.Path, model_name: str, language: str | None) -> list[dict[str, Any]]:
    try:
        from faster_whisper import WhisperModel  # type: ignore[import-not-found]
    except ImportError as exc:
        venv_hint = SKILL_DIR.parent / "scripts" / "bootstrap.sh"
        raise RuntimeError(
            f"faster-whisper is not installed in {sys.executable}.\n"
            f"Run: bash {venv_hint} --media\n"
            f"Details: {exc}"
        ) from exc

    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        str(media_path),
        word_timestamps=True,
        vad_filter=True,
        language=language or None,
    )
    raw_words: list[dict[str, Any]] = []
    for seg in segments:
        if getattr(seg, "words", None):
            for w in seg.words:
                raw_words.append({"word": w.word.strip(), "start": float(w.start), "end": float(w.end)})
    return raw_words


def main() -> int:
    maybe_reexec_in_venv()
    parser = argparse.ArgumentParser(
        description="Offline faster-whisper word-level transcription + anti-repetition broadcast .ass generator."
    )
    parser.add_argument("input", nargs="?", default=None, help="Input media file (omit when using --from-words).")
    parser.add_argument("--from-words", default=None, help="Existing words.json to filter and render into .ass offline.")
    parser.add_argument("--out-dir", required=True, help="Output directory for words.json and captions.ass.")
    parser.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16", help="Safe-zone subtitle layout (default: 9:16).")
    parser.add_argument("--model", default="base", help="faster-whisper model size (tiny|base|small|medium, default: base).")
    parser.add_argument("--language", default=None, help="Optional ISO language code (e.g. en).")
    parser.add_argument("--max-words", type=int, default=4, help="Max words displayed per caption line (default: 4).")
    parser.add_argument(
        "--highlight-bgr",
        default=None,
        help="Active-word ASS BGR hex color (overrides style_lock.json; default: 30C4F4).",
    )
    parser.add_argument("--style-lock", default=None, help="Path to style_lock.json to sync caption font & highlight color.")
    parser.add_argument(
        "--template",
        default=None,
        help=(
            "Preset kit name: editorial-grid | swiss-dark | bold-magazine | clean-saas | "
            "sky-editorial | cobalt-studio | emerald-creator | offwhite-electric."
        ),
    )
    args = parser.parse_args()

    if args.style_lock and args.template:
        print("ERROR: Use either --style-lock or --template, not both.", file=sys.stderr)
        return 1

    try:
        cap_style = load_style_lock_caption_cfg(args.style_lock, args.template)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    out_dir = pathlib.Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.from_words:
        words_src = pathlib.Path(args.from_words).expanduser().resolve()
        if not words_src.is_file():
            print(f"ERROR: words.json not found: {words_src}", file=sys.stderr)
            return 1
        loaded = json.loads(words_src.read_text(encoding="utf-8"))
        raw_words = loaded.get("words", loaded) if isinstance(loaded, dict) else loaded
    else:
        if not args.input:
            print("ERROR: Provide an input media file or --from-words <words.json>", file=sys.stderr)
            return 1
        media_path = pathlib.Path(args.input).expanduser().resolve()
        if not media_path.is_file():
            print(f"ERROR: Input media file not found: {media_path}", file=sys.stderr)
            return 1
        try:
            raw_words = transcribe_with_faster_whisper(media_path, args.model, args.language)
        except Exception as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1

    clean_words, removed_count = dedupe_word_hallucinations(raw_words)
    words_out = out_dir / "words.json"
    ass_out = out_dir / "captions.ass"

    hl_bgr = (args.highlight_bgr.upper().lstrip("#") if args.highlight_bgr else cap_style.get("highlight_bgr", "30C4F4"))
    pr_bgr = cap_style.get("primary_bgr", "FFFFFF")
    font_name = cap_style.get("font", "Helvetica Neue")

    words_out.write_text(
        json.dumps(
            {
                "aspect": args.aspect,
                "style_lock_ref": cap_style.get("source_ref") or None,
                "caption_font": font_name,
                "highlight_bgr": hl_bgr,
                "raw_word_count": len(raw_words),
                "clean_word_count": len(clean_words),
                "hallucinations_removed": removed_count,
                "words": clean_words,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    ass_out.write_text(
        build_ass(clean_words, args.aspect, args.max_words, hl_bgr, primary_bgr=pr_bgr, font_name=font_name),
        encoding="utf-8",
    )
    lock_note = f", style_lock={cap_style['source_ref']}" if cap_style.get("source_ref") else ""
    print(f"[PASS] Wrote {words_out} ({len(clean_words)} clean words, {removed_count} hallucinations stripped{lock_note})")
    print(f"[PASS] Wrote {ass_out} (aspect={args.aspect}, max_words={args.max_words}, hl_bgr={hl_bgr})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
