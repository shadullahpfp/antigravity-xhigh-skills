// Shared Playwright resolver, style_lock loader, and binary PNG IHDR validator (v3.1).
import { createRequire } from 'module';
import { execFileSync } from 'child_process';
import { existsSync, mkdtempSync, readFileSync, realpathSync, rmSync } from 'fs';
import { tmpdir } from 'os';
import { delimiter, dirname, join, resolve } from 'path';
import { fileURLToPath } from 'url';
import os from 'os';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

export function collectOriginRoots() {
  const roots = [];
  const add = (p) => {
    if (p && existsSync(p) && !roots.includes(p)) roots.push(p);
  };
  const realHere = (() => {
    try { return realpathSync(__dirname); } catch { return __dirname; }
  })();
  for (const base of [__dirname, realHere]) {
    let cur = base;
    for (let i = 0; i < 6; i++) {
      add(cur);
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
  for (const originFile of originFiles) {
    if (existsSync(originFile)) {
      try {
        const originRoot = readFileSync(originFile, 'utf8').trim();
        if (originRoot) add(originRoot);
      } catch {
        // Ignore unreadable pointer and continue
      }
    }
  }
  return roots;
}

export function collectNodeModuleSearchPaths() {
  const candidates = [];
  const add = (p) => {
    if (p && existsSync(p) && !candidates.includes(p)) candidates.push(p);
  };
  add(resolve(process.cwd(), 'node_modules'));
  for (const root of collectOriginRoots()) {
    add(join(root, 'node_modules'));
  }
  if (process.env.NODE_PATH) {
    for (const seg of process.env.NODE_PATH.split(delimiter)) add(seg.trim());
  }
  return candidates;
}

export function loadPlaywright() {
  const req = createRequire(import.meta.url);
  for (const base of collectNodeModuleSearchPaths()) {
    try {
      const resolved = req.resolve('playwright', { paths: [base] });
      return req(resolved);
    } catch {
      // Try next candidate
    }
  }
  try {
    return req('playwright');
  } catch (err) {
    throw new Error(
      `Playwright could not be resolved (checked cwd, skill repo, .xhigh_origin, NODE_PATH).\n` +
      `Install once in the origin repo with: bash scripts/bootstrap.sh --design\n` +
      `Original error: ${err.message}`
    );
  }
}

export function findRefLockScript() {
  const candidates = [
    resolve(process.cwd(), '.agents/skills/scripts/ref_lock.py'),
    ...collectOriginRoots().map((r) => join(r, 'scripts/ref_lock.py')),
  ];
  for (const c of candidates) {
    if (existsSync(c)) return c;
  }
  return null;
}

export function resolveStyleLock({ ref = null, template = null } = {}) {
  if (!ref && !template) return null;

  // Fast path: direct style_lock.json path
  if (ref && ref.endsWith('.json') && existsSync(resolve(ref))) {
    const absJson = resolve(ref);
    const lock = JSON.parse(readFileSync(absJson, 'utf8'));
    if (lock && lock.palette && lock.typography) {
      return { lock, css: buildStyleLockCss(lock) };
    }
  }

  const refLockPy = findRefLockScript();
  if (!refLockPy) {
    throw new Error('scripts/ref_lock.py not found to resolve --ref/--template.');
  }

  const tmpDir = mkdtempSync(join(tmpdir(), 'xhigh_lock_'));
  const lockJson = join(tmpDir, 'style_lock.json');
  const tokensCss = join(tmpDir, 'design_tokens.css');
  try {
    const pyArgs = [refLockPy];
    if (template) pyArgs.push('--template', template);
    else pyArgs.push('--ref', ref);
    pyArgs.push('--out', lockJson, '--emit-css', tokensCss);
    execFileSync('python3', pyArgs, { stdio: ['ignore', 'pipe', 'pipe'] });
    const lock = JSON.parse(readFileSync(lockJson, 'utf8'));
    const css = readFileSync(tokensCss, 'utf8');
    return { lock, css };
  } finally {
    rmSync(tmpDir, { recursive: true, force: true });
  }
}

export function buildStyleLockCss(lock) {
  const p = lock.palette || {};
  const t = lock.typography || {};
  const l = lock.layout || {};
  const elevated = lock.theme_mode === 'dark' ? (p.surface || '#141418') : '#FFFFFF';
  const contentBg = p.content_bg || p.bg || '#FAF9F6';
  const heroBg = p.hero_bg || p.accent || '#F4C430';
  const heroInk = p.hero_ink || p.accent_ink || '#111113';
  const mastheadBg = p.masthead_pill_bg || heroBg;
  const mastheadInk = p.masthead_pill_ink || '#FFFFFF';
  const headlineAccent = p.headline_accent || p.accent_text_safe || p.ink || '#111113';
  return `:root {
  --bg-canvas: ${contentBg} !important;
  --content-bg: ${contentBg} !important;
  --hero-bg: ${heroBg} !important;
  --hero-ink: ${heroInk} !important;
  --masthead-pill-bg: ${mastheadBg} !important;
  --masthead-pill-ink: ${mastheadInk} !important;
  --bg-surface: ${p.surface || '#F2F0EA'} !important;
  --bg-elevated: ${elevated} !important;
  --ink-primary: ${p.ink || '#111113'} !important;
  --ink-muted: ${p.muted || '#4B4B52'} !important;
  --accent: ${p.accent || '#F4C430'} !important;
  --accent-pill-bg: ${p.accent || '#F4C430'} !important;
  --accent-ink: ${p.accent_ink || '#111113'} !important;
  --accent-text-safe: ${p.accent_text_safe || p.ink || '#111113'} !important;
  --headline-accent: ${headlineAccent} !important;
  --border-hairline: ${p.border || '#DEDBD2'} !important;
  --border-strong: ${p.ink || '#111113'} !important;
  --font-masthead: ${t.masthead || "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif"} !important;
  --font-headline: ${t.headline || t.body || "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, sans-serif"} !important;
  --font-display: ${t.display || 'Georgia, serif'} !important;
  --font-sans: ${t.body || '-apple-system, BlinkMacSystemFont, sans-serif'} !important;
  --font-mono: ${t.mono || 'monospace'} !important;
  --tracking-display: ${t.headline_tracking || '-0.035em'} !important;
  --radius-base: ${l.border_radius || '0px'} !important;
}`;
}

export function verifyPngArtifact(filePath, expectedWidth, expectedHeight, minBytes = 20480) {
  if (!existsSync(filePath)) {
    throw new Error(`Output PNG missing: ${filePath}`);
  }
  const buf = readFileSync(filePath);
  if (buf.length < minBytes) {
    throw new Error(
      `Output PNG too small (${buf.length} bytes < ${minBytes} bytes minimum): ${filePath}`
    );
  }
  const PNG_SIG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (buf.length < 24 || !buf.subarray(0, 8).equals(PNG_SIG)) {
    throw new Error(`Invalid PNG signature in ${filePath}`);
  }
  const chunkType = buf.subarray(12, 16).toString('ascii');
  if (chunkType !== 'IHDR') {
    throw new Error(`Invalid PNG header chunk '${chunkType}' (expected IHDR) in ${filePath}`);
  }
  const width = buf.readUInt32BE(16);
  const height = buf.readUInt32BE(20);
  if (expectedWidth && width !== expectedWidth) {
    throw new Error(`PNG width mismatch for ${filePath}: got ${width}px, expected ${expectedWidth}px`);
  }
  if (expectedHeight && height !== expectedHeight) {
    throw new Error(`PNG height mismatch for ${filePath}: got ${height}px, expected ${expectedHeight}px`);
  }
  return { bytes: buf.length, width, height };
}

export async function waitForFontsAndPaint(page, waitFonts = true) {
  if (waitFonts) {
    await page.evaluate(async () => {
      if (document.fonts && document.fonts.ready) {
        await Promise.race([
          document.fonts.ready,
          new Promise((r) => setTimeout(r, 3500)),
        ]);
      }
    });
  }
  await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
}
