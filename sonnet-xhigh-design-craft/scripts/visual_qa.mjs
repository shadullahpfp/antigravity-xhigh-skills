// scripts/visual_qa.mjs
import { chromium } from 'playwright';

async function visualQA(url) {
  let finalUrl = url;
  if (!url.startsWith('http') && !url.startsWith('file://')) {
    finalUrl = 'file://' + url;
  }
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  page.on('console', msg => console.log('CONSOLE:', msg.text()));
  page.on('pageerror', err => console.error('PAGE ERROR:', err.message));
  
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto(finalUrl);
  await page.screenshot({ path: 'desktop_qa.png' });
  
  await page.setViewportSize({ width: 375, height: 812 });
  await page.screenshot({ path: 'mobile_qa.png' });
  
  await browser.close();
}

const [url] = process.argv.slice(2);
visualQA(url);
