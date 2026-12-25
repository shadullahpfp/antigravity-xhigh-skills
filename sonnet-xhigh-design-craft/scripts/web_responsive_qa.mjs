#!/usr/bin/env node
// 3-Viewport Responsive Web QA Auditor: Desktop (1440x900), Tablet (768x1024), Mobile (390x844).
// Verifies zero console/page errors, zero horizontal overflow, broken images = 0, and visible primary heading.
import { existsSync, mkdirSync, writeFileSync } from 'fs';
import { join, resolve } from 'path';
import { pathToFileURL } from 'url';
import { loadPlaywright, waitForFontsAndPaint } from './_resolve_playwright.mjs';

const VIEWPORTS = [
  { name: 'desktop', width: 1440, height: 900, file: 'qa_desktop.png' },
  { name: 'tablet', width: 768, height: 1024, file: 'qa_tablet.png' },
  { name: 'mobile', width: 390, height: 844, file: 'qa_mobile.png' },
];

function printHelp() {
  console.log(`Usage: node web_responsive_qa.mjs [options]

Options:
  --url <url>        Live local URL to inspect (e.g. http://127.0.0.1:3000)
  --html <path>      Local HTML file to inspect (mutually exclusive with --url)
  --out-dir <dir>    Directory to save qa_desktop.png, qa_tablet.png, qa_mobile.png + JSON report (default: ./qa-output)
  --json             Print full JSON summary to stdout
  --help, -h         Show this help and exit

Audits 1440x900, 768x1024, and 390x844 viewports and exits non-zero on:
  - Console errors or uncaught page errors
  - Horizontal overflow (scrollWidth > clientWidth + 2)
  - Missing or invisible primary heading (h1 or [role="heading"])
  - Broken images (naturalWidth === 0)`);
}

function parseArgs(argv) {
  const opts = { url: null, html: null, outDir: './qa-output', json: false, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') opts.help = true;
    else if (a === '--url') opts.url = argv[++i] || null;
    else if (a === '--html') opts.html = argv[++i] || null;
    else if (a === '--out-dir') opts.outDir = argv[++i] || './qa-output';
    else if (a === '--json') opts.json = true;
    else throw new Error(`Unknown flag: ${a}`);
  }
  return opts;
}

async function inspectViewport(browser, targetUrl, vp, screenshotPath) {
  const context = await browser.newContext({
    viewport: { width: vp.width, height: vp.height },
    deviceScaleFactor: 1,
  });
  const page = await context.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(err.message));

  await page.goto(targetUrl, { waitUntil: 'load', timeout: 30000 });
  await waitForFontsAndPaint(page, true);

  const metrics = await page.evaluate(() => {
    const doc = document.documentElement;
    const body = document.body;
    const scrollWidth = Math.max(doc.scrollWidth, body ? body.scrollWidth : 0);
    const clientWidth = doc.clientWidth;
    const overflowPx = Math.max(0, scrollWidth - clientWidth);

    const headingCandidates = Array.from(document.querySelectorAll('h1, [role="heading"][aria-level="1"]'));
    let visibleHeading = null;
    for (const h of headingCandidates) {
      const st = window.getComputedStyle(h);
      const r = h.getBoundingClientRect();
      const txt = (h.innerText || h.textContent || '').trim();
      if (
        st.display !== 'none' &&
        st.visibility !== 'hidden' &&
        Number(st.opacity) > 0.1 &&
        r.width > 10 &&
        r.height > 10 &&
        txt.length >= 2
      ) {
        visibleHeading = {
          text: txt.slice(0, 80),
          width: Math.round(r.width),
          height: Math.round(r.height),
          top: Math.round(r.top),
        };
        break;
      }
    }

    const brokenImages = Array.from(document.querySelectorAll('img'))
      .filter((img) => !img.complete || img.naturalWidth === 0)
      .map((img) => img.getAttribute('src') || '(no src)');

    return {
      scrollWidth,
      clientWidth,
      overflowPx,
      hasVisiblePrimaryHeading: Boolean(visibleHeading),
      visibleHeading,
      brokenImages,
    };
  });

  await page.screenshot({ path: screenshotPath, fullPage: true });
  await context.close();

  const failures = [];
  if (consoleErrors.length) failures.push(`console errors (${consoleErrors.length}): ${consoleErrors.join('; ')}`);
  if (pageErrors.length) failures.push(`page errors (${pageErrors.length}): ${pageErrors.join('; ')}`);
  if (metrics.overflowPx > 2) failures.push(`horizontal overflow ${metrics.overflowPx}px`);
  if (!metrics.hasVisiblePrimaryHeading) failures.push('missing visible primary heading (h1)');
  if (metrics.brokenImages.length) failures.push(`broken images (${metrics.brokenImages.length})`);

  return {
    name: vp.name,
    viewport: `${vp.width}x${vp.height}`,
    screenshot: screenshotPath,
    metrics,
    consoleErrors,
    pageErrors,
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
  if (Boolean(opts.url) === Boolean(opts.html)) {
    throw new Error('Provide exactly one of --url <url> or --html <path>');
  }

  let targetUrl = opts.url;
  if (opts.html) {
    const abs = resolve(opts.html);
    if (!existsSync(abs)) throw new Error(`HTML file not found: ${abs}`);
    targetUrl = pathToFileURL(abs).href;
  }

  const outDir = resolve(opts.outDir);
  mkdirSync(outDir, { recursive: true });

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    for (const vp of VIEWPORTS) {
      const res = await inspectViewport(browser, targetUrl, vp, join(outDir, vp.file));
      results.push(res);
      const tag = res.ok ? 'PASS' : 'FAIL';
      if (!opts.json) {
        console.log(
          `[${tag}] ${res.name.padEnd(7)} (${res.viewport}) overflow=${res.metrics.overflowPx}px ` +
          `h1=${res.metrics.hasVisiblePrimaryHeading ? 'ok' : 'MISSING'} -> ${res.screenshot}`
        );
        for (const f of res.failures) console.error(`       - ${f}`);
      }
    }
  } finally {
    await browser.close();
  }

  const ok = results.every((r) => r.ok);
  const report = { target: targetUrl, ok, viewports: results };
  const reportPath = join(outDir, 'responsive_qa_report.json');
  writeFileSync(reportPath, JSON.stringify(report, null, 2), 'utf8');

  if (opts.json) {
    console.log(JSON.stringify(report, null, 2));
  } else {
    console.log(`[${ok ? 'PASS' : 'FAIL'}] 3-Viewport Responsive QA report -> ${reportPath}`);
  }
  if (!ok) process.exit(1);
}

main().catch((err) => {
  console.error(`[FAIL] ${err.message}`);
  process.exit(1);
});
