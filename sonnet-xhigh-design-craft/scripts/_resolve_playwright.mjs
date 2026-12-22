// Shared Playwright resolver & binary PNG IHDR validator for sonnet-xhigh-design-craft v3.
import { createRequire } from 'module';
import { existsSync, readFileSync, realpathSync } from 'fs';
import { dirname, join, resolve, delimiter } from 'path';
import { fileURLToPath } from 'url';
import os from 'os';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

export function collectNodeModuleSearchPaths() {
  const candidates = [];
  const add = (p) => {
    if (p && existsSync(p) && !candidates.includes(p)) {
      candidates.push(p);
    }
  };

  // (a) Current project node_modules
  add(resolve(process.cwd(), 'node_modules'));

  // (b) Skill dir & parent repo node_modules (handles symlinks cleanly)
  const realHere = (() => {
    try { return realpathSync(__dirname); } catch { return __dirname; }
  })();
  for (const base of [__dirname, realHere]) {
    let cur = base;
    for (let i = 0; i < 6; i++) {
      add(join(cur, 'node_modules'));
      const parent = dirname(cur);
      if (parent === cur) break;
      cur = parent;
    }
  }

  // (c) .xhigh_origin pointer files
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
        if (originRoot) {
          add(join(originRoot, 'node_modules'));
        }
      } catch {
        // Ignore unreadable pointer and continue search
      }
    }
  }

  // (d) Global NODE_PATH entries
  if (process.env.NODE_PATH) {
    for (const seg of process.env.NODE_PATH.split(delimiter)) {
      add(seg.trim());
    }
  }

  return candidates;
}

export function loadPlaywright() {
  const req = createRequire(import.meta.url);
  const paths = collectNodeModuleSearchPaths();

  for (const base of paths) {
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
