#!/usr/bin/env node
// High-DPI HTML/CSS/SVG -> PNG graphic renderer with Universal Reference Lock & binary IHDR validation (v3.1).
import { existsSync, mkdirSync } from 'fs';
import { dirname, resolve } from 'path';
import { pathToFileURL } from 'url';
import {
  buildStyleLockCss,
  loadPlaywright,
  resolveStyleLock,
  verifyPngArtifact,
  waitForFontsAndPaint,
} from './_resolve_playwright.mjs';

export const PRESETS = {
  'ig-portrait': { width: 1080, height: 1350, label: 'Instagram 4:5 Portrait Carousel' },
  'ig-reel': { width: 1080, height: 1920, label: 'Instagram/Shorts 9:16 Reel Cover' },
  'yt-thumb': { width: 1280, height: 720, label: 'YouTube 16:9 Thumbnail' },
  'slide': { width: 1920, height: 1080, label: 'Widescreen Presentation Slide' },
  'og-card': { width: 1200, height: 630, label: 'OpenGraph Social Preview Card' },
  'square': { width: 1080, height: 1080, label: 'Square 1:1 Graphic' },
};

function printHelp() {
  console.log(`Usage: node render_graphic.mjs [options]

Options:
  --html <path>         Local HTML file to render (mutually exclusive with --url)
  --url <url>           HTTP/HTTPS URL to render (mutually exclusive with --html)
  --out <png>           Output PNG path (required)
  --preset <name>       Canvas preset: ${Object.keys(PRESETS).join(' | ')} (default: ig-portrait)
  --scale <1|2|3>       Device scale factor (default: 2)
  --ref <path|url>      Universal reference (image, HTML, CSS, URL, dir, or style_lock.json)
  --template <preset>   Preset kit: editorial-grid | swiss-dark | bold-magazine | clean-saas |
                        sky-editorial | cobalt-studio | emerald-creator | offwhite-electric
  --wait-fonts          Wait explicitly for document.fonts.ready (timeout-safe offline)
  --min-bytes <n>       Minimum PNG byte size threshold (default: 20480)
  --help, -h            Show this help and exit

Validates binary PNG IHDR signature, exact pixel dimensions (width*scale x height*scale),
and file size > 20KB. Automatically resolves Playwright and injects locked design_tokens.css.`);
}

export function parseArgs(argv) {
  const opts = {
    html: null,
    url: null,
    out: null,
    preset: 'ig-portrait',
    scale: 2,
    ref: null,
    template: null,
    waitFonts: false,
    minBytes: 20480,
    help: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') opts.help = true;
    else if (a === '--html') opts.html = argv[++i] || null;
    else if (a === '--url') opts.url = argv[++i] || null;
    else if (a === '--out') opts.out = argv[++i] || null;
    else if (a === '--preset') opts.preset = argv[++i] || '';
    else if (a === '--scale') opts.scale = Number(argv[++i]);
    else if (a === '--ref') opts.ref = argv[++i] || null;
    else if (a === '--template') opts.template = argv[++i] || null;
    else if (a === '--wait-fonts') opts.waitFonts = true;
    else if (a === '--min-bytes') opts.minBytes = Number(argv[++i]);
    else throw new Error(`Unknown flag: ${a}`);
  }
  return opts;
}

export async function renderGraphic(opts) {
  const size = PRESETS[opts.preset];
  if (!size) {
    throw new Error(`Unknown preset '${opts.preset}'. Valid: ${Object.keys(PRESETS).join(', ')}`);
  }
  if (![1, 2, 3].includes(opts.scale)) {
    throw new Error(`Invalid --scale '${opts.scale}'. Allowed values: 1, 2, 3`);
  }
  if (!opts.out) throw new Error('--out <png> is required');
  if (Boolean(opts.html) === Boolean(opts.url)) {
    throw new Error('Provide exactly one of --html <path> or --url <url>');
  }
  if (opts.ref && opts.template) {
    throw new Error('Use either --ref or --template, not both');
  }

  let targetUrl = opts.url;
  if (opts.html) {
    const absHtml = resolve(opts.html);
    if (!existsSync(absHtml)) {
      throw new Error(`Input HTML not found: ${absHtml}`);
    }
    targetUrl = pathToFileURL(absHtml).href;
  }

  const styleBundle = resolveStyleLock({ ref: opts.ref, template: opts.template });
  const outPath = resolve(opts.out);
  mkdirSync(dirname(outPath), { recursive: true });

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true });
  try {
    const context = await browser.newContext({
      viewport: { width: size.width, height: size.height },
      deviceScaleFactor: opts.scale,
      reducedMotion: 'reduce',
    });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (err) => errors.push(`pageerror: ${err.message}`));

    await page.goto(targetUrl, { waitUntil: 'load', timeout: 25000 });
    if (styleBundle) {
      await page.addStyleTag({ content: buildStyleLockCss(styleBundle.lock) });
    }
    await waitForFontsAndPaint(page, opts.waitFonts || true);

    await page.screenshot({
      path: outPath,
      clip: { x: 0, y: 0, width: size.width, height: size.height },
      animations: 'disabled',
    });

    if (errors.length > 0) {
      throw new Error(`Runtime errors during render:\n${errors.join('\n')}`);
    }
  } finally {
    await browser.close();
  }

  const expectedW = size.width * opts.scale;
  const expectedH = size.height * opts.scale;
  const info = verifyPngArtifact(outPath, expectedW, expectedH, opts.minBytes);
  return {
    outPath,
    preset: opts.preset,
    scale: opts.scale,
    styleLocked: styleBundle ? `${styleBundle.lock.source_type}:${styleBundle.lock.source_ref}` : null,
    ...info,
  };
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) {
    printHelp();
    process.exit(0);
  }
  const result = await renderGraphic(opts);
  const kb = (result.bytes / 1024).toFixed(1);
  const lockNote = result.styleLocked ? ` [lock=${result.styleLocked}]` : '';
  console.log(
    `[PASS] Rendered ${result.preset} @${result.scale}x${lockNote} -> ${result.outPath} (${result.width}x${result.height}px, ${kb} KB)`
  );
}

if (import.meta.url === pathToFileURL(resolve(process.argv[1] || '')).href) {
  main().catch((err) => {
    console.error(`[FAIL] ${err.message}`);
    process.exit(1);
  });
}
