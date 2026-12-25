#!/usr/bin/env node
// Agency Web Designer 3-Viewport Responsive Visual QA & Self-Healing Auditor (v4.0).
// Inspects desktop (1440x900), tablet (768x1024), and mobile (390x844) or custom --viewports.
// Exits non-zero on console/page runtime errors, horizontal overflow, missing <h1>, or broken images.
import { createRequire } from 'module';
import { existsSync, mkdirSync, readFileSync, realpathSync, writeFileSync } from 'fs';
import { delimiter, dirname, join, resolve } from 'path';
import os from 'os';
import { fileURLToPath, pathToFileURL } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const DEFAULT_VIEWPORTS = [
  { name: 'desktop', width: 1440, height: 900, file: 'qa_desktop.png' },
  { name: 'tablet', width: 768, height: 1024, file: 'qa_tablet.png' },
  { name: 'mobile', width: 390, height: 844, file: 'qa_mobile.png' },
];

function printHelp() {
  console.log(`Usage: node agency-web-designer/scripts/web_responsive_qa.mjs [options]

Options:
  --url <url>          Live local URL to inspect (e.g. http://127.0.0.1:3000)
  --html <path>        Local HTML file to inspect (mutually exclusive with --url)
  --out-dir <dir>      Output folder for qa_desktop.png, qa_tablet.png, qa_mobile.png & report JSON (default: ./qa-output)
  --viewports <csv>    Comma-separated WxH list (default: 1440x900,768x1024,390x844)
  --json               Output full JSON summary to stdout
  --help, -h           Show this help and exit

Checks enforced per viewport (non-zero exit on any failure):
  1. Zero console runtime errors / uncaught page errors
  2. Zero horizontal overflow (document.documentElement.scrollWidth <= window.innerWidth)
  3. Visible primary heading (<h1>) and non-empty rendered content
  4. All images loaded cleanly (img.complete && img.naturalWidth > 0)`);
}

function loadPlaywright() {
  const req = createRequire(import.meta.url);
  const candidates = [];
  const add = (p) => { if (p && existsSync(p) && !candidates.includes(p)) candidates.push(p); };
  add(resolve(process.cwd(), 'node_modules'));

  const realHere = (() => { try { return realpathSync(__dirname); } catch { return __dirname; } })();
  for (const base of [__dirname, realHere]) {
    let cur = base;
    for (let i = 0; i < 6; i++) {
      add(join(cur, 'node_modules'));
      const parent = dirname(cur);
      if (parent === cur) break;
      cur = parent;
    }
  }
  const originFiles = [
    resolve(process.cwd(), '.agents/skills/.xhigh_origin'),
    resolve(__dirname, '../../.xhigh_origin'),
    resolve(realHere, '../../.xhigh_origin'),
    join(os.homedir(), '.gemini/config/skills/.xhigh_origin'),
  ];
  for (const ofile of originFiles) {
    if (existsSync(ofile)) {
      try {
        const root = readFileSync(ofile, 'utf8').trim();
        if (root) add(join(root, 'node_modules'));
      } catch {
        // Ignore unreadable origin pointer
      }
    }
  }
  if (process.env.NODE_PATH) {
    for (const seg of process.env.NODE_PATH.split(delimiter)) add(seg.trim());
  }

  for (const base of candidates) {
    try { return req(req.resolve('playwright', { paths: [base] })); } catch {}
  }
  try {
    return req('playwright');
  } catch (err) {
    throw new Error(
      `Playwright could not be resolved. Install once via: bash scripts/bootstrap.sh --design\nDetails: ${err.message}`
    );
  }
}

function parseViewports(spec) {
  if (!spec) return DEFAULT_VIEWPORTS;
  const parsed = [];
  const parts = spec.split(',').map((s) => s.trim()).filter(Boolean);
  for (let i = 0; i < parts.length; i++) {
    const m = parts[i].match(/^(\d+)x(\d+)$/i);
    if (!m) throw new Error(`Invalid viewport spec '${parts[i]}'. Expected WxH (e.g. 1440x900).`);
    const width = Number(m[1]);
    const height = Number(m[2]);
    const label = width >= 1200 ? 'desktop' : width >= 700 ? 'tablet' : 'mobile';
    const file = parsed.some((v) => v.name === label) ? `qa_${width}x${height}.png` : `qa_${label}.png`;
    parsed.push({ name: label, width, height, file });
  }
  if (!parsed.length) throw new Error('--viewports produced empty list');
  return parsed;
}

function parseArgs(argv) {
  const opts = { url: null, html: null, outDir: './qa-output', viewports: null, json: false, help: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--help' || a === '-h') opts.help = true;
    else if (a === '--url') opts.url = argv[++i] || null;
    else if (a === '--html') opts.html = argv[++i] || null;
    else if (a === '--out-dir') opts.outDir = argv[++i] || './qa-output';
    else if (a === '--viewports') opts.viewports = argv[++i] || null;
    else if (a === '--json') opts.json = true;
    else throw new Error(`Unknown flag: ${a}`);
  }
  return opts;
}

async function auditViewport(browser, targetUrl, vp, screenshotPath) {
  const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  const consoleErrors = [];
  const pageErrors = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') consoleErrors.push(msg.text());
  });
  page.on('pageerror', (err) => pageErrors.push(err.message));

  await page.goto(targetUrl, { waitUntil: 'load', timeout: 30000 });
  await page.evaluate(async () => {
    if (document.fonts && document.fonts.ready) {
      await Promise.race([document.fonts.ready, new Promise((r) => setTimeout(r, 3000))]);
    }
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  });

  const metrics = await page.evaluate(() => {
    const doc = document.documentElement;
    const body = document.body;
    const scrollWidth = doc.scrollWidth;
    const innerWidth = window.innerWidth;
    const overflowPx = Math.max(0, scrollWidth - innerWidth);
    const bodyTextLen = (body ? body.innerText : '').trim().length;

    const h1s = Array.from(document.querySelectorAll('h1'));
    let visibleH1 = null;
    for (const h of h1s) {
      const st = window.getComputedStyle(h);
      const r = h.getBoundingClientRect();
      const txt = (h.innerText || h.textContent || '').trim();
      if (st.display !== 'none' && st.visibility !== 'hidden' && Number(st.opacity) > 0.1 && r.width > 8 && r.height > 8 && txt.length > 0) {
        visibleH1 = { text: txt.slice(0, 80), width: Math.round(r.width), height: Math.round(r.height) };
        break;
      }
    }

    const brokenImages = Array.from(document.querySelectorAll('img'))
      .filter((img) => !img.complete || img.naturalWidth === 0)
      .map((img) => img.getAttribute('src') || '(no src)');

    return {
      scrollWidth,
      innerWidth,
      overflowPx,
      bodyTextLen,
      hasVisibleH1: Boolean(visibleH1),
      visibleH1,
      brokenImages,
    };
  });

  await page.screenshot({ path: screenshotPath, fullPage: true });
  await context.close();

  const failures = [];
  if (consoleErrors.length) failures.push(`console errors (${consoleErrors.length}): ${consoleErrors.join('; ')}`);
  if (pageErrors.length) failures.push(`page errors (${pageErrors.length}): ${pageErrors.join('; ')}`);
  if (metrics.scrollWidth > metrics.innerWidth) {
    failures.push(`horizontal overflow: scrollWidth=${metrics.scrollWidth} > innerWidth=${metrics.innerWidth}`);
  }
  if (!metrics.hasVisibleH1) failures.push('missing visible <h1> element');
  if (metrics.bodyTextLen < 20) failures.push(`rendered content empty/too short (${metrics.bodyTextLen} chars)`);
  if (metrics.brokenImages.length) failures.push(`broken images (${metrics.brokenImages.length}): ${metrics.brokenImages.join(', ')}`);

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

  const viewports = parseViewports(opts.viewports);
  const outDir = resolve(opts.outDir);
  mkdirSync(outDir, { recursive: true });

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true });
  const results = [];
  try {
    for (const vp of viewports) {
      const res = await auditViewport(browser, targetUrl, vp, join(outDir, vp.file));
      results.push(res);
      if (!opts.json) {
        const tag = res.ok ? 'PASS' : 'FAIL';
        console.log(
          `[${tag}] ${res.name.padEnd(7)} (${res.viewport}) overflow=${res.metrics.overflowPx}px ` +
          `h1=${res.metrics.hasVisibleH1 ? 'ok' : 'MISSING'} imgs_bad=${res.metrics.brokenImages.length} -> ${res.screenshot}`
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
    console.log(`[${ok ? 'PASS' : 'FAIL'}] Agency Web Responsive QA -> ${reportPath}`);
  }
  if (!ok) process.exit(1);
}

main().catch((err) => {
  console.error(`[FAIL] ${err.message}`);
  process.exit(1);
});
