#!/usr/bin/env node
// Batch carousel renderer with Universal Reference Lock (--ref / --template) and preview.html contact sheet (v3.1).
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

function printHelp() {
  console.log(`Usage: node render_carousel.mjs [options]

Options:
  --slides-dir <dir>    Directory containing ordered *.html slide files
  --deck <deck.json>    JSON deck file: { "slides": ["s1.html", ...] } OR structured slide objects
  --out-dir <dir>       Output directory for rendered PNGs + preview.html (required)
  --preset <name>       Canvas preset: ${Object.keys(PRESETS).join(' | ')} (default: ig-portrait)
  --scale <1|2|3>       Device scale factor (default: 2)
  --ref <path|url>      Universal reference (image, HTML, CSS, URL, dir, or style_lock.json)
  --template <preset>   Preset kit name: editorial-grid | swiss-dark | bold-magazine | clean-saas
  --min-bytes <n>       Minimum byte size per PNG (default: 20480)
  --help, -h            Show this help and exit

Locks palette, typography, and WCAG-safe accents across every slide and generates preview.html.`);
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function buildHtmlFromSlideObject(slide, index, total, preset, lockedStyle) {
  const counter = `${String(index + 1).padStart(2, '0')} / ${String(total).padStart(2, '0')}`;
  const kicker = escapeHtml(slide.kicker || 'STUDIO BRIEF');
  const title = escapeHtml(slide.title || `Slide ${index + 1}`);
  const body = escapeHtml(slide.body || '');
  const metric = escapeHtml(slide.metric || counter);
  const metricLabel = escapeHtml(slide.metricLabel || 'SPEC INDEX');
  const footer = escapeHtml(slide.footer || 'ANTIGRAVITY STUDIO V3.1');

  let bg, fg, muted, surface, border, accent, accentInk, accentTextSafe, fontDisplay, fontBody, fontMono, radius, showGrid;
  if (lockedStyle && !slide.theme) {
    const p = lockedStyle.palette;
    const t = lockedStyle.typography;
    const l = lockedStyle.layout;
    bg = p.bg;
    fg = p.ink;
    muted = p.muted;
    surface = p.surface;
    border = p.border;
    accent = p.accent;
    accentInk = p.accent_ink;
    accentTextSafe = p.accent_text_safe || p.ink;
    fontDisplay = t.display;
    fontBody = t.body;
    fontMono = t.mono;
    radius = l.border_radius || '0px';
    showGrid = l.grid_overlay !== false;
  } else {
    const theme = slide.theme || (lockedStyle ? lockedStyle.theme_mode : 'editorial-light');
    const isDark = theme === 'swiss-dark' || theme === 'dark';
    const isMono = theme === 'monochrome' || theme === 'bold-magazine';
    bg = isDark ? '#0A0A0C' : isMono ? '#FFFFFF' : '#FAF9F6';
    fg = isDark ? '#F5F5F7' : '#111113';
    muted = isDark ? '#A1A1AA' : '#4B4B52';
    surface = isDark ? '#141418' : isMono ? '#F4F4F5' : '#F2F0EA';
    border = isDark ? '#26262E' : isMono ? '#111111' : '#DEDBD2';
    accent = isDark ? '#E5FF47' : isMono ? '#E63900' : '#F4C430';
    accentInk = isMono ? '#FFFFFF' : '#111113';
    accentTextSafe = isDark ? '#E5FF47' : isMono ? '#C73000' : '#8E6D08';
    fontDisplay = "Georgia, 'Times New Roman', serif";
    fontBody = "-apple-system, BlinkMacSystemFont, 'Helvetica Neue', Inter, sans-serif";
    fontMono = "'SFMono-Regular', Menlo, monospace";
    radius = '0px';
    showGrid = !isMono;
  }

  const gridStyle = showGrid
    ? `background-image:linear-gradient(${border} 1px,transparent 1px),linear-gradient(90deg,${border} 1px,transparent 1px);background-size:90px 90px;background-position:-1px -1px;`
    : '';

  const bullets = Array.isArray(slide.bullets) ? slide.bullets : [];
  const bulletMarkup = bullets.length
    ? `<ul style="list-style:none;padding:0;margin:32px 0 0;display:grid;gap:18px;">${bullets
        .map(
          (b, bi) =>
            `<li style="display:flex;gap:18px;align-items:baseline;border-top:1px solid ${border};padding-top:18px;font-size:28px;line-height:1.35;color:${fg};"><span style="font-family:${fontMono};font-size:20px;color:${accentTextSafe};font-weight:700;">0${bi + 1}</span><span>${escapeHtml(b)}</span></li>`
        )
        .join('')}</ul>`
    : '';

  return `<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>${title}</title></head>
<body style="margin:0;padding:0;width:${preset.width}px;height:${preset.height}px;overflow:hidden;background:${bg};color:${fg};font-family:${fontBody};box-sizing:border-box;">
  <div style="position:relative;width:100%;height:100%;padding:76px 76px 68px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:space-between;${gridStyle}">
    <div style="position:absolute;inset:0;background:${bg};opacity:${showGrid ? '0.68' : '0'};pointer-events:none;"></div>
    <header style="position:relative;z-index:2;display:flex;justify-content:space-between;align-items:center;border-bottom:2px solid ${fg};padding-bottom:24px;">
      <span style="display:inline-flex;align-items:center;gap:12px;font-family:${fontMono};font-size:20px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;color:${fg};">
        <span style="display:inline-block;width:14px;height:14px;background:${accent};border:1px solid ${fg};"></span>
        ${kicker}
      </span>
      <span style="font-family:${fontMono};font-size:20px;font-weight:700;padding:8px 16px;background:${accent};color:${accentInk};border:1px solid ${fg};border-radius:${radius};">${counter}</span>
    </header>
    <main style="position:relative;z-index:2;flex:1;display:flex;flex-direction:column;justify-content:center;padding:48px 0;">
      <h1 style="margin:0;font-family:${fontDisplay};font-size:88px;line-height:1.02;letter-spacing:-0.03em;font-weight:700;max-width:920px;color:${fg};">${title}</h1>
      ${body ? `<p style="margin:34px 0 0;font-size:32px;line-height:1.45;color:${muted};max-width:860px;">${body}</p>` : ''}
      ${bulletMarkup}
      <div style="margin-top:52px;padding:30px 36px;background:${surface};border:1.5px solid ${border};border-radius:${radius};display:flex;align-items:center;justify-content:space-between;">
        <div>
          <div style="font-family:${fontMono};font-size:16px;letter-spacing:0.14em;color:${muted};text-transform:uppercase;">${metricLabel}</div>
          <div style="margin-top:6px;font-size:52px;font-weight:800;letter-spacing:-0.03em;color:${fg};">${metric}</div>
        </div>
        <svg width="240" height="84" viewBox="0 0 240 84" fill="none" aria-hidden="true">
          <rect x="2" y="2" width="236" height="80" stroke="${border}" stroke-width="2"/>
          <path d="M18 64 L68 48 L112 56 L166 24 L222 18" stroke="${fg}" stroke-width="4" stroke-linecap="square"/>
          <circle cx="166" cy="24" r="7" fill="${accent}" stroke="${fg}" stroke-width="3"/>
          <circle cx="222" cy="18" r="7" fill="${accent}" stroke="${fg}" stroke-width="3"/>
        </svg>
      </div>
    </main>
    <footer style="position:relative;z-index:2;border-top:1px solid ${border};padding-top:22px;display:flex;justify-content:space-between;align-items:center;font-family:${fontMono};font-size:18px;letter-spacing:0.08em;color:${muted};text-transform:uppercase;">
      <span>${footer}</span>
      <span style="color:${fg};font-weight:700;">SWIPE →</span>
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
