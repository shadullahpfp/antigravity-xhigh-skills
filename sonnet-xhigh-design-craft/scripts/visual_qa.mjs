#!/usr/bin/env node
// Strict DOM, layout, overflow, SVG bounding-box collision, WCAG 2.1 contrast,
// broken-image & graphic-bounds visual QA auditor (sonnet-xhigh-design-craft v3.1).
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

Strict gates enforced (exit non-zero on failure):
  - Console / page runtime errors
  - Horizontal overflow (scrollWidth > clientWidth + 2)
  - Broken images (naturalWidth === 0) & empty body text (< 20 chars)
  - SVG <text> overflow beyond parent <svg> or enclosing <rect>, and sibling <text> overlap > 4px
  - WCAG 2.1 text contrast (< 4.5:1 normal text, < 3.0:1 large text >= 24px or bold >= 18.66px)
  - Non-nested text/grid bounding-box collisions > 4px and graphic canvas clipping`);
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

    // ---------- Helpers: Color & WCAG luminance ----------
    const parseColor = (str) => {
      if (!str) return null;
      const m = str.match(/rgba?\(\s*([0-9.]+)[,\s]+([0-9.]+)[,\s]+([0-9.]+)(?:[,\s/]+([0-9.]+))?\s*\)/i);
      if (!m) return null;
      return {
        r: Number(m[1]),
        g: Number(m[2]),
        b: Number(m[3]),
        a: m[4] === undefined ? 1 : Number(m[4]),
      };
    };
    const composite = (fg, bg) => {
      const a = fg.a + bg.a * (1 - fg.a);
      if (a <= 0) return { r: 255, g: 255, b: 255, a: 1 };
      return {
        r: (fg.r * fg.a + bg.r * bg.a * (1 - fg.a)) / a,
        g: (fg.g * fg.a + bg.g * bg.a * (1 - fg.a)) / a,
        b: (fg.b * fg.a + bg.b * bg.a * (1 - fg.a)) / a,
        a,
      };
    };
    const getEffectiveBg = (el) => {
      const chain = [];
      let cur = el;
      while (cur && cur.nodeType === 1) {
        const bg = parseColor(window.getComputedStyle(cur).backgroundColor);
        if (bg && bg.a > 0.01) chain.push(bg);
        cur = cur.parentElement;
      }
      let out = { r: 255, g: 255, b: 255, a: 1 };
      for (let i = chain.length - 1; i >= 0; i--) {
        out = composite(chain[i], out);
      }
      return out;
    };
    const luminance = (c) => {
      const ch = (v) => {
        const x = v / 255;
        return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
      };
      return 0.2126 * ch(c.r) + 0.7152 * ch(c.g) + 0.0722 * ch(c.b);
    };
    const contrast = (c1, c2) => {
      const l1 = luminance(c1);
      const l2 = luminance(c2);
      return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    };
    const hexOf = (c) =>
      '#' + [c.r, c.g, c.b].map((n) => Math.max(0, Math.min(255, Math.round(n))).toString(16).padStart(2, '0')).join('').toUpperCase();

    const overlapSize = (a, b) => {
      const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
      const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      return { ox, oy };
    };

    // ---------- 1. SVG <text> overflow & sibling collision check ----------
    const svgIssues = [];
    for (const svg of document.querySelectorAll('svg')) {
      const svgStyle = window.getComputedStyle(svg);
      if (svgStyle.display === 'none' || svgStyle.visibility === 'hidden' || svgStyle.opacity === '0') continue;
      const svgRect = svg.getBoundingClientRect();
      if (svgRect.width < 2 || svgRect.height < 2) continue;

      const rects = Array.from(svg.querySelectorAll('rect'))
        .map((r) => ({ el: r, rect: r.getBoundingClientRect() }))
        .filter((x) => x.rect.width > 12 && x.rect.height > 12);

      const textBoxes = [];
      for (const tx of svg.querySelectorAll('text')) {
        const txt = (tx.textContent || '').trim();
        if (!txt) continue;
        const st = window.getComputedStyle(tx);
        if (st.display === 'none' || st.visibility === 'hidden' || st.opacity === '0') continue;
        const r = tx.getBoundingClientRect();
        if (r.width < 1 || r.height < 1) continue;

        // Check overflow beyond <svg> viewport
        if (r.left < svgRect.left - 3 || r.right > svgRect.right + 3 || r.top < svgRect.top - 3 || r.bottom > svgRect.bottom + 3) {
          svgIssues.push({
            type: 'svg-text-overflow-svg',
            text: txt.slice(0, 40),
            detail: `text(${Math.round(r.left)}..${Math.round(r.right)}, ${Math.round(r.top)}..${Math.round(r.bottom)}) exceeds svg(${Math.round(svgRect.left)}..${Math.round(svgRect.right)}, ${Math.round(svgRect.top)}..${Math.round(svgRect.bottom)})`,
          });
        }

        // Check overflow beyond smallest enclosing <rect> whose center overlaps the text center
        const cx = (r.left + r.right) / 2;
        const cy = (r.top + r.bottom) / 2;
        const candidates = rects
          .filter(({ rect }) => rect.width < svgRect.width * 0.95 && cx >= rect.left && cx <= rect.right && cy >= rect.top && cy <= rect.bottom)
          .sort((a, b) => a.rect.width * a.rect.height - b.rect.width * b.rect.height);
        if (candidates.length > 0) {
          const box = candidates[0].rect;
          if (r.left < box.left - 3 || r.right > box.right + 3 || r.top < box.top - 3 || r.bottom > box.bottom + 3) {
            svgIssues.push({
              type: 'svg-text-overflow-rect',
              text: txt.slice(0, 40),
              detail: `text width ${Math.round(r.width)}px exceeds enclosing rect width ${Math.round(box.width)}px`,
            });
          }
        }

        textBoxes.push({ text: txt.slice(0, 32), rect: r });
      }

      // Sibling <text> collision check (> 4px overlap in both X and Y)
      for (let i = 0; i < textBoxes.length; i++) {
        for (let j = i + 1; j < textBoxes.length; j++) {
          const { ox, oy } = overlapSize(textBoxes[i].rect, textBoxes[j].rect);
          if (ox > 4 && oy > 4) {
            svgIssues.push({
              type: 'svg-text-collision',
              text: `${textBoxes[i].text} <-> ${textBoxes[j].text}`,
              detail: `overlap ${Math.round(ox)}x${Math.round(oy)}px`,
            });
          }
        }
      }
    }

    // ---------- 2. WCAG 2.1 contrast check on visible HTML text ----------
    const contrastIssues = [];
    const seenContrastKeys = new Set();
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const text = (node.nodeValue || '').trim();
      if (!text) continue;
      const el = node.parentElement;
      if (!el) continue;
      if (el.closest('svg, script, style, noscript, [aria-hidden="true"]')) continue;
      const st = window.getComputedStyle(el);
      if (st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) < 0.1) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 1 || r.height < 1) continue;

      const fgRaw = parseColor(st.color);
      if (!fgRaw || fgRaw.a < 0.1) continue;
      const bg = getEffectiveBg(el);
      const fg = composite(fgRaw, bg);
      const ratio = contrast(fg, bg);
      const fontSize = parseFloat(st.fontSize) || 16;
      const fontWeight = parseInt(st.fontWeight, 10) || 400;
      const isLarge = fontSize >= 24 || (fontWeight >= 700 && fontSize >= 18.66);
      const minRatio = isLarge ? 3.0 : 4.5;

      if (ratio < minRatio) {
        const key = `${el.tagName}:${hexOf(fg)}:${hexOf(bg)}:${text.slice(0, 20)}`;
        if (!seenContrastKeys.has(key)) {
          seenContrastKeys.add(key);
          contrastIssues.push({
            tag: el.tagName.toLowerCase(),
            text: text.slice(0, 36),
            fg: hexOf(fg),
            bg: hexOf(bg),
            ratio: Number(ratio.toFixed(2)),
            required: minRatio,
            fontSize: Math.round(fontSize),
          });
        }
      }
    }

    // ---------- 3. Tight inline/grid text collision check ----------
    const inlineCollisions = [];
    const textEls = Array.from(document.querySelectorAll('h1,h2,h3,h4,p,li,td,th,a,span,div'))
      .filter((el) => {
        if (el.closest('svg, script, style')) return false;
        const hasDirectText = Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.nodeValue.trim().length > 0);
        if (!hasDirectText) return false;
        const st = window.getComputedStyle(el);
        if (st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) < 0.1) return false;
        const rect = el.getBoundingClientRect();
        return rect.width >= 4 && rect.height >= 4;
      })
      .map((el) => ({ el, rect: el.getBoundingClientRect(), text: (el.innerText || '').trim().slice(0, 28) }));

    // Compare distinct non-ancestor/non-descendant text elements (cap to keep fast)
    const limit = Math.min(textEls.length, 120);
    for (let i = 0; i < limit; i++) {
      for (let j = i + 1; j < limit; j++) {
        const a = textEls[i];
        const b = textEls[j];
        if (a.el.contains(b.el) || b.el.contains(a.el)) continue;
        // Skip elements intentionally positioned as decorative background overlays
        if (a.el.getAttribute('aria-hidden') === 'true' || b.el.getAttribute('aria-hidden') === 'true') continue;
        const { ox, oy } = overlapSize(a.rect, b.rect);
        if (ox > 4 && oy > 4) {
          // Verify actual range rects overlap (avoids false positives on inline wrappers)
          const ra = document.createRange();
          ra.selectNodeContents(a.el);
          const rb = document.createRange();
          rb.selectNodeContents(b.el);
          const rRectsA = Array.from(ra.getClientRects()).filter((x) => x.width > 1 && x.height > 1);
          const rRectsB = Array.from(rb.getClientRects()).filter((x) => x.width > 1 && x.height > 1);
          let hit = false;
          for (const ga of rRectsA) {
            for (const gb of rRectsB) {
              const o = overlapSize(ga, gb);
              if (o.ox > 4 && o.oy > 4) {
                hit = true;
                inlineCollisions.push({
                  a: a.text,
                  b: b.text,
                  overlap: `${Math.round(o.ox)}x${Math.round(o.oy)}px`,
                });
                break;
              }
            }
            if (hit) break;
          }
        }
      }
    }

    // ---------- 4. Graphic mode canvas clipping ----------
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
      svgIssues,
      contrastIssues,
      inlineCollisions,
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
  if (metrics.svgIssues.length) {
    failures.push(`SVG text overflow/collision (${metrics.svgIssues.length}): ${JSON.stringify(metrics.svgIssues[0])}`);
  }
  if (metrics.contrastIssues.length) {
    const first = metrics.contrastIssues[0];
    failures.push(
      `WCAG contrast failure (${metrics.contrastIssues.length}): "${first.text}" ${first.fg} on ${first.bg} = ${first.ratio}:1 < ${first.required}:1 (${first.fontSize}px)`
    );
  }
  if (metrics.inlineCollisions.length) {
    const first = metrics.inlineCollisions[0];
    failures.push(`text/grid collision (${metrics.inlineCollisions.length}): "${first.a}" <-> "${first.b}" (${first.overlap})`);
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
        `[${tag}] ${res.name} (${res.viewport}) overflow=${res.metrics.overflowPx}px svg=${res.metrics.svgIssues.length} wcag=${res.metrics.contrastIssues.length} coll=${res.metrics.inlineCollisions.length} -> ${res.screenshot}`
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
