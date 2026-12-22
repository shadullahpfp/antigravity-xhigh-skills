#!/usr/bin/env node
// Full DOM, layout, overflow, image, console-error & graphic-bounds visual QA auditor.
import { existsSync, mkdirSync, writeFileSync } from 'fs';
import { join, resolve } from 'path';
import { pathToFileURL } from 'url';
import { loadPlaywright, waitForFontsAndPaint } from './_resolve_playwright.mjs';
import { PRESETS } from './render_graphic.mjs';

function printHelp() {
  console.log(`Usage: node visual_qa.mjs [options]

Options:
  --mode <web|graphic>   Audit mode (default: web)
  --html <path>          Local HTML file to inspect (mutually exclusive with --url)
  --url <url>            HTTP/HTTPS URL to inspect (mutually exclusive with --html)
  --preset <name>        Canvas preset for graphic mode (default: ig-portrait)
  --out-dir <dir>        Directory to save screenshots + qa_report.json (default: ./qa-output)
  --help, -h             Show this help and exit

Checks: console/page errors, horizontal overflow (scrollWidth > clientWidth + 2),
broken images (naturalWidth === 0), empty body text (< 20 chars), and canvas clipping (graphic mode).`);
}

function parseArgs(argv) {
  const opts = {
    mode: 'web',
    html: null,
    url: null,
    preset: 'ig-portrait',
    outDir: './qa-output',
    help: false,
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') opts.help = true;
    else if (a === '--mode') opts.mode = argv[++i] || 'web';
    else if (a === '--html') opts.html = argv[++i] || null;
    else if (a === '--url') opts.url = argv[++i] || null;
    else if (a === '--preset') opts.preset = argv[++i] || 'ig-portrait';
    else if (a === '--out-dir') opts.outDir = argv[++i] || './qa-output';
    else throw new Error(`Unknown flag: ${a}`);
  }
  return opts;
}

async function auditViewport(browser, targetUrl, vp, mode, outPath) {
  const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(err.message));

  await page.goto(targetUrl, { waitUntil: 'load', timeout: 25000 });
  await waitForFontsAndPaint(page, true);

  const metrics = await page.evaluate((isGraphic) => {
    const docEl = document.documentElement;
    const body = document.body;
    const scrollWidth = Math.max(docEl.scrollWidth, body ? body.scrollWidth : 0);
    const clientWidth = docEl.clientWidth;
    const textLen = (body ? body.innerText : '').trim().length;
    const brokenImages = Array.from(document.querySelectorAll('img'))
      .filter((img) => !img.complete || img.naturalWidth === 0)
      .map((img) => img.getAttribute('src') || '(no src)');

    const clipped = [];
    if (isGraphic) {
      const vw = window.innerWidth;
      const vh = window.innerHeight;
      for (const el of document.querySelectorAll('[data-qa-bounds], h1, h2, p, header, footer, main, section')) {
        const style = window.getComputedStyle(el);
        if (style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') continue;
        const r = el.getBoundingClientRect();
        if (r.width === 0 || r.height === 0) continue;
        if (r.right > vw + 2 || r.bottom > vh + 2 || r.left < -2 || r.top < -2) {
          clipped.push({
            tag: el.tagName.toLowerCase(),
            text: (el.innerText || '').trim().slice(0, 40),
            rect: { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) },
          });
        }
      }
    }
    return {
      scrollWidth,
      clientWidth,
      overflowPx: Math.max(0, scrollWidth - clientWidth),
      textLen,
      brokenImages,
      clipped,
    };
  }, mode === 'graphic');

  await page.screenshot({ path: outPath, fullPage: mode === 'web' });
  await context.close();

  const failures = [];
  if (consoleErrors.length) failures.push(`console errors (${consoleErrors.length}): ${consoleErrors.join('; ')}`);
  if (pageErrors.length) failures.push(`page errors (${pageErrors.length}): ${pageErrors.join('; ')}`);
  if (metrics.scrollWidth > metrics.clientWidth + 2) {
    failures.push(`horizontal overflow: scrollWidth=${metrics.scrollWidth} > clientWidth=${metrics.clientWidth}`);
  }
  if (metrics.brokenImages.length) {
    failures.push(`broken images (${metrics.brokenImages.length}): ${metrics.brokenImages.join(', ')}`);
  }
  if (metrics.textLen < 20) {
    failures.push(`body text too short (${metrics.textLen} chars < 20)`);
  }
  if (mode === 'graphic' && metrics.clipped.length) {
    failures.push(`elements clipped outside canvas (${metrics.clipped.length}): ${JSON.stringify(metrics.clipped[0])}`);
  }

  return {
    name: vp.name,
    viewport: `${vp.width}x${vp.height}`,
    screenshot: outPath,
    consoleErrors,
    pageErrors,
    metrics,
    ok: failures.length === 0,
    failures,
  };
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) {
    printHelp();
    process.exit(0);
  }
  if (!['web', 'graphic'].includes(opts.mode)) {
    throw new Error(`Invalid --mode '${opts.mode}'. Expected 'web' or 'graphic'.`);
  }
  if (Boolean(opts.html) === Boolean(opts.url)) {
    throw new Error('Provide exactly one of --html <path> or --url <url>');
  }

  let targetUrl = opts.url;
  if (opts.html) {
    const absHtml = resolve(opts.html);
    if (!existsSync(absHtml)) throw new Error(`HTML file not found: ${absHtml}`);
    targetUrl = pathToFileURL(absHtml).href;
  }

  const outDir = resolve(opts.outDir);
  mkdirSync(outDir, { recursive: true });

  const viewports =
    opts.mode === 'graphic'
      ? (() => {
          const p = PRESETS[opts.preset];
          if (!p) throw new Error(`Unknown preset '${opts.preset}'`);
          return [{ name: `graphic-${opts.preset}`, width: p.width, height: p.height, file: 'graphic_qa.png' }];
        })()
      : [
          { name: 'desktop', width: 1440, height: 900, file: 'desktop_qa.png' },
          { name: 'mobile', width: 390, height: 844, file: 'mobile_qa.png' },
        ];

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    for (const vp of viewports) {
      const res = await auditViewport(browser, targetUrl, vp, opts.mode, join(outDir, vp.file));
      results.push(res);
      const tag = res.ok ? 'PASS' : 'FAIL';
      console.log(
        `[${tag}] ${res.name} (${res.viewport}) overflow=${res.metrics.overflowPx}px text=${res.metrics.textLen}ch brokenImgs=${res.metrics.brokenImages.length} -> ${res.screenshot}`
      );
      for (const f of res.failures) {
        console.error(`       - ${f}`);
      }
    }
  } finally {
    await browser.close();
  }

  const ok = results.every((r) => r.ok);
  const reportPath = join(outDir, 'qa_report.json');
  writeFileSync(reportPath, JSON.stringify({ mode: opts.mode, target: targetUrl, ok, results }, null, 2), 'utf8');
  console.log(`[${ok ? 'PASS' : 'FAIL'}] Visual QA report -> ${reportPath}`);
  if (!ok) process.exit(1);
}

main().catch((err) => {
  console.error(`[FAIL] ${err.message}`);
  process.exit(1);
});
