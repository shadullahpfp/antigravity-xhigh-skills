#!/usr/bin/env node
// Batch carousel renderer with Universal Reference Lock (--ref / --template) and preview.html contact sheet (v3.2).
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'fs';
import { basename, dirname, extname, join, resolve } from 'path';
import { pathToFileURL } from 'url';
import {
  buildStyleLockCss,
  loadPlaywright,
  resolveStyleLock,
  verifyPngArtifact,
  waitForFontsAndPaint,
} from './_resolve_playwright.mjs';
import { PRESETS } from './render_graphic.mjs';

const DECK_THEMES = {
  'editorial-light': {
    bg: '#FAF9F6', contentBg: '#FAF9F6', heroBg: '#F4C430', mastheadBg: '#111113', mastheadInk: '#FFFFFF',
    fg: '#111113', muted: '#4B4B52', surface: '#F2F0EA', border: '#DEDBD2',
    accent: '#F4C430', accentInk: '#111113', accentTextSafe: '#8E6D08', headlineAccent: '#8E6D08',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "Georgia, 'Times New Roman', serif",
    fontBody: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '0px', showGrid: true, slideStyle: 'standard',
  },
  'editorial-grid': {
    bg: '#FAF9F6', contentBg: '#FAF9F6', heroBg: '#F4C430', mastheadBg: '#111113', mastheadInk: '#FFFFFF',
    fg: '#111113', muted: '#4B4B52', surface: '#F2F0EA', border: '#DEDBD2',
    accent: '#F4C430', accentInk: '#111113', accentTextSafe: '#8E6D08', headlineAccent: '#8E6D08',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "Georgia, 'Times New Roman', serif",
    fontBody: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '0px', showGrid: true, slideStyle: 'standard',
  },
  'swiss-dark': {
    bg: '#0A0A0C', contentBg: '#0A0A0C', heroBg: '#141418', mastheadBg: '#E5FF47', mastheadInk: '#0A0A0C',
    fg: '#F5F5F7', muted: '#A1A1AA', surface: '#141418', border: '#26262E',
    accent: '#E5FF47', accentInk: '#0A0A0C', accentTextSafe: '#E5FF47', headlineAccent: '#E5FF47',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "'Space Grotesk', 'Helvetica Neue', sans-serif",
    fontBody: "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '0px', showGrid: true, slideStyle: 'standard',
  },
  'bold-magazine': {
    bg: '#FFFFFF', contentBg: '#FFFFFF', heroBg: '#0B0B0C', mastheadBg: '#C73000', mastheadInk: '#FFFFFF',
    fg: '#0B0B0C', muted: '#3F3F46', surface: '#F4F4F5', border: '#111111',
    accent: '#C73000', accentInk: '#FFFFFF', accentTextSafe: '#C73000', headlineAccent: '#C73000',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "'Helvetica Neue', 'Inter', Arial, sans-serif",
    fontBody: "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '0px', showGrid: false, slideStyle: 'standard',
  },
  'clean-saas': {
    bg: '#FFFFFF', contentBg: '#FFFFFF', heroBg: '#1D4ED8', mastheadBg: '#1D4ED8', mastheadInk: '#FFFFFF',
    fg: '#0F172A', muted: '#475569', surface: '#F4F5F7', border: '#CBD5E1',
    accent: '#1D4ED8', accentInk: '#FFFFFF', accentTextSafe: '#1D4ED8', headlineAccent: '#1D4ED8',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontBody: "'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '6px', showGrid: false, slideStyle: 'standard',
  },
  'sky-editorial': {
    bg: '#F7F9FC', contentBg: '#F7F9FC', heroBg: '#54A8E8', mastheadBg: '#1565D8', mastheadInk: '#FFFFFF',
    fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#D7E2EE',
    accent: '#54A8E8', accentInk: '#111113', accentTextSafe: '#1565D8', headlineAccent: '#1565D8',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontBody: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '16px', showGrid: true, slideStyle: 'creator-editorial',
  },
  'cobalt-studio': {
    bg: '#F6F4EE', contentBg: '#F6F4EE', heroBg: '#0E46C7', mastheadBg: '#0E46C7', mastheadInk: '#FFFFFF',
    fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#DCD8CE',
    accent: '#0E46C7', accentInk: '#FFFFFF', accentTextSafe: '#0E46C7', headlineAccent: '#0E46C7',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontBody: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '16px', showGrid: true, slideStyle: 'creator-editorial',
  },
  'emerald-creator': {
    bg: '#F5F8F7', contentBg: '#F5F8F7', heroBg: '#159A7D', mastheadBg: '#0D7A63', mastheadInk: '#FFFFFF',
    fg: '#111113', muted: '#45504D', surface: '#FFFFFF', border: '#D4E2DE',
    accent: '#159A7D', accentInk: '#111113', accentTextSafe: '#0D7A63', headlineAccent: '#0D7A63',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontBody: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '16px', showGrid: true, slideStyle: 'creator-editorial',
  },
  'offwhite-electric': {
    bg: '#F2F1EC', contentBg: '#F2F1EC', heroBg: '#1463FF', mastheadBg: '#1463FF', mastheadInk: '#FFFFFF',
    fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#D8D6CF',
    accent: '#1463FF', accentInk: '#FFFFFF', accentTextSafe: '#0F52D6', headlineAccent: '#1463FF',
    fontMasthead: "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
    fontDisplay: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontBody: "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif",
    fontMono: "'JetBrains Mono', 'SFMono-Regular', Menlo, monospace",
    radius: '16px', showGrid: false, slideStyle: 'creator-editorial',
  },
};

function printHelp() {
  console.log(`Usage: node render_carousel.mjs [options]

Options:
  --slides-dir <dir>    Directory containing ordered *.html slide files
  --deck <deck.json>    JSON deck file: { "slides": ["s1.html", ...] } OR structured slide objects
  --out-dir <dir>       Output directory for rendered PNGs + preview.html (required)
  --preset <name>       Canvas preset: ${Object.keys(PRESETS).join(' | ')} (default: ig-portrait)
  --scale <1|2|3>       Device scale factor (default: 2)
  --ref <path|url>      Universal reference (image, HTML, CSS, URL, dir, or style_lock.json)
  --template <preset>   Preset kit: editorial-grid | swiss-dark | bold-magazine | clean-saas |
                        sky-editorial | cobalt-studio | emerald-creator | offwhite-electric
  --min-bytes <n>       Minimum byte size per PNG (default: 20480)
  --help, -h            Show this help and exit

Locks palette, smart hero/content surface separation, and typography across every slide.`);
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function formatTwoColorTitle(rawTitle, accentWord, accentColor) {
  const titleStr = String(rawTitle ?? '');
  if (titleStr.includes('[[') && titleStr.includes(']]')) {
    return escapeHtml(titleStr).replace(/\[\[(.+?)\]\]/g, `<span style="color:${accentColor};">$1</span>`);
  }
  if (accentWord) {
    const idx = titleStr.indexOf(accentWord);
    if (idx !== -1) {
      const before = escapeHtml(titleStr.slice(0, idx));
      const mid = escapeHtml(accentWord);
      const after = escapeHtml(titleStr.slice(idx + accentWord.length));
      return `${before}<span style="color:${accentColor};">${mid}</span>${after}`;
    }
  }
  const words = titleStr.trim().split(/\s+/);
  if (words.length >= 4) {
    const lead = escapeHtml(words.slice(0, -2).join(' '));
    const tail = escapeHtml(words.slice(-2).join(' '));
    return `${lead} <span style="color:${accentColor};">${tail}</span>`;
  }
  return escapeHtml(titleStr);
}

function resolveSlideTheme(slide, lockedStyle) {
  if (lockedStyle && !slide.theme) {
    const p = lockedStyle.palette;
    const t = lockedStyle.typography;
    const l = lockedStyle.layout;
    return {
      bg: p.content_bg || p.bg,
      contentBg: p.content_bg || p.bg,
      heroBg: p.hero_bg || p.accent,
      mastheadBg: p.masthead_pill_bg || p.hero_bg || p.accent,
      mastheadInk: p.masthead_pill_ink || '#FFFFFF',
      fg: p.ink,
      muted: p.muted,
      surface: p.surface,
      border: p.border,
      accent: p.accent,
      accentInk: p.accent_ink,
      accentTextSafe: p.accent_text_safe || p.ink,
      headlineAccent: p.headline_accent || p.accent_text_safe || p.ink,
      fontMasthead: t.masthead || "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif",
      fontDisplay: t.headline || t.display,
      fontBody: t.headline || t.body,
      fontMono: t.mono,
      radius: l.border_radius || '0px',
      showGrid: l.grid_overlay !== false,
      slideStyle: l.slide_style || 'standard',
    };
  }
  const requested = slide.theme || (lockedStyle ? lockedStyle.source_ref : 'editorial-light');
  return DECK_THEMES[requested] || DECK_THEMES['editorial-light'];
}

function buildHtmlFromSlideObject(slide, index, total, preset, lockedStyle) {
  const counter = `${String(index + 1).padStart(2, '0')} / ${String(total).padStart(2, '0')}`;
  const kicker = escapeHtml(slide.kicker || 'STUDIO BRIEF');
  const mastheadText = escapeHtml(slide.masthead || kicker);
  const rawTitle = slide.title || `Slide ${index + 1}`;
  const titleEsc = escapeHtml(rawTitle);
  const body = escapeHtml(slide.body || '');
  const metric = escapeHtml(slide.metric || counter);
  const metricLabel = escapeHtml(slide.metricLabel || 'SPEC INDEX');
  const footer = escapeHtml(slide.footer || 'ANTIGRAVITY STUDIO V3.2');
  const th = resolveSlideTheme(slide, lockedStyle);

  const isCreatorCover = th.slideStyle === 'creator-editorial' && (index === 0 || slide.layout === 'cover');
  const isCreatorInner = th.slideStyle === 'creator-editorial' && !isCreatorCover;

  const bullets = Array.isArray(slide.bullets) ? slide.bullets : [];
  const bulletMarkup = bullets.length
    ? `<ul style="list-style:none;padding:0;margin:28px 0 0;display:grid;gap:16px;">${bullets
        .map(
          (b, bi) =>
            `<li style="display:flex;gap:18px;align-items:baseline;border-top:1px solid ${th.border};padding-top:16px;font-size:26px;line-height:1.35;color:${th.fg};"><span style="font-family:${th.fontMono};font-size:20px;color:${th.accentTextSafe};font-weight:700;">0${bi + 1}</span><span>${escapeHtml(b)}</span></li>`
        )
        .join('')}</ul>`
    : '';

  if (isCreatorCover) {
    const headlineHtml = formatTwoColorTitle(rawTitle, slide.accentWord, th.headlineAccent);
    const isOffwhite = (lockedStyle?.source_ref === 'offwhite-electric') || slide.theme === 'offwhite-electric';
    if (isOffwhite) {
      return `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>${titleEsc}</title></head>
<body style="margin:0;padding:0;width:${preset.width}px;height:${preset.height}px;overflow:hidden;background:${th.contentBg};color:${th.fg};font-family:${th.fontBody};">
  <div style="width:100%;height:100%;padding:54px 64px 50px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;">
    <header style="display:flex;justify-content:space-between;align-items:center;border-bottom:2.5px solid ${th.fg};padding-bottom:18px;">
      <span style="padding:8px 18px;border-radius:10px;background:${th.fg};color:#FFFFFF;font-family:${th.fontMono};font-size:16px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;">${kicker}</span>
      <span style="padding:8px 18px;border-radius:10px;background:${th.heroBg};color:#FFFFFF;font-family:${th.fontMono};font-size:16px;font-weight:800;">${counter}</span>
    </header>
    <div>
      <div style="font-family:${th.fontMasthead};font-size:112px;line-height:0.9;text-transform:uppercase;color:${th.heroBg};letter-spacing:0.01em;">${mastheadText}</div>
      <div style="margin-top:26px;display:grid;grid-template-columns:1.25fr 1fr;gap:20px;">
        <div style="background:${th.fg};color:#FFFFFF;border-radius:18px;padding:28px;display:flex;flex-direction:column;justify-content:space-between;">
          <div style="font-family:${th.fontMono};font-size:14px;font-weight:700;letter-spacing:0.1em;opacity:0.86;">${metricLabel}</div>
          <div style="font-family:${th.fontMasthead};font-size:80px;line-height:0.96;margin-top:12px;">${metric}</div>
        </div>
        <div style="background:#FFFFFF;border:2px solid ${th.fg};border-radius:18px;padding:26px;box-shadow:0 12px 28px rgba(17,17,19,0.08);">
          <div style="font-family:${th.fontMono};font-size:14px;font-weight:700;color:${th.headlineAccent};">VERIFIED LOCK</div>
          <div style="margin-top:10px;font-size:24px;font-weight:800;line-height:1.25;color:${th.fg};">Off-White + Electric Blue Studio</div>
        </div>
      </div>
      <div style="margin-top:24px;background:#FFFFFF;border:2px solid ${th.fg};border-radius:18px;padding:30px 32px;">
        <h1 style="margin:0;font-family:${th.fontBody};font-size:66px;line-height:1.05;font-weight:800;letter-spacing:-0.035em;">${headlineHtml}</h1>
        ${body ? `<p style="margin:16px 0 0;font-size:25px;line-height:1.42;color:${th.muted};">${body}</p>` : ''}
        ${bulletMarkup}
      </div>
    </div>
    <footer style="border-top:2px solid ${th.fg};padding-top:18px;display:flex;justify-content:space-between;align-items:center;font-family:${th.fontMono};font-size:17px;font-weight:700;">
      <span>${footer}</span>
      <span style="padding:10px 20px;border-radius:10px;background:${th.heroBg};color:#FFFFFF;">SWIPE →</span>
    </footer>
  </div>
</body></html>`;
    }

    return `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>${titleEsc}</title></head>
<body style="margin:0;padding:0;width:${preset.width}px;height:${preset.height}px;overflow:hidden;background:${th.contentBg};color:${th.fg};font-family:${th.fontBody};">
  <div style="width:100%;height:100%;display:flex;flex-direction:column;">
    <section style="background:${th.heroBg};padding:48px 64px 44px;display:flex;flex-direction:column;gap:24px;border-bottom:3px solid ${th.fg};">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <span style="padding:8px 18px;border-radius:999px;background:#FFFFFF;color:${th.fg};border:1.5px solid ${th.fg};font-family:${th.fontMono};font-size:16px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;">${kicker}</span>
        <span style="padding:8px 18px;border-radius:10px;background:${th.mastheadBg};color:${th.mastheadInk};border:1.5px solid ${th.fg};font-family:${th.fontMono};font-size:16px;font-weight:800;">${counter}</span>
      </div>
      <div style="background:${th.mastheadBg};color:${th.mastheadInk};padding:20px 28px;border-radius:16px;border:2px solid ${th.fg};box-shadow:0 12px 28px rgba(17,17,19,0.16);">
        <div style="font-family:${th.fontMasthead};font-size:96px;line-height:0.92;letter-spacing:0.02em;text-transform:uppercase;text-align:center;">${mastheadText}</div>
      </div>
      <div style="display:grid;grid-template-columns:1.3fr 1fr;gap:20px;">
        <div style="background:#FFFFFF;color:${th.fg};border:2px solid ${th.fg};border-radius:16px;padding:24px 26px;box-shadow:0 12px 28px rgba(17,17,19,0.12);">
          <div style="font-family:${th.fontMono};font-size:14px;font-weight:700;color:${th.headlineAccent};letter-spacing:0.08em;">${metricLabel}</div>
          <div style="margin-top:8px;font-size:52px;font-weight:800;letter-spacing:-0.03em;color:${th.fg};">${metric}</div>
        </div>
        <div style="background:#FFFFFF;color:${th.fg};border:2px solid ${th.fg};border-radius:16px;padding:24px;box-shadow:0 12px 28px rgba(17,17,19,0.12);display:flex;flex-direction:column;justify-content:center;">
          <div style="font-family:${th.fontMono};font-size:14px;font-weight:700;color:${th.headlineAccent};">SURFACE LOCK</div>
          <div style="margin-top:6px;font-size:21px;font-weight:800;">Clean Inner Body</div>
        </div>
      </div>
    </section>
    <main style="flex:1;padding:48px 64px 44px;display:flex;flex-direction:column;justify-content:space-between;background:${th.contentBg};">
      <div>
        <h1 style="margin:0;font-family:${th.fontBody};font-size:70px;line-height:1.04;font-weight:800;letter-spacing:-0.035em;color:${th.fg};">${headlineHtml}</h1>
        ${body ? `<p style="margin:18px 0 0;font-size:28px;line-height:1.44;color:${th.muted};max-width:880px;">${body}</p>` : ''}
        ${bulletMarkup}
      </div>
      <footer style="border-top:2px solid ${th.fg};padding-top:18px;display:flex;justify-content:space-between;align-items:center;font-family:${th.fontMono};font-size:17px;font-weight:700;text-transform:uppercase;">
        <span>${footer}</span>
        <span style="padding:10px 20px;border-radius:10px;background:${th.mastheadBg};color:${th.mastheadInk};">SWIPE →</span>
      </footer>
    </main>
  </div>
</body></html>`;
  }

  if (isCreatorInner) {
    const headlineHtml = formatTwoColorTitle(rawTitle, slide.accentWord, th.headlineAccent);
    return `<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>${titleEsc}</title></head>
<body style="margin:0;padding:0;width:${preset.width}px;height:${preset.height}px;overflow:hidden;background:${th.contentBg};color:${th.fg};font-family:${th.fontBody};">
  <div style="width:100%;height:100%;display:flex;flex-direction:column;">
    <div style="height:16px;width:100%;background:${th.heroBg};border-bottom:2px solid ${th.fg};"></div>
    <div style="flex:1;padding:52px 68px 54px;display:flex;flex-direction:column;justify-content:space-between;">
      <header style="display:flex;justify-content:space-between;align-items:center;padding-bottom:22px;border-bottom:2px solid ${th.fg};">
        <span style="padding:9px 22px;border-radius:10px;background:${th.mastheadBg};color:${th.mastheadInk};font-family:${th.fontMasthead};font-size:26px;line-height:1;letter-spacing:0.04em;text-transform:uppercase;">${mastheadText}</span>
        <span style="font-family:${th.fontMono};font-size:18px;font-weight:700;color:${th.muted};">${counter}</span>
      </header>
      <main style="flex:1;display:flex;flex-direction:column;justify-content:center;padding:24px 0;">
        <h1 style="margin:0;font-family:${th.fontBody};font-size:64px;line-height:1.06;font-weight:800;letter-spacing:-0.035em;color:${th.fg};">${headlineHtml}</h1>
        ${body ? `<p style="margin:20px 0 0;font-size:28px;line-height:1.44;color:${th.muted};max-width:880px;">${body}</p>` : ''}
        ${bulletMarkup}
        <div style="margin-top:38px;background:#FFFFFF;border:2px solid ${th.fg};border-radius:18px;padding:28px 32px;display:flex;justify-content:space-between;align-items:center;box-shadow:0 12px 28px rgba(17,17,19,0.08);">
          <div>
            <div style="font-family:${th.fontMono};font-size:15px;font-weight:700;letter-spacing:0.1em;color:${th.headlineAccent};">${metricLabel}</div>
            <div style="margin-top:8px;font-size:50px;font-weight:800;letter-spacing:-0.03em;color:${th.fg};">${metric}</div>
          </div>
          <span style="padding:10px 18px;border-radius:999px;background:${th.contentBg};border:1.5px solid ${th.fg};font-family:${th.fontMono};font-size:15px;font-weight:700;color:${th.accentTextSafe};">VERIFIED AA</span>
        </div>
      </main>
      <footer style="border-top:2px solid ${th.fg};padding-top:20px;display:flex;justify-content:space-between;align-items:center;font-family:${th.fontMono};font-size:17px;font-weight:700;">
        <span>${footer}</span>
        <span style="padding:8px 18px;border-radius:8px;background:${th.mastheadBg};color:${th.mastheadInk};">NEXT →</span>
      </footer>
    </div>
  </div>
</body></html>`;
  }

  const gridStyle = th.showGrid
    ? `background-image:linear-gradient(${th.border} 1px,transparent 1px),linear-gradient(90deg,${th.border} 1px,transparent 1px);background-size:90px 90px;background-position:-1px -1px;`
    : '';

  return `<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>${titleEsc}</title></head>
<body style="margin:0;padding:0;width:${preset.width}px;height:${preset.height}px;overflow:hidden;background:${th.bg};color:${th.fg};font-family:${th.fontBody};box-sizing:border-box;">
  <div style="position:relative;width:100%;height:100%;padding:76px 76px 68px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;${gridStyle}">
    <div style="position:absolute;inset:0;background:${th.bg};opacity:${th.showGrid ? '0.68' : '0'};pointer-events:none;"></div>
    <header style="position:relative;z-index:2;display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid ${th.fg};padding-bottom:24px;">
      <span style="display:inline-flex;align-items:center;gap:12px;font-family:${th.fontMono};font-size:20px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:${th.fg};">
        <span style="display:inline-block;width:14px;height:14px;background:${th.accent};border:1px solid ${th.fg};"></span>
        ${kicker}
      </span>
      <span style="font-family:${th.fontMono};font-size:20px;font-weight:700;padding:8px 16px;background:${th.accent};color:${th.accentInk};border:1px solid ${th.fg};border-radius:${th.radius};">${counter}</span>
    </header>
    <main style="position:relative;z-index:2;flex:1;display:flex;flex-direction:column;justify-content:center;padding:48px 0;">
      <h1 style="margin:0;font-family:${th.fontDisplay};font-size:88px;line-height:1.02;letter-spacing:-0.03em;font-weight:700;max-width:920px;color:${th.fg};">${titleEsc}</h1>
      ${body ? `<p style="margin:34px 0 0;font-size:32px;line-height:1.45;color:${th.muted};max-width:860px;">${body}</p>` : ''}
      ${bulletMarkup}
      <div style="margin-top:52px;padding:30px 36px;background:${th.surface};border:1.5px solid ${th.border};border-radius:${th.radius};display:flex;align-items:center;justify-content:space-between;">
        <div>
          <div style="font-family:${th.fontMono};font-size:16px;letter-spacing:0.14em;color:${th.muted};text-transform:uppercase;">${metricLabel}</div>
          <div style="margin-top:6px;font-size:52px;font-weight:800;letter-spacing:-0.03em;color:${th.fg};">${metric}</div>
        </div>
        <svg width="240" height="84" viewBox="0 0 240 84" fill="none" aria-hidden="true">
          <rect x="2" y="2" width="236" height="80" stroke="${th.border}" stroke-width="2"/>
          <path d="M18 64 L68 48 L112 56 L166 24 L222 18" stroke="${th.fg}" stroke-width="4" stroke-linecap="square"/>
          <circle cx="166" cy="24" r="7" fill="${th.accent}" stroke="${th.fg}" stroke-width="3"/>
          <circle cx="222" cy="18" r="7" fill="${th.accent}" stroke="${th.fg}" stroke-width="3"/>
        </svg>
      </div>
    </main>
    <footer style="position:relative;z-index:2;border-top:1px solid ${th.border};padding-top:22px;display:flex;justify-content:space-between;align-items:center;font-family:${th.fontMono};font-size:18px;letter-spacing:0.08em;color:${th.muted};text-transform:uppercase;">
      <span>${footer}</span>
      <span style="color:${th.fg};font-weight:700;">SWIPE →</span>
    </footer>
  </div>
</body>
</html>`;
}

function buildPreviewHtml(items, preset, scale, lockInfo) {
  const cards = items
    .map(
      (it, idx) => `
      <figure class="card">
        <div class="meta"><span>SLIDE ${String(idx + 1).padStart(2, '0')}</span><span>${it.width}×${it.height}px · ${(it.bytes / 1024).toFixed(1)} KB</span></div>
        <a href="${escapeHtml(it.fileName)}" target="_blank"><img src="${escapeHtml(it.fileName)}" alt="Slide ${idx + 1}" loading="lazy"></a>
        <figcaption>${escapeHtml(it.source)}</figcaption>
      </figure>`
    )
    .join('\n');
  const lockBadge = lockInfo ? ` · LOCK: ${escapeHtml(lockInfo)}` : '';
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Carousel Contact Sheet (${items.length} slides)</title>
<style>
  body{margin:0;padding:40px 48px;background:#FAF9F6;color:#111113;font-family:-apple-system,BlinkMacSystemFont,'Helvetica Neue',sans-serif;}
  header{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #111113;padding-bottom:16px;margin-bottom:32px;gap:16px;flex-wrap:wrap;}
  h1{margin:0;font-family:Georgia,serif;font-size:36px;letter-spacing:-0.02em;}
  .badge{font-family:monospace;font-size:13px;background:#F4C430;border:1px solid #111113;padding:6px 12px;font-weight:700;}
  .grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:28px;}
  .card{margin:0;background:#FFFFFF;border:1px solid #DEDBD2;padding:14px;}
  .meta{display:flex;justify-content:space-between;font-family:monospace;font-size:11px;color:#4B4B52;margin-bottom:10px;}
  .card img{display:block;width:100%;height:auto;border:1px solid #E8E5DC;}
  figcaption{margin-top:10px;font-family:monospace;font-size:12px;color:#4B4B52;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
</style>
</head>
<body>
  <header>
    <h1>Carousel Export Preview</h1>
    <span class="badge">${items.length} SLIDES · ${preset.width}×${preset.height} @${scale}x${lockBadge}</span>
  </header>
  <section class="grid">${cards}</section>
</body>
</html>`;
}

async function main() {
  const args = process.argv.slice(2);
  if (args.includes('--help') || args.includes('-h')) {
    printHelp();
    process.exit(0);
  }
  const getArg = (flag) => {
    const idx = args.indexOf(flag);
    return idx !== -1 && idx + 1 < args.length ? args[idx + 1] : null;
  };
  const slidesDir = getArg('--slides-dir');
  const deckPath = getArg('--deck');
  const outDirArg = getArg('--out-dir');
  const presetName = getArg('--preset') || 'ig-portrait';
  const scale = Number(getArg('--scale') || '2');
  const refArg = getArg('--ref');
  const tplArg = getArg('--template');
  const minBytes = Number(getArg('--min-bytes') || '20480');

  const preset = PRESETS[presetName];
  if (!preset) throw new Error(`Unknown preset '${presetName}'`);
  if (![1, 2, 3].includes(scale)) throw new Error(`Invalid scale '${scale}'`);
  if (!outDirArg) throw new Error('--out-dir <dir> is required');
  if (Boolean(slidesDir) === Boolean(deckPath)) {
    throw new Error('Provide exactly one of --slides-dir <dir> or --deck <deck.json>');
  }
  if (refArg && tplArg) throw new Error('Use either --ref or --template, not both');

  const styleBundle = resolveStyleLock({ ref: refArg, template: tplArg });
  const outDir = resolve(outDirArg);
  mkdirSync(outDir, { recursive: true });

  const jobs = [];
  if (slidesDir) {
    const absDir = resolve(slidesDir);
    if (!existsSync(absDir)) throw new Error(`Slides directory not found: ${absDir}`);
    const htmlFiles = readdirSync(absDir).filter((f) => extname(f).toLowerCase() === '.html').sort();
    if (!htmlFiles.length) throw new Error(`No .html files found in ${absDir}`);
    htmlFiles.forEach((f, idx) => {
      jobs.push({
        type: 'file',
        htmlPath: join(absDir, f),
        outName: `slide_${String(idx + 1).padStart(2, '0')}.png`,
        source: f,
      });
    });
  } else {
    const absDeck = resolve(deckPath);
    if (!existsSync(absDeck)) throw new Error(`Deck JSON not found: ${absDeck}`);
    const deck = JSON.parse(readFileSync(absDeck, 'utf8'));
    const slides = Array.isArray(deck) ? deck : deck.slides;
    if (!Array.isArray(slides) || slides.length === 0) {
      throw new Error('deck.json must contain a non-empty "slides" array');
    }
    const baseDir = dirname(absDeck);
    slides.forEach((entry, idx) => {
      const outName = `slide_${String(idx + 1).padStart(2, '0')}.png`;
      if (typeof entry === 'string') {
        const htmlPath = resolve(baseDir, entry);
        if (!existsSync(htmlPath)) throw new Error(`Slide file referenced in deck.json missing: ${htmlPath}`);
        jobs.push({ type: 'file', htmlPath, outName, source: basename(htmlPath) });
      } else if (entry && typeof entry === 'object') {
        jobs.push({
          type: 'html',
          html: buildHtmlFromSlideObject(entry, idx, slides.length, preset, styleBundle ? styleBundle.lock : null),
          outName,
          source: entry.title || `slide_${idx + 1}`,
        });
      } else {
        throw new Error(`Invalid slide entry at index ${idx}`);
      }
    });
  }

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    const context = await browser.newContext({
      viewport: { width: preset.width, height: preset.height },
      deviceScaleFactor: scale,
      reducedMotion: 'reduce',
    });
    const page = await context.newPage();

    for (const job of jobs) {
      if (job.type === 'file') {
        await page.goto(pathToFileURL(job.htmlPath).href, { waitUntil: 'load', timeout: 25000 });
        if (styleBundle) {
          await page.addStyleTag({ content: buildStyleLockCss(styleBundle.lock) });
        }
      } else {
        await page.setContent(job.html, { waitUntil: 'load', timeout: 25000 });
      }
      await waitForFontsAndPaint(page, true);
      const outPath = join(outDir, job.outName);
      await page.screenshot({
        path: outPath,
        clip: { x: 0, y: 0, width: preset.width, height: preset.height },
        animations: 'disabled',
      });
      const verified = verifyPngArtifact(outPath, preset.width * scale, preset.height * scale, minBytes);
      results.push({ fileName: job.outName, source: job.source, ...verified });
      console.log(
        `[PASS] ${job.outName} (${verified.width}x${verified.height}px, ${(verified.bytes / 1024).toFixed(1)} KB) <- ${job.source}`
      );
    }
  } finally {
    await browser.close();
  }

  const lockInfo = styleBundle ? `${styleBundle.lock.source_type}:${styleBundle.lock.source_ref}` : '';
  const previewPath = join(outDir, 'preview.html');
  writeFileSync(previewPath, buildPreviewHtml(results, preset, scale, lockInfo), 'utf8');
  console.log(`[PASS] Contact sheet written -> ${previewPath} (${results.length} slides)`);
}

main().catch((err) => {
  console.error(`[FAIL] ${err.message}`);
  process.exit(1);
});
