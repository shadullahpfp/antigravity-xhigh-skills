// scripts/visual_qa.mjs
import { chromium } from 'playwright';
import { fileURLToPath } from 'url';
import { dirname, resolve } from 'path';
import { existsSync } from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const VIEWPORTS = {
  desktop: { width: 1440, height: 900 },
  mobile: { width: 390, height: 844 }
};

function printHelp() {
  console.log(`
Usage: node scripts/visual_qa.mjs [options]

Options:
  --help              Show this help
  --html <path>       Path to local HTML file (mutually exclusive with --url)
  --url <url>         HTTP/HTTPS URL to test (mutually exclusive with --html)
  --out-dir <path>    Output directory for screenshots (default: ./qa-output)

Captures desktop (1440x900) and mobile (390x844) screenshots.
Fails non-zero on console errors or horizontal overflow (scrollWidth > clientWidth).

Install Playwright if missing:  bash scripts/bootstrap.sh --design
`);
}

async function visualQA(input, outDir) {
  const { mkdir } = await import('fs/promises');
  await mkdir(outDir, { recursive: true });

  let browser;
  try {
    browser = await chromium.launch();
  } catch (e) {
    console.error('Playwright Chromium not available. Install with: bash scripts/bootstrap.sh --design');
    process.exit(1);
  }

  let hasErrors = false;
  let hasOverflow = false;

  for (const [device, size] of Object.entries(VIEWPORTS)) {
    const page = await browser.newPage();
    
    page.on('console', msg => {
      if (msg.type() === 'error') {
        console.error(`CONSOLE ERROR [${device}]: ${msg.text()}`);
        hasErrors = true;
      }
    });
    
    page.on('pageerror', err => {
      console.error(`PAGE ERROR [${device}]: ${err.message}`);
      hasErrors = true;
    });

    await page.setViewportSize(size);
    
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

    // Check horizontal overflow
    const overflow = await page.evaluate(() => {
      return document.documentElement.scrollWidth > document.documentElement.clientWidth;
    });
    if (overflow) {
      console.error(`HORIZONTAL OVERFLOW [${device}]: scrollWidth > clientWidth`);
      hasOverflow = true;
    }

    const outPath = resolve(outDir, `${device}_qa.png`);
    await page.screenshot({ path: outPath, fullPage: true });
    console.log(`✓ ${device} screenshot: ${outPath} (${size.width}x${size.height})`);

    await page.close();
  }

  await browser.close();

  if (hasErrors) {
    console.error('FAIL: Console/Page errors detected');
    process.exit(1);
  }
  if (hasOverflow) {
    console.error('FAIL: Horizontal overflow detected');
    process.exit(1);
  }
  console.log('PASS: No console errors, no horizontal overflow');
  process.exit(0);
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

  const html = getArg('--html');
  const url = getArg('--url');
  const outDir = getArg('--out-dir') || './qa-output';

  if (!(html || url)) {
    console.error('Error: either --html or --url is required');
    printHelp();
    process.exit(1);
  }

  if (html && url) {
    console.error('Error: --html and --url are mutually exclusive');
    process.exit(1);
  }

  await visualQA(html || url, outDir);
}

main().catch(e => {
  console.error('Visual QA failed:', e.message);
  process.exit(1);
});