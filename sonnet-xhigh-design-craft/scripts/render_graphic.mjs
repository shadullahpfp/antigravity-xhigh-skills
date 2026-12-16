// scripts/render_graphic.mjs
import { chromium } from 'playwright';
import { fileURLToPath } from 'url';
import { dirname, resolve } from 'path';
import { existsSync } from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const PRESETS = {
  'ig-portrait': { width: 1080, height: 1350 },
  'ig-reel': { width: 1080, height: 1920 },
  'yt-thumb': { width: 1280, height: 720 },
  'slide': { width: 1920, height: 1080 }
};

function printHelp() {
  console.log(`
Usage: node scripts/render_graphic.mjs [options]

Options:
  --help                    Show this help
  --preset <name>           Preset: ig-portrait | ig-reel | yt-thumb | slide (required)
  --html <path>             Path to local HTML file (mutually exclusive with --url)
  --url <url>               HTTP/HTTPS URL to render (mutually exclusive with --html)
  --out <path>              Output PNG path (required)

Renders HTML/CSS to 2x PNG via Playwright Chromium (deviceScaleFactor: 2).
Verifies output dimensions match preset exactly.

Install Playwright if missing:  bash scripts/bootstrap.sh --design
`);
}

async function render(preset, input, output) {
  const size = PRESETS[preset];
  if (!size) {
    console.error(`Unknown preset: ${preset}. Valid: ${Object.keys(PRESETS).join(', ')}`);
    process.exit(1);
  }

  let browser;
  try {
    browser = await chromium.launch();
  } catch (e) {
    console.error('Playwright Chromium not available. Install with: bash scripts/bootstrap.sh --design');
    process.exit(1);
  }

  const page = await browser.newPage();
  await page.setViewportSize({ width: size.width, height: size.height });
  page.setViewportSize({ width: size.width, height: size.height });

  let finalUrl = input;
  if (!input.startsWith('http') && !input.startsWith('file://')) {
    const abs = resolve(input);
    if (!existsSync(abs)) {
      console.error(`Input file not found: ${abs}`);
      await browser.close();
      process.exit(1);
    }
    finalUrl = 'file://' + abs;
  }

  await page.goto(finalUrl, { waitUntil: 'networkidle' });

  // Render at 2x device scale factor
  await page.screenshot({
    path: output,
    clip: { x: 0, y: 0, width: size.width, height: size.height },
    deviceScaleFactor: 2
  });

  await browser.close();

  // Verify output dimensions
  const sharp = await import('sharp').catch(() => null);
  if (sharp) {
    const metadata = await sharp.default(output).metadata();
    if (metadata.width !== size.width * 2 || metadata.height !== size.height * 2) {
      console.error(`Dimension mismatch: expected ${size.width * 2}x${size.height * 2}, got ${metadata.width}x${metadata.height}`);
      process.exit(1);
    }
    console.log(`✓ Rendered ${preset} (${size.width}x${size.height}) → ${output} [${metadata.width}x${metadata.height} @ 2x]`);
  } else {
    console.log(`✓ Rendered ${preset} (${size.width}x${size.height}) → ${output} [2x, sharp not available for verification]`);
  }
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

  const preset = getArg('--preset');
  const html = getArg('--html');
  const url = getArg('--url');
  const out = getArg('--out');

  if (!preset || !out || !(html || url)) {
    console.error('Error: --preset, --out, and either --html or --url are required');
    printHelp();
    process.exit(1);
  }

  if (html && url) {
    console.error('Error: --html and --url are mutually exclusive');
    process.exit(1);
  }

  await render(preset, html || url, out);
}

main().catch(e => {
  console.error('Render failed:', e.message);
  process.exit(1);
});