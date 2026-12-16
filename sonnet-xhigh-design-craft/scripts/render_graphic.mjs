// scripts/render_graphic.mjs
import { chromium } from 'playwright';

async function render(preset, url, output) {
  const browser = await chromium.launch();
  const page = await browser.new_page();
  const sizes = {
    'ig-portrait': { width: 1080, height: 1350 },
    'ig-reel': { width: 1080, height: 1920 },
    'yt-thumb': { width: 1280, height: 720 },
    'slide': { width: 1920, height: 1080 }
  };
  
  await page.setViewportSize(sizes[preset] || { width: 1080, height: 1080 });
  await page.goto(url);
  await page.screenshot({ path: output });
  await browser.close();
}

const [preset, url, output] = process.argv.slice(2);
render(preset, url, output);
