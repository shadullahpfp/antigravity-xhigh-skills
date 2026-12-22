#!/usr/bin/env python3
"""Universal Reference / Template Lock Engine (antigravity-xhigh-skills v3.2).

Extracts or loads a canonical style_lock.json + WCAG-safe design_tokens.css from:
  - --template <preset>    Curated presets in sonnet-xhigh-design-craft/templates/presets/
  - --ref <image>          Local PNG/JPG/WEBP dominant palette extraction via FFmpeg/Pillow (zero paid APIs)
  - --ref <html|dir>       CSS custom properties, Google Fonts, palette hexes, layout cues
  - --ref <url>            Public HTTP/HTTPS page fetch (bounded, zero paid APIs)
  - --ref <repo-dir>       Structural convention delegation to opus repo_mapper.py
  - --from-css <css-file>  Direct CSS token extraction

v3.2 Smart Surface Separation:
  When extracting from saturated magazine-style cover images (Sky Blue, Cobalt,
  Emerald, etc.), separates saturated hero/brand bands (`hero_bg`, `masthead_pill_bg`)
  from readable inner content surfaces (`content_bg` / `bg`, `surface`) so inner
  carousel slides, comparison tables, and websites remain crystal clear and WCAG AA safe.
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

SIGNATURE_MASTHEAD_STACK = "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif"
SIGNATURE_HEADLINE_STACK = "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif"
SIGNATURE_MONO_STACK = "'JetBrains Mono', 'SFMono-Regular', Menlo, Monaco, Consolas, monospace"

BUILTIN_PRESETS: dict[str, dict[str, Any]] = {
    "editorial-grid": {
        "theme_mode": "light",
        "palette": {
            "bg": "#FAF9F6",
            "content_bg": "#FAF9F6",
            "hero_bg": "#F4C430",
            "hero_ink": "#111113",
            "masthead_pill_bg": "#111113",
            "masthead_pill_ink": "#FFFFFF",
            "surface": "#F2F0EA",
            "ink": "#111113",
            "muted": "#4B4B52",
            "accent": "#F4C430",
            "accent_ink": "#111113",
            "headline_accent": "#8E6D08",
            "border": "#DEDBD2",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": '"Instrument Serif", "Fraunces", Georgia, "Times New Roman", serif',
            "body": '"Plus Jakarta Sans", "Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": SIGNATURE_MONO_STACK,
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
            "slide_style": "standard",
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
            "content_bg": "#0A0A0C",
            "hero_bg": "#141418",
            "hero_ink": "#F5F5F7",
            "masthead_pill_bg": "#E5FF47",
            "masthead_pill_ink": "#0A0A0C",
            "surface": "#141418",
            "ink": "#F5F5F7",
            "muted": "#A1A1AA",
            "accent": "#E5FF47",
            "accent_ink": "#0A0A0C",
            "headline_accent": "#E5FF47",
            "border": "#26262E",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": '"Space Grotesk", "Syne", "Helvetica Neue", Arial, sans-serif',
            "body": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": SIGNATURE_MONO_STACK,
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
            "slide_style": "standard",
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
            "content_bg": "#FFFFFF",
            "hero_bg": "#0B0B0C",
            "hero_ink": "#FFFFFF",
            "masthead_pill_bg": "#C73000",
            "masthead_pill_ink": "#FFFFFF",
            "surface": "#F4F4F5",
            "ink": "#0B0B0C",
            "muted": "#3F3F46",
            "accent": "#C73000",
            "accent_ink": "#FFFFFF",
            "headline_accent": "#C73000",
            "border": "#111111",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": '"Helvetica Neue", "Inter", Arial, sans-serif',
            "body": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": SIGNATURE_MONO_STACK,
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
            "slide_style": "standard",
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
            "content_bg": "#FFFFFF",
            "hero_bg": "#1D4ED8",
            "hero_ink": "#FFFFFF",
            "masthead_pill_bg": "#1D4ED8",
            "masthead_pill_ink": "#FFFFFF",
            "surface": "#F4F5F7",
            "ink": "#0F172A",
            "muted": "#475569",
            "accent": "#1D4ED8",
            "accent_ink": "#FFFFFF",
            "headline_accent": "#1D4ED8",
            "border": "#CBD5E1",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "body": '"Inter", -apple-system, BlinkMacSystemFont, "Helvetica Neue", sans-serif',
            "mono": SIGNATURE_MONO_STACK,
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
            "slide_style": "standard",
        },
        "video_sync": {
            "caption_font": "Helvetica Neue",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#60A5FA",
            "motion_theme": "clean-saas",
            "pacing_sec": 3.5,
        },
    },
    "sky-editorial": {
        "theme_mode": "light",
        "palette": {
            "bg": "#F7F9FC",
            "content_bg": "#F7F9FC",
            "hero_bg": "#54A8E8",
            "hero_ink": "#111113",
            "masthead_pill_bg": "#1565D8",
            "masthead_pill_ink": "#FFFFFF",
            "surface": "#FFFFFF",
            "ink": "#111113",
            "muted": "#4B4B52",
            "accent": "#54A8E8",
            "accent_ink": "#111113",
            "headline_accent": "#1565D8",
            "border": "#D7E2EE",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": SIGNATURE_HEADLINE_STACK,
            "body": SIGNATURE_HEADLINE_STACK,
            "mono": SIGNATURE_MONO_STACK,
            "headline_tracking": "-0.035em",
            "highlight_style": "two-color",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": True,
            "border_radius": "16px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 6.5,
            "slide_style": "creator-editorial",
        },
        "video_sync": {
            "caption_font": "Plus Jakarta Sans",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#54A8E8",
            "motion_theme": "sky-editorial",
            "pacing_sec": 3.2,
        },
    },
    "cobalt-studio": {
        "theme_mode": "light",
        "palette": {
            "bg": "#F6F4EE",
            "content_bg": "#F6F4EE",
            "hero_bg": "#0E46C7",
            "hero_ink": "#FFFFFF",
            "masthead_pill_bg": "#0E46C7",
            "masthead_pill_ink": "#FFFFFF",
            "surface": "#FFFFFF",
            "ink": "#111113",
            "muted": "#4B4B52",
            "accent": "#0E46C7",
            "accent_ink": "#FFFFFF",
            "headline_accent": "#0E46C7",
            "border": "#DCD8CE",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": SIGNATURE_HEADLINE_STACK,
            "body": SIGNATURE_HEADLINE_STACK,
            "mono": SIGNATURE_MONO_STACK,
            "headline_tracking": "-0.035em",
            "highlight_style": "two-color",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": True,
            "border_radius": "16px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 6.5,
            "slide_style": "creator-editorial",
        },
        "video_sync": {
            "caption_font": "Plus Jakarta Sans",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#4B8BFF",
            "motion_theme": "cobalt-studio",
            "pacing_sec": 3.2,
        },
    },
    "emerald-creator": {
        "theme_mode": "light",
        "palette": {
            "bg": "#F5F8F7",
            "content_bg": "#F5F8F7",
            "hero_bg": "#159A7D",
            "hero_ink": "#FFFFFF",
            "masthead_pill_bg": "#0D7A63",
            "masthead_pill_ink": "#FFFFFF",
            "surface": "#FFFFFF",
            "ink": "#111113",
            "muted": "#45504D",
            "accent": "#159A7D",
            "accent_ink": "#111113",
            "headline_accent": "#0D7A63",
            "border": "#D4E2DE",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": SIGNATURE_HEADLINE_STACK,
            "body": SIGNATURE_HEADLINE_STACK,
            "mono": SIGNATURE_MONO_STACK,
            "headline_tracking": "-0.035em",
            "highlight_style": "two-color",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": True,
            "border_radius": "16px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 6.5,
            "slide_style": "creator-editorial",
        },
        "video_sync": {
            "caption_font": "Plus Jakarta Sans",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#24C8A3",
            "motion_theme": "emerald-creator",
            "pacing_sec": 3.2,
        },
    },
    "offwhite-electric": {
        "theme_mode": "light",
        "palette": {
            "bg": "#F2F1EC",
            "content_bg": "#F2F1EC",
            "hero_bg": "#1463FF",
            "hero_ink": "#FFFFFF",
            "masthead_pill_bg": "#1463FF",
            "masthead_pill_ink": "#FFFFFF",
            "surface": "#FFFFFF",
            "ink": "#111113",
            "muted": "#4B4B52",
            "accent": "#1463FF",
            "accent_ink": "#FFFFFF",
            "headline_accent": "#1463FF",
            "border": "#D8D6CF",
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": SIGNATURE_HEADLINE_STACK,
            "body": SIGNATURE_HEADLINE_STACK,
            "mono": SIGNATURE_MONO_STACK,
            "headline_tracking": "-0.035em",
            "highlight_style": "two-color",
            "font_links": [],
        },
        "layout": {
            "grid_overlay": False,
            "border_radius": "16px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 6.5,
            "slide_style": "creator-editorial",
        },
        "video_sync": {
            "caption_font": "Plus Jakarta Sans",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": "#4B8BFF",
            "motion_theme": "offwhite-electric",
            "pacing_sec": 3.2,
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


def rgb_to_hex(r: int | float, g: int | float, b: int | float) -> str:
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
    """Shift lightness of fg until WCAG contrast against bg >= min_ratio."""
    if contrast_ratio(fg, bg) >= min_ratio:
        return fg
    r, g, b = hex_to_rgb(fg)
    h, l_val, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    bg_is_light = rel_luminance(bg) >= 0.5
    step = -0.035 if bg_is_light else 0.035
    cur_l = l_val
    for _ in range(30):
        cur_l = max(0.0, min(1.0, cur_l + step))
        nr, ng, nb = colorsys.hls_to_rgb(h, cur_l, s)
        cand = rgb_to_hex(nr * 255, ng * 255, nb * 255)
        if contrast_ratio(cand, bg) >= min_ratio:
            return cand
    return derive_best_ink(bg)


def finalize_wcag(lock: dict[str, Any]) -> dict[str, Any]:
    pal = lock["palette"]
    for key in list(pal.keys()):
        if isinstance(pal[key], str):
            norm = normalize_hex(pal[key])
            if norm:
                pal[key] = norm

    # Ensure smart surface separation tokens always exist
    if not pal.get("content_bg"):
        pal["content_bg"] = pal["bg"]
    else:
        pal["bg"] = pal["content_bg"]

    if not pal.get("hero_bg"):
        pal["hero_bg"] = pal["accent"]
    if not pal.get("hero_ink") or contrast_ratio(pal["hero_ink"], pal["hero_bg"]) < 3.0:
        pal["hero_ink"] = derive_best_ink(pal["hero_bg"])

    if not pal.get("masthead_pill_bg"):
        pal["masthead_pill_bg"] = (
            pal["hero_bg"]
            if contrast_ratio("#FFFFFF", pal["hero_bg"]) >= 4.5
            else derive_safe_text_color(pal["hero_bg"], "#FFFFFF", 4.6)
        )
    if not pal.get("masthead_pill_ink") or contrast_ratio(pal["masthead_pill_ink"], pal["masthead_pill_bg"]) < 4.5:
        pal["masthead_pill_ink"] = derive_best_ink(pal["masthead_pill_bg"])

    # Ensure primary ink and muted ink meet WCAG 4.5:1 on bg (content_bg)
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

    # Two-color headline emphasis token: >= 4.5:1 or explicit >= 3.0:1 display accent
    hl_cand = pal.get("headline_accent") or pal["accent_text_safe"]
    if contrast_ratio(hl_cand, pal["bg"]) < 3.0:
        hl_cand = pal["accent_text_safe"]
    pal["headline_accent"] = hl_cand

    typo = lock.setdefault("typography", {})
    typo.setdefault("masthead", SIGNATURE_MASTHEAD_STACK)
    typo.setdefault("headline", typo.get("body") or SIGNATURE_HEADLINE_STACK)
    typo.setdefault("mono", SIGNATURE_MONO_STACK)

    layout = lock.setdefault("layout", {})
    layout.setdefault("slide_style", "standard")

    lock["wcag"] = {
        "ink_on_bg_ratio": contrast_ratio(pal["ink"], pal["bg"]),
        "muted_on_bg_ratio": contrast_ratio(pal["muted"], pal["bg"]),
        "accent_on_bg_ratio": accent_ratio,
        "accent_text_safe_ratio": contrast_ratio(pal["accent_text_safe"], pal["bg"]),
        "accent_ink_on_accent_ratio": contrast_ratio(pal["accent_ink"], pal["accent"]),
        "raw_accent_text_allowed": raw_allowed,
    }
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
            data["version"] = "3.2"
            data["source_ref"] = name
            data["source_type"] = "preset"
            return finalize_wcag(data), preset_json
    if name in BUILTIN_PRESETS:
        data = json.loads(json.dumps(BUILTIN_PRESETS[name]))
        data["version"] = "3.2"
        data["source_ref"] = name
        data["source_type"] = "preset"
        return finalize_wcag(data), None
    available = sorted(BUILTIN_PRESETS.keys())
    raise ValueError(f"Unknown template preset '{name}'. Available: {', '.join(available)}")


# --------------------------------------------------------------------------- #
# Image dominant palette extractor + Smart Surface Separation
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


def quantize_color(rgb: tuple[int, int, int], step: int = 12) -> tuple[int, int, int]:
    return (
        min(255, (rgb[0] // step) * step + step // 2),
        min(255, (rgb[1] // step) * step + step // 2),
        min(255, (rgb[2] // step) * step + step // 2),
    )


def dominant_cluster_mean(sample_pixels: list[tuple[int, int, int]], step: int = 12) -> tuple[int, int, int]:
    buckets: dict[tuple[int, int, int], list[tuple[int, int, int]]] = collections.defaultdict(list)
    for p in sample_pixels:
        buckets[quantize_color(p, step)].append(p)
    best_bucket = max(buckets.values(), key=len)
    n = len(best_bucket)
    return (
        round(sum(p[0] for p in best_bucket) / n),
        round(sum(p[1] for p in best_bucket) / n),
        round(sum(p[2] for p in best_bucket) / n),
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
    interior_pixels = [
        pixels[y * w + x]
        for y in range(h)
        for x in range(w)
        if 5 <= x < w - 5 and 5 <= y < h - 5
    ] or pixels

    border_rgb = dominant_cluster_mean(border_pixels, step=12)
    border_hex = rgb_to_hex(*border_rgb)
    border_sat = color_saturation(border_rgb)
    border_chroma = max(border_rgb) - min(border_rgb)

    all_bins = collections.Counter(quantize_color(p, 12) for p in pixels)
    is_saturated_cover = border_chroma >= 36 and border_sat >= 0.25

    if is_saturated_cover:
        # Smart Surface Separation: keep saturated brand cover in hero_bg / masthead_pill_bg,
        # never dump bright/deep brand color as full page/table bg.
        hero_bg = border_hex
        hue, _, _ = colorsys.rgb_to_hls(border_rgb[0] / 255.0, border_rgb[1] / 255.0, border_rgb[2] / 255.0)
        hero_lum = rel_luminance(hero_bg)

        dark_neutral = sum(
            1
            for rgb in interior_pixels
            if (max(rgb) - min(rgb)) <= 28 and rel_luminance(rgb_to_hex(*rgb)) <= 0.10
        ) / len(interior_pixels)
        light_neutral = sum(
            1
            for rgb in interior_pixels
            if (max(rgb) - min(rgb)) <= 32 and rel_luminance(rgb_to_hex(*rgb)) >= 0.72
        ) / len(interior_pixels)

        if dark_neutral >= 0.42 and light_neutral < 0.16:
            is_light = False
            theme_mode = "dark"
            content_bg = "#0A0A0C"
            surface_hex = "#141418"
            border_hex_token = "#26262E"
            ink_hex = "#F5F5F7"
            muted_hex = "#A1A1AA"
        else:
            is_light = True
            theme_mode = "light"
            if hue < 0.16 or hue > 0.85:
                content_bg = "#FAF9F6"
            elif 0.59 <= hue <= 0.72 and hero_lum < 0.18:
                content_bg = "#F6F4EE"
            elif 0.40 <= hue < 0.53:
                content_bg = "#F5F8F7"
            else:
                content_bg = "#F7F9FC"
            surface_hex = "#FFFFFF"
            border_hex_token = "#DCE2EA"
            ink_hex = "#111113"
            muted_hex = "#4B4B52"

        bg_hex = content_bg
        accent_hex = hero_bg
        masthead_pill_bg = (
            hero_bg
            if contrast_ratio("#FFFFFF", hero_bg) >= 4.5
            else derive_safe_text_color(hero_bg, "#FFFFFF", 4.6)
        )
        headline_accent = (
            accent_hex
            if contrast_ratio(accent_hex, bg_hex) >= 4.5
            else derive_safe_text_color(accent_hex, bg_hex, 4.6)
        )
        slide_style = "creator-editorial"
    else:
        # Neutral paper/off-white/dark canvas
        bg_hex = border_hex
        content_bg = bg_hex
        bg_lum = rel_luminance(bg_hex)
        is_light = bg_lum >= 0.5

        ink_candidates = [
            (cnt, rgb_to_hex(*rgb))
            for rgb, cnt in all_bins.most_common(40)
            if contrast_ratio(rgb_to_hex(*rgb), bg_hex) >= 4.5
        ]
        ink_hex = ink_candidates[0][1] if ink_candidates else ("#111113" if is_light else "#F5F5F7")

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

        hero_bg = accent_hex if accent_score else ("#0B0B0C" if is_light else "#141418")
        masthead_pill_bg = (
            accent_hex
            if contrast_ratio("#FFFFFF", accent_hex) >= 4.5
            else ("#111113" if is_light else derive_safe_text_color(accent_hex, "#FFFFFF", 4.6))
        )
        headline_accent = (
            accent_hex
            if contrast_ratio(accent_hex, bg_hex) >= 3.0
            else derive_safe_text_color(accent_hex, bg_hex, 4.5)
        )

        br, bg_g, bb = hex_to_rgb(bg_hex)
        delta = 6 if is_light and bg_lum < 0.94 else (-10 if is_light else 14)
        surface_hex = "#FFFFFF" if is_light and bg_lum < 0.94 else rgb_to_hex(br + delta, bg_g + delta, bb + delta)
        border_delta = -32 if is_light else 36
        border_hex_token = rgb_to_hex(br + border_delta, bg_g + border_delta, bb + border_delta)
        muted_hex = "#4B4B52" if is_light else "#A1A1AA"
        slide_style = "creator-editorial" if accent_score and is_light else "standard"

    cap_hl = (
        accent_hex
        if contrast_ratio(accent_hex, "#0A0A0C") >= 4.0
        else "#4B8BFF"
    )

    lock: dict[str, Any] = {
        "version": "3.2",
        "source_ref": str(img_path),
        "source_type": "image",
        "theme_mode": theme_mode,
        "palette": {
            "bg": bg_hex,
            "content_bg": content_bg,
            "hero_bg": hero_bg,
            "hero_ink": derive_best_ink(hero_bg),
            "masthead_pill_bg": masthead_pill_bg,
            "masthead_pill_ink": derive_best_ink(masthead_pill_bg),
            "surface": surface_hex,
            "ink": ink_hex,
            "muted": muted_hex,
            "accent": accent_hex,
            "accent_ink": derive_best_ink(accent_hex),
            "headline_accent": headline_accent,
            "border": border_hex_token,
        },
        "typography": {
            "masthead": SIGNATURE_MASTHEAD_STACK,
            "headline": SIGNATURE_HEADLINE_STACK,
            "display": SIGNATURE_HEADLINE_STACK if slide_style == "creator-editorial" else ('"Instrument Serif", "Fraunces", Georgia, serif' if is_light else '"Space Grotesk", "Helvetica Neue", sans-serif'),
            "body": SIGNATURE_HEADLINE_STACK,
            "mono": SIGNATURE_MONO_STACK,
            "headline_tracking": "-0.035em",
            "highlight_style": "two-color" if slide_style == "creator-editorial" else ("pill" if is_light else "accent-text"),
            "font_links": [],
        },
        "layout": {
            "grid_overlay": True,
            "border_radius": "16px" if slide_style == "creator-editorial" else "0px",
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 6.5,
            "slide_style": slide_style,
        },
        "video_sync": {
            "caption_font": "Plus Jakarta Sans" if slide_style == "creator-editorial" else "Helvetica Neue",
            "caption_primary_hex": "#FFFFFF",
            "caption_highlight_hex": cap_hl,
            "motion_theme": theme_mode,
            "pacing_sec": 3.2,
        },
        "visual_reference_checklist": [
            f"Visually inspect {img_path.name} with read_file/image viewer BEFORE generating final layouts.",
            "Smart Surface Separation active: apply --hero-bg ONLY to Slide 01 cover bands/accents/pills; keep inner slides, dense tables, and body text on readable --content-bg / --bg-elevated.",
            "Match exact masthead weight (--font-masthead Anton/Oswald uppercase) and two-color <span class='accent-word'> emphasis.",
            "Use --masthead-pill-bg with --masthead-pill-ink when white text must clear >= 4.5:1 WCAG AA.",
            "Preserve generous outer safe margins and floating badge hierarchy from the reference.",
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

    bg = pick_var(("--content-bg", "--bg-canvas", "--bg-primary", "--bg", "--background"))
    hero_bg = pick_var(("--hero-bg",))
    masthead_pill_bg = pick_var(("--masthead-pill-bg",))
    headline_accent = pick_var(("--headline-accent",))
    surface = pick_var(("--bg-surface", "--surface", "--card"))
    ink = pick_var(("--ink-primary", "--text-primary", "--foreground", "--ink"))
    muted = pick_var(("--ink-muted", "--text-muted", "--muted"))
    accent = pick_var(("--accent-pill", "--accent", "--brand", "--primary"))
    accent_ink = pick_var(("--accent-ink",))
    border = pick_var(("--border-hairline", "--border-strong", "--border"))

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
    masthead_font = vars_found.get("--font-masthead") or SIGNATURE_MASTHEAD_STACK
    headline_font = vars_found.get("--font-headline") or vars_found.get("--font-sans") or SIGNATURE_HEADLINE_STACK
    display_font = vars_found.get("--font-display") or (font_families[0] if font_families else '"Instrument Serif", Georgia, serif')
    body_font = vars_found.get("--font-sans") or vars_found.get("--font-body") or (font_families[1] if len(font_families) > 1 else '"Inter", -apple-system, sans-serif')
    mono_font = vars_found.get("--font-mono") or SIGNATURE_MONO_STACK

    has_grid = "linear-gradient(" in text.lower() and "background-size" in text.lower()
    radius_m = re.search(r"border-radius\s*:\s*([0-9]+px)", text, re.I)
    border_radius = radius_m.group(1) if radius_m else "0px"
    theme_mode = "light" if is_light else "dark"

    lock: dict[str, Any] = {
        "version": "3.2",
        "source_ref": source_ref,
        "source_type": source_type,
        "theme_mode": theme_mode,
        "palette": {
            "bg": bg,
            "content_bg": bg,
            "hero_bg": hero_bg or accent,
            "hero_ink": derive_best_ink(hero_bg or accent),
            "masthead_pill_bg": masthead_pill_bg or (hero_bg or accent),
            "masthead_pill_ink": derive_best_ink(masthead_pill_bg or hero_bg or accent),
            "surface": surface,
            "ink": ink,
            "muted": muted,
            "accent": accent,
            "accent_ink": accent_ink,
            "headline_accent": headline_accent or accent,
            "border": border,
        },
        "typography": {
            "masthead": masthead_font,
            "headline": headline_font,
            "display": display_font,
            "body": body_font,
            "mono": mono_font,
            "headline_tracking": "-0.035em",
            "highlight_style": "two-color" if hero_bg else ("pill" if is_light else "accent-text"),
            "font_links": font_links,
        },
        "layout": {
            "grid_overlay": has_grid,
            "border_radius": border_radius,
            "header_bar": True,
            "footer_bar": True,
            "safe_margin_pct": 7.0,
            "slide_style": "creator-editorial" if hero_bg else "standard",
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
    req = urllib.request.Request(url, headers={"User-Agent": "antigravity-xhigh-ref-lock/3.2"})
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
    return f"""/* Generated by scripts/ref_lock.py (v3.2)
 * Source: {lock['source_ref']} ({lock['source_type']})
 * Theme Mode: {lock['theme_mode']} | Hero/Content Separated: {pal.get('hero_bg')} -> {pal.get('content_bg', pal['bg'])}
 * Accent WCAG check: {note}
 */
:root {{
  --bg-canvas: {pal['bg']};
  --content-bg: {pal.get('content_bg', pal['bg'])};
  --hero-bg: {pal.get('hero_bg', pal['accent'])};
  --hero-ink: {pal.get('hero_ink', pal['accent_ink'])};
  --masthead-pill-bg: {pal.get('masthead_pill_bg', pal['accent'])};
  --masthead-pill-ink: {pal.get('masthead_pill_ink', '#FFFFFF')};
  --bg-surface: {pal['surface']};
  --bg-elevated: {'#FFFFFF' if lock['theme_mode'] != 'dark' else pal['surface']};
  --ink-primary: {pal['ink']};
  --ink-muted: {pal['muted']};
  --accent: {pal['accent']};
  --accent-pill-bg: {pal['accent']};
  --accent-ink: {pal['accent_ink']};
  --accent-text-safe: {pal['accent_text_safe']};
  --headline-accent: {pal.get('headline_accent', pal['accent_text_safe'])};
  --border-hairline: {pal['border']};
  --border-strong: {pal['ink']};

  --font-masthead: {typo.get('masthead', SIGNATURE_MASTHEAD_STACK)};
  --font-headline: {typo.get('headline', typo['body'])};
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

.accent-word {{
  color: var(--headline-accent);
}}

.masthead-pill {{
  background: var(--masthead-pill-bg);
  color: var(--masthead-pill-ink);
  font-family: var(--font-masthead);
  letter-spacing: 0.04em;
  text-transform: uppercase;
}}

.floating-badge {{
  background: var(--bg-elevated);
  color: var(--ink-primary);
  border: 1.5px solid var(--border-hairline);
  border-radius: 16px;
  box-shadow: 0 14px 32px rgba(17, 17, 19, 0.12), 0 2px 6px rgba(17, 17, 19, 0.06);
}}
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Universal Reference / Template Lock Engine emitting style_lock.json + WCAG-safe design_tokens.css."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--template",
        help=(
            "Preset template name: editorial-grid | swiss-dark | bold-magazine | clean-saas | "
            "sky-editorial | cobalt-studio | emerald-creator | offwhite-electric"
        ),
    )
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
                    lock["version"] = "3.2"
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
        pal = lock["palette"]
        print(
            f"[PASS] style_lock.json -> {out_path} | mode={lock['theme_mode']} | "
            f"hero_bg={pal.get('hero_bg')} content_bg={pal.get('content_bg', pal['bg'])} "
            f"ink={pal['ink']} accent={pal['accent']} headline_accent={pal.get('headline_accent')} "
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
