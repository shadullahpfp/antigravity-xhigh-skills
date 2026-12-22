#!/usr/bin/env python3
"""Universal Reference / Template Lock Engine (antigravity-xhigh-skills v3.1).

Extracts or loads a canonical style_lock.json + WCAG-safe design_tokens.css from:
  - --template <preset>    Curated presets in sonnet-xhigh-design-craft/templates/presets/
  - --ref <image>          Local PNG/JPG/WEBP dominant palette extraction via FFmpeg/Pillow (zero paid APIs)
  - --ref <html|dir>       CSS custom properties, Google Fonts, palette hexes, layout cues
  - --ref <url>            Public HTTP/HTTPS page fetch (bounded, zero paid APIs)
  - --ref <repo-dir>       Structural convention delegation to opus repo_mapper.py
  - --from-css <css-file>  Direct CSS token extraction

Automatically enforces WCAG 2.1 contrast (>= 4.5:1): if raw accent fails contrast
on background (e.g. yellow #F4C430 on white #FFFFFF), raw_accent_text_allowed is set
to false and a WCAG-safe accent_text_safe shade + accent_ink pill pair are derived.
"""

from __future__ import annotations

import argparse
import collections
import colorsys
import json
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.request
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
INSTALL_ROOT = SCRIPT_DIR.parent

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
HTML_EXTS = {".html", ".htm"}
CSS_EXTS = {".css", ".scss"}

HEX_RE = re.compile(r"#([0-9A-Fa-f]{6}|[0-9A-Fa-f]{3})\b")
VAR_RE = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;}\n]+)")
FONT_LINK_RE = re.compile(r"https?://fonts\.googleapis\.com/css2?[^\"'\s)>]+")
FONT_FAMILY_RE = re.compile(r"font-family\s*:\s*([^;}\n]+)", re.I)

BUILTIN_PRESETS: dict[str, dict[str, Any]] = {
    "editorial-grid": {
        "theme_mode": "light",
        "palette": {
            "bg": "#FAF9F6",
            "surface": "#F2F0EA",
            "ink": "#111113",
            "muted": "#4B4B52",
            "accent": "#F4C430",
            "accent_ink": "#111113",
            "border": "#DEDBD2",
        },
        "typography": {
            "display": '"Instrument Serif", "Fraunces", Georgia, "Times New Roman", serif',
            "body": '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": '"JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, monospace',
            "headline_tracking": "-0.035em",
            "highlight_style": "pill",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": True,
            "border_radius": "0px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 7.0,
        },
        "video_sync": {
            "caption_font": "Helvetica Neue",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#F4C430",
            "motion_theme": "editorial-grid",
            "pacing_sec": 3.5,
        },
    },
    "swiss-dark": {
        "theme_mode": "dark",
        "palette": {
            "bg": "#0A0A0C",
            "surface": "#141418",
            "ink": "#F5F5F7",
            "muted": "#A1A1AA",
            "accent": "#E5FF47",
            "accent_ink": "#0A0A0C",
            "border": "#26262E",
        },
        "typography": {
            "display": '"Space Grotesk", "Syne", "Helvetica Neue", Arial, sans-serif',
            "body": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": '"JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, monospace',
            "headline_tracking": "-0.04em",
            "highlight_style": "accent-text",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": True,
            "border_radius": "0px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 7.0,
        },
        "video_sync": {
            "caption_font": "Helvetica Neue",
            "caption_primary_hex": "#F5F5F7",
            "caption_highlight_hex": "#E5FF47",
            "motion_theme": "swiss-dark",
            "pacing_sec": 3.0,
        },
    },
    "bold-magazine": {
        "theme_mode": "monochrome",
        "palette": {
            "bg": "#FFFFFF",
            "surface": "#F4F4F5",
            "ink": "#0B0B0C",
            "muted": "#3F3F46",
            "accent": "#C73000",
            "accent_ink": "#FFFFFF",
            "border": "#111111",
        },
        "typography": {
            "display": '"Helvetica Neue", "Inter", Arial, sans-serif',
            "body": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": '"JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, monospace',
            "headline_tracking": "-0.045em",
            "highlight_style": "invert-band",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": False,
            "border_radius": "0px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 7.0,
        },
        "video_sync": {
            "caption_font": "Helvetica Neue",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#FF5C1A",
            "motion_theme": "bold-magazine",
            "pacing_sec": 3.0,
        },
    },
    "clean-saas": {
        "theme_mode": "light",
        "palette": {
            "bg": "#FFFFFF",
            "surface": "#F4F5F7",
            "ink": "#0F172A",
            "muted": "#475569",
            "accent": "#1D4ED8",
            "accent_ink": "#FFFFFF",
            "border": "#CBD5E1",
        },
        "typography": {
            "display": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "body": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": '"JetBrains Mono", "SFMono-Regular", Menlo, Monaco, Consolas, monospace',
            "headline_tracking": "-0.03em",
            "highlight_style": "underline",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": False,
            "border_radius": "6px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 6.5,
        },
        "video_sync": {
            "caption_font": "Helvetica Neue",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#60A5FA",
            "motion_theme": "clean-saas",
            "pacing_sec": 3.5,
        },
    },
}


# --------------------------------------------------------------------------- #
# Color math & WCAG 2.1 contrast enforcement
# --------------------------------------------------------------------------- #
def normalize_hex(raw: str) -> str | None:
    s = raw.strip().lstrip("#")
    if len(s) == 3 and all(c in "0123456789abcdefABCDEF" for c in s):
        s = "".join(c * 2 for c in s)
    if len(s) == 6 and all(c in "0123456789abcdefABCDEF" for c in s):
        return "#" + s.upper()
    return None


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{max(0, min(255, int(round(r)))):02X}{max(0, min(255, int(round(g)))):02X}{max(0, min(255, int(round(b)))):02X}"


def rel_luminance(hex_color: str) -> float:
    def ch(v: int) -> float:
        x = v / 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    r, g, b = hex_to_rgb(hex_color)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast_ratio(c1: str, c2: str) -> float:
    l1 = rel_luminance(c1)
    l2 = rel_luminance(c2)
    hi, lo = (l1, l2) if l1 >= l2 else (l2, l1)
    return round((hi + 0.05) / (lo + 0.05), 2)


def derive_best_ink(bg: str) -> str:
    dark, light = "#111113", "#FFFFFF"
    return dark if contrast_ratio(dark, bg) >= contrast_ratio(light, bg) else light


def derive_safe_text_color(fg: str, bg: str, min_ratio: float = 4.5) -> str:
    """Shift lightness/saturation of fg until WCAG contrast against bg >= min_ratio."""
    if contrast_ratio(fg, bg) >= min_ratio:
        return fg
    r, g, b = hex_to_rgb(fg)
    h, l_val, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    bg_is_light = rel_luminance(bg) >= 0.5
    step = -0.04 if bg_is_light else 0.04
    cur_l = l_val
    for _ in range(26):
        cur_l = max(0.0, min(1.0, cur_l + step))
        nr, ng, nb = colorsys.hls_to_rgb(h, cur_l, s)
        cand = rgb_to_hex(nr * 255, ng * 255, nb * 255)
        if contrast_ratio(cand, bg) >= min_ratio:
            return cand
    return derive_best_ink(bg)


def finalize_wcag(lock: dict[str, Any]) -> dict[str, Any]:
    pal = lock["palette"]
    for key in list(pal.keys()):
        norm = normalize_hex(pal[key])
        if norm:
            pal[key] = norm

    # Ensure primary ink and muted ink meet WCAG 4.5:1 on bg
    pal["ink"] = derive_safe_text_color(pal["ink"], pal["bg"], 7.0)
    pal["muted"] = derive_safe_text_color(pal["muted"], pal["bg"], 4.5)
    # Ensure accent_ink is legible on accent pill
    if contrast_ratio(pal["accent_ink"], pal["accent"]) < 4.5:
        pal["accent_ink"] = derive_best_ink(pal["accent"])

    accent_ratio = contrast_ratio(pal["accent"], pal["bg"])
    if accent_ratio >= 4.5:
        pal["accent_text_safe"] = pal["accent"]
        raw_allowed = True
    else:
        pal["accent_text_safe"] = derive_safe_text_color(pal["accent"], pal["bg"], 4.5)
        raw_allowed = False

    lock["wcag"] = {
        "ink_on_bg_ratio": contrast_ratio(pal["ink"], pal["bg"]),
        "muted_on_bg_ratio": contrast_ratio(pal["muted"], pal["bg"]),
        "accent_on_bg_ratio": accent_ratio,
        "accent_text_safe_ratio": contrast_ratio(pal["accent_text_safe"], pal["bg"]),
        "accent_ink_on_accent_ratio": contrast_ratio(pal["accent_ink"], pal["accent"]),
        "raw_accent_text_allowed": raw_allowed,
    }
    # Keep video highlight bright on dark subtitle outlines
    vs = lock.setdefault("video_sync", {})
    if not vs.get("caption_primary_hex"):
        vs["caption_primary_hex"] = "#FFFFFF"
    if not vs.get("caption_highlight_hex"):
        vs["caption_highlight_hex"] = pal["accent"] if contrast_ratio(pal["accent"], "#0A0A0C") >= 4.5 else "#F4C430"
    return lock


# --------------------------------------------------------------------------- #
# Origin & preset resolution
# --------------------------------------------------------------------------- #
def find_presets_dirs() -> list[pathlib.Path]:
    roots = [INSTALL_ROOT]
    for ptr in (
        INSTALL_ROOT / ".xhigh_origin",
        pathlib.Path.cwd() / ".agents" / "skills" / ".xhigh_origin",
        pathlib.Path.home() / ".gemini" / "config" / "skills" / ".xhigh_origin",
    ):
        if ptr.is_file():
            raw = ptr.read_text(encoding="utf-8").strip()
            if raw:
                p = pathlib.Path(raw).expanduser().resolve()
                if p.is_dir() and p not in roots:
                    roots.append(p)
    dirs: list[pathlib.Path] = []
    for root in roots:
        cand = root / "sonnet-xhigh-design-craft" / "templates" / "presets"
        if cand.is_dir():
            dirs.append(cand)
        cand_flat = root / "templates" / "presets"
        if cand_flat.is_dir():
            dirs.append(cand_flat)
    return dirs


def load_preset(name: str) -> tuple[dict[str, Any], pathlib.Path | None]:
    for pdir in find_presets_dirs():
        preset_json = pdir / name / "preset.json"
        if preset_json.is_file():
            data = json.loads(preset_json.read_text(encoding="utf-8"))
            data["version"] = "3.1"
            data["source_ref"] = name
            data["source_type"] = "preset"
            return finalize_wcag(data), preset_json
    if name in BUILTIN_PRESETS:
        data = json.loads(json.dumps(BUILTIN_PRESETS[name]))
        data["version"] = "3.1"
        data["source_ref"] = name
        data["source_type"] = "preset"
        return finalize_wcag(data), None
    available = sorted(BUILTIN_PRESETS.keys())
    raise ValueError(f"Unknown template preset '{name}'. Available: {', '.join(available)}")


# --------------------------------------------------------------------------- #
# Image dominant palette extractor (zero paid APIs: FFmpeg rawvideo or Pillow)
# --------------------------------------------------------------------------- #
def read_image_rgb_samples(img_path: pathlib.Path, size: int = 64) -> tuple[list[tuple[int, int, int]], int, int]:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(img_path),
            "-frames:v",
            "1",
            "-vf",
            f"scale={size}:{size}:flags=area",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
        res = subprocess.run(cmd, capture_output=True, timeout=20)
        expected = size * size * 3
        if res.returncode == 0 and len(res.stdout) >= expected:
            buf = res.stdout[:expected]
            pixels = [(buf[i], buf[i + 1], buf[i + 2]) for i in range(0, expected, 3)]
            return pixels, size, size

    try:
        from PIL import Image  # type: ignore[import-not-found]
        with Image.open(img_path) as im:
            rgb = im.convert("RGB").resize((size, size))
            return list(rgb.getdata()), size, size
    except ImportError as exc:
        raise RuntimeError(
            f"Unable to sample image pixels from {img_path}: ffmpeg failed and Pillow is not installed ({exc})."
        ) from exc


def quantize_color(rgb: tuple[int, int, int], step: int = 16) -> tuple[int, int, int]:
    return (
        min(255, (rgb[0] // step) * step + step // 2),
        min(255, (rgb[1] // step) * step + step // 2),
        min(255, (rgb[2] // step) * step + step // 2),
    )


def color_saturation(rgb: tuple[int, int, int]) -> float:
    _, _, s = colorsys.rgb_to_hls(rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0)
    return s


def extract_from_image(img_path: pathlib.Path) -> dict[str, Any]:
    pixels, w, h = read_image_rgb_samples(img_path, size=64)
    border_pixels = [
        pixels[y * w + x]
        for y in range(h)
        for x in range(w)
        if x < 5 or x >= w - 5 or y < 5 or y >= h - 5
    ]
    border_bins = collections.Counter(quantize_color(p, 16) for p in border_pixels)
    bg_rgb = border_bins.most_common(1)[0][0]
    bg_hex = rgb_to_hex(*bg_rgb)
    bg_lum = rel_luminance(bg_hex)
    is_light = bg_lum >= 0.5

    all_bins = collections.Counter(quantize_color(p, 16) for p in pixels)

    # Pick dominant high-contrast neutral/text ink
    ink_candidates = [
        (cnt, rgb_to_hex(*rgb))
        for rgb, cnt in all_bins.most_common(40)
        if contrast_ratio(rgb_to_hex(*rgb), bg_hex) >= 4.5
    ]
    ink_hex = ink_candidates[0][1] if ink_candidates else ("#111113" if is_light else "#F5F5F7")

    # Pick vibrant accent color distinct from bg and ink
    accent_score: list[tuple[float, str]] = []
    for rgb, cnt in all_bins.most_common(80):
        hx = rgb_to_hex(*rgb)
        sat = color_saturation(rgb)
        chroma = max(rgb) - min(rgb)
        if chroma >= 38 and sat >= 0.25 and contrast_ratio(hx, bg_hex) >= 1.25:
            score = (sat ** 1.3) * (cnt ** 0.55)
            accent_score.append((score, hx))
    accent_score.sort(reverse=True)
    if accent_score:
        accent_hex = accent_score[0][1]
        theme_mode = "light" if is_light else "dark"
    else:
        accent_hex = "#111113" if is_light else "#FFFFFF"
        theme_mode = "monochrome"

    # Surface: subtle tint offset from background
    br, bg_g, bb = hex_to_rgb(bg_hex)
    delta = -10 if is_light else 14
    surface_hex = rgb_to_hex(br + delta, bg_g + delta, bb + delta)
    border_delta = -34 if is_light else 36
    border_hex = rgb_to_hex(br + border_delta, bg_g + border_delta, bb + border_delta)
    muted_hex = "#4B4B52" if is_light else "#A1A1AA"

    lock: dict[str, Any] = {
        "version": "3.1",
        "source_ref": str(img_path),
        "source_type": "image",
        "theme_mode": theme_mode,
        "palette": {
            "bg": bg_hex,
            "surface": surface_hex,
            "ink": ink_hex,
            "muted": muted_hex,
            "accent": accent_hex,
            "accent_ink": derive_best_ink(accent_hex),
            "border": border_hex,
        },
        "typography": {
            "display": '"Instrument Serif", "Fraunces", Georgia, serif' if is_light else '"Space Grotesk", "Helvetica Neue", sans-serif',
            "body": '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, sans-serif',
            "mono": '"JetBrains Mono", "SFMono-Regular", Menlo, monospace',
            "headline_tracking": "-0.035em",
            "highlight_style": "pill" if is_light else "accent-text",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": True,
            "border_radius": "0px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 7.0,
        },
        "video_sync": {
            "caption_font": "Helvetica Neue",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": accent_hex if contrast_ratio(accent_hex, "#0A0A0C") >= 4.0 else "#F4C430",
            "motion_theme": theme_mode,
            "pacing_sec": 3.5,
        },
        "visual_reference_checklist": [
            f"Visually inspect {img_path.name} with read_file/image viewer BEFORE generating final layouts.",
            "Match exact headline weight, serif vs sans pairing, and capitalization cadence.",
            "Match background grid/paper texture, border thickness, and corner radius.",
            "Use --accent as pill/bar background with --accent-ink text when wcag.raw_accent_text_allowed is false.",
            "Preserve generous outer safe margins and focal visual balance from the reference.",
        ],
    }
    return finalize_wcag(lock)


# --------------------------------------------------------------------------- #
# HTML / CSS / URL extraction
# --------------------------------------------------------------------------- #
def extract_from_markup(text: str, source_ref: str, source_type: str) -> dict[str, Any]:
    vars_found: dict[str, str] = {}
    for k, v in VAR_RE.findall(text):
        val = v.strip().split("/*")[0].strip()
        vars_found[k.lower()] = val

    def pick_var(keys: tuple[str, ...], fallback: str | None = None) -> str | None:
        for k in keys:
            for vk, vv in vars_found.items():
                if k in vk:
                    m = HEX_RE.search(vv)
                    if m:
                        nh = normalize_hex(m.group(0))
                        if nh:
                            return nh
        return fallback

    hex_counts: collections.Counter[str] = collections.Counter()
    for m in HEX_RE.findall(text):
        nh = normalize_hex("#" + m)
        if nh:
            hex_counts[nh] += 1

    bg = pick_var(("--bg-canvas", "--bg-primary", "--bg", "--background"))
    surface = pick_var(("--bg-surface", "--surface", "--card"))
    ink = pick_var(("--ink-primary", "--text-primary", "--foreground", "--ink"))
    muted = pick_var(("--ink-muted", "--text-muted", "--muted"))
    accent = pick_var(("--accent-pill", "--accent", "--brand", "--primary"))
    accent_ink = pick_var(("--accent-ink",))
    border = pick_var(("--border-hairline", "--border-strong", "--border"))

    # Infer missing tokens from top extracted hex frequencies
    common_hex = [hx for hx, _ in hex_counts.most_common(24)]
    if not bg:
        bg = common_hex[0] if common_hex else "#FAF9F6"
    is_light = rel_luminance(bg) >= 0.5
    if not ink:
        ink_cands = [h for h in common_hex if contrast_ratio(h, bg) >= 4.5]
        ink = ink_cands[0] if ink_cands else ("#111113" if is_light else "#F5F5F7")
    if not accent:
        acc_cands = [
            h for h in common_hex
            if color_saturation(hex_to_rgb(h)) >= 0.35 and h not in (bg, ink)
        ]
        accent = acc_cands[0] if acc_cands else ("#F4C430" if is_light else "#E5FF47")
    if not surface:
        br, bg_g, bb = hex_to_rgb(bg)
        delta = -10 if is_light else 14
        surface = rgb_to_hex(br + delta, bg_g + delta, bb + delta)
    if not muted:
        muted = "#4B4B52" if is_light else "#A1A1AA"
    if not border:
        border = "#DEDBD2" if is_light else "#26262E"
    if not accent_ink:
        accent_ink = derive_best_ink(accent)

    font_links = sorted(set(FONT_LINK_RE.findall(text)))
    font_families = [ff.strip().rstrip(",") for ff in FONT_FAMILY_RE.findall(text)]
    display_font = vars_found.get("--font-display") or (font_families[0] if font_families else '"Instrument Serif", Georgia, serif')
    body_font = vars_found.get("--font-sans") or vars_found.get("--font-body") or (font_families[1] if len(font_families) > 1 else '"Inter", -apple-system, sans-serif')
    mono_font = vars_found.get("--font-mono") or '"JetBrains Mono", "SFMono-Regular", Menlo, monospace'

    has_grid = "linear-gradient(" in text.lower() and "background-size" in text.lower()
    radius_m = re.search(r"border-radius\s*:\s*([0-9]+px)", text, re.I)
    border_radius = radius_m.group(1) if radius_m else "0px"
    theme_mode = "light" if is_light else "dark"

    lock: dict[str, Any] = {
        "version": "3.1",
        "source_ref": source_ref,
        "source_type": source_type,
        "theme_mode": theme_mode,
        "palette": {
            "bg": bg,
            "surface": surface,
            "ink": ink,
            "muted": muted,
            "accent": accent,
            "accent_ink": accent_ink,
            "border": border,
        },
        "typography": {
            "display": display_font,
            "body": body_font,
            "mono": mono_font,
            "headline_tracking": "-0.035em",
            "highlight_style": "pill" if is_light else "accent-text",
            "font_links": font_links,
        },
        "layout": {
            "grid_overlay": has_grid,
            "border_radius": border_radius,
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 7.0,
        },
        "video_sync": {
            "caption_font": "Helvetica Neue",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": accent if contrast_ratio(accent, "#0A0A0C") >= 4.0 else "#F4C430",
            "motion_theme": theme_mode,
            "pacing_sec": 3.5,
        },
    }
    return finalize_wcag(lock)


def extract_from_directory(ref_dir: pathlib.Path) -> dict[str, Any]:
    markup_blobs: list[str] = []
    for p in sorted(ref_dir.rglob("*")):
        if not p.is_file():
            continue
        if any(part in {".git", "node_modules", ".venv", "dist", ".next", "exports"} for part in p.parts):
            continue
        if p.suffix.lower() in (HTML_EXTS | CSS_EXTS) and p.stat().st_size < 400_000:
            markup_blobs.append(p.read_text(encoding="utf-8", errors="ignore"))
            if len(markup_blobs) >= 12:
                break

    if markup_blobs:
        lock = extract_from_markup("\n".join(markup_blobs), str(ref_dir), "html")
    else:
        lock, _ = load_preset("editorial-grid")
        lock["source_ref"] = str(ref_dir)
        lock["source_type"] = "repo"

    # Attach Opus structural conventions if repo_mapper.py is available
    mapper = INSTALL_ROOT / "opus-xhigh-architect" / "scripts" / "repo_mapper.py"
    if mapper.is_file():
        res = subprocess.run(
            [sys.executable, str(mapper), str(ref_dir), "--format", "json"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if res.returncode == 0 and res.stdout.strip():
            try:
                rmap = json.loads(res.stdout)
                lock["repo_conventions"] = {
                    "frameworks": rmap.get("frameworks", []),
                    "entrypoints": rmap.get("entrypoints", [])[:10],
                    "languages": rmap.get("languages", [])[:6],
                }
            except json.JSONDecodeError:
                pass
    return lock


def fetch_url_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "antigravity-xhigh-ref-lock/3.1"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        raw = resp.read(1_500_000)
        return raw.decode("utf-8", errors="replace")


# --------------------------------------------------------------------------- #
# Emit CSS tokens
# --------------------------------------------------------------------------- #
def emit_tokens_css(lock: dict[str, Any]) -> str:
    pal = lock["palette"]
    typo = lock["typography"]
    layout = lock["layout"]
    wcag = lock["wcag"]
    note = (
        "safe to use as raw text on --bg-canvas"
        if wcag["raw_accent_text_allowed"]
        else f"contrast {wcag['accent_on_bg_ratio']}:1 < 4.5:1; use --accent as pill bg with --accent-ink, OR use --accent-text-safe for text"
    )
    grid_css = (
        "background-image: linear-gradient(to right, var(--border-hairline) 1px, transparent 1px), "
        "linear-gradient(to bottom, var(--border-hairline) 1px, transparent 1px);\n  background-size: 72px 72px;"
        if layout["grid_overlay"]
        else "background-image: none;"
    )
    return f"""/* Generated by scripts/ref_lock.py (v3.1)
 * Source: {lock['source_ref']} ({lock['source_type']})
 * Theme Mode: {lock['theme_mode']}
 * Accent WCAG check: {note}
 */
:root {{
  --bg-canvas: {pal['bg']};
  --bg-surface: {pal['surface']};
  --bg-elevated: {'#FFFFFF' if lock['theme_mode'] != 'dark' else pal['surface']};
  --ink-primary: {pal['ink']};
  --ink-muted: {pal['muted']};
  --accent: {pal['accent']};
  --accent-pill-bg: {pal['accent']};
  --accent-ink: {pal['accent_ink']};
  --accent-text-safe: {pal['accent_text_safe']};
  --border-hairline: {pal['border']};
  --border-strong: {pal['ink']};

  --font-display: {typo['display']};
  --font-sans: {typo['body']};
  --font-mono: {typo['mono']};
  --tracking-display: {typo['headline_tracking']};
  --radius-base: {layout['border_radius']};
  --safe-margin-pct: {layout['safe_margin_pct']}%;
}}

.xhigh-grid-surface {{
  {grid_css}
}}

.xhigh-accent-pill {{
  background: var(--accent-pill-bg);
  color: var(--accent-ink);
  padding: 0 0.22em;
}}

.xhigh-accent-text {{
  color: var(--accent-text-safe);
}}
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Universal Reference / Template Lock Engine emitting style_lock.json + WCAG-safe design_tokens.css."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--template", help="Preset template name: editorial-grid | swiss-dark | bold-magazine | clean-saas")
    group.add_argument("--ref", help="Reference image (.png/.jpg/.webp), HTML file, directory, URL, or existing style_lock.json")
    group.add_argument("--from-css", help="Extract tokens directly from a CSS/SCSS file")
    parser.add_argument("--out", default="style_lock.json", help="Output style_lock.json path (default: style_lock.json)")
    parser.add_argument("--emit-css", default=None, help="Optional output path for generated design_tokens.css")
    parser.add_argument("--json", action="store_true", help="Print style_lock JSON to stdout")
    args = parser.parse_args()

    try:
        if args.template:
            lock, src_file = load_preset(args.template.strip())
            if src_file:
                print(f"[INFO] Loaded preset '{args.template}' from {src_file}", file=sys.stderr)
        elif args.from_css:
            css_path = pathlib.Path(args.from_css).expanduser().resolve()
            if not css_path.is_file():
                raise FileNotFoundError(f"CSS file not found: {css_path}")
            lock = extract_from_markup(css_path.read_text(encoding="utf-8", errors="ignore"), str(css_path), "css")
        else:
            raw_ref = args.ref.strip()
            if raw_ref.startswith(("http://", "https://")):
                html = fetch_url_text(raw_ref)
                lock = extract_from_markup(html, raw_ref, "url")
            else:
                ref_path = pathlib.Path(raw_ref).expanduser().resolve()
                if not ref_path.exists():
                    raise FileNotFoundError(f"Reference path not found: {ref_path}")
                if ref_path.is_dir():
                    lock = extract_from_directory(ref_path)
                elif ref_path.suffix.lower() in IMAGE_EXTS:
                    lock = extract_from_image(ref_path)
                elif ref_path.suffix.lower() in HTML_EXTS:
                    lock = extract_from_markup(ref_path.read_text(encoding="utf-8", errors="ignore"), str(ref_path), "html")
                elif ref_path.suffix.lower() in CSS_EXTS:
                    lock = extract_from_markup(ref_path.read_text(encoding="utf-8", errors="ignore"), str(ref_path), "css")
                elif ref_path.suffix.lower() == ".json":
                    lock = json.loads(ref_path.read_text(encoding="utf-8"))
                    lock["version"] = "3.1"
                    lock = finalize_wcag(lock)
                else:
                    raise ValueError(f"Unsupported reference file type: {ref_path.suffix}")
    except Exception as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    out_path = pathlib.Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")

    css_path_out: pathlib.Path | None = None
    if args.emit_css:
        css_path_out = pathlib.Path(args.emit_css).expanduser().resolve()
        css_path_out.parent.mkdir(parents=True, exist_ok=True)
        css_path_out.write_text(emit_tokens_css(lock), encoding="utf-8")

    if args.json:
        print(json.dumps(lock, indent=2))
    else:
        wcag = lock["wcag"]
        print(
            f"[PASS] style_lock.json -> {out_path} | mode={lock['theme_mode']} | "
            f"bg={lock['palette']['bg']} ink={lock['palette']['ink']} accent={lock['palette']['accent']} "
            f"safe_accent_text={lock['palette']['accent_text_safe']} "
            f"(raw_ratio={wcag['accent_on_bg_ratio']}:1, allowed={wcag['raw_accent_text_allowed']})"
        )
        if css_path_out:
            print(f"[PASS] design_tokens.css -> {css_path_out}")
        if lock.get("visual_reference_checklist"):
            print("Visual Reference Checklist:")
            for item in lock["visual_reference_checklist"]:
                print(f"  - {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
