#!/usr/bin/env node
// Programmatic motion graphics & multi-scene faceless video renderer (neon-xhigh-media-video v3).
// Renderer preference: Hyperframes (preferred) -> Remotion (fallback #1) -> built-in playwright-ffmpeg (fallback #2).
import { createRequire } from 'module';
import { execFileSync, spawnSync } from 'child_process';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync } from 'fs';
import { tmpdir } from 'os';
import { delimiter, dirname, join, resolve } from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

function printHelp() {
  console.log(`Usage: node motion_render.mjs [options]

Options:
  --scenes <scenes.json>                        Multi-scene JSON specification (required)
  --out <video.mp4>                             Output MP4 video path (required)
  --aspect <9:16|16:9>                          Canvas aspect ratio (default: 9:16)
  --renderer <auto|hyperframes|remotion|playwright-ffmpeg>
                                                Rendering backend (default: auto = Hyperframes-first fallback chain)
  --style-lock <style_lock.json>                Sync colors, typography & pacing from ref_lock.py output
  --template <preset>                           Preset kit: editorial-grid | swiss-dark | bold-magazine | clean-saas |
                                                sky-editorial | cobalt-studio | emerald-creator | offwhite-electric
  --fps <n>                                     Frame rate (default: 30)
  --audio <path>                                Optional audio/voiceover/music file to mux
  --crf <n>                                     x264 CRF quality (default: 17)
  --help, -h                                    Show this help and exit

Always works out-of-the-box via the built-in playwright-ffmpeg HTML/CSS/SVG keyframe renderer.`);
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
  const home = process.env.HOME || process.env.USERPROFILE || '';
  for (const originFile of [
    resolve(process.cwd(), '.agents/skills/.xhigh_origin'),
    resolve(__dirname, '../../.xhigh_origin'),
    resolve(realHere, '../../.xhigh_origin'),
    home ? join(home, '.gemini/config/skills/.xhigh_origin') : '',
  ]) {
    if (originFile && existsSync(originFile)) {
      const root = readFileSync(originFile, 'utf8').trim();
      if (root) add(join(root, 'node_modules'));
    }
  }
  if (process.env.NODE_PATH) {
    for (const seg of process.env.NODE_PATH.split(delimiter)) add(seg.trim());
  }

  for (const base of candidates) {
    try { return req(req.resolve('playwright', { paths: [base] })); } catch {}
  }
  return req('playwright');
}

function hasCli(name) {
  const res = spawnSync('which', [name], { stdio: 'ignore' });
  if (res.status === 0) return true;
  return existsSync(resolve(process.cwd(), 'node_modules/.bin', name));
}

function chooseRenderer(requested) {
  if (requested === 'hyperframes') {
    if (hasCli('hyperframes')) return 'hyperframes';
    console.warn('[WARN] hyperframes CLI not installed; falling back cleanly to playwright-ffmpeg.');
    return 'playwright-ffmpeg';
  }
  if (requested === 'remotion') {
    if (hasCli('remotion')) return 'remotion';
    console.warn('[WARN] remotion CLI not installed; falling back cleanly to playwright-ffmpeg.');
    return 'playwright-ffmpeg';
  }
  if (requested === 'playwright-ffmpeg') return 'playwright-ffmpeg';
  // auto: Hyperframes -> Remotion -> playwright-ffmpeg
  if (hasCli('hyperframes')) return 'hyperframes';
  if (hasCli('remotion')) return 'remotion';
  return 'playwright-ffmpeg';
}

function loadStyleLock({ styleLockPath = null, template = null } = {}) {
  if (!styleLockPath && !template) return null;
  if (styleLockPath) {
    const abs = resolve(styleLockPath);
    if (!existsSync(abs)) throw new Error(`style_lock.json not found: ${abs}`);
    return JSON.parse(readFileSync(abs, 'utf8'));
  }
  const home = process.env.HOME || process.env.USERPROFILE || '';
  const realHere = (() => { try { return realpathSync(__dirname); } catch { return __dirname; } })();
  const candidates = [
    resolve(process.cwd(), '.agents/skills/scripts/ref_lock.py'),
    resolve(__dirname, '../../scripts/ref_lock.py'),
    resolve(realHere, '../../scripts/ref_lock.py'),
    home ? join(home, '.gemini/config/skills/scripts/ref_lock.py') : '',
  ];
  const refLockPy = candidates.find((p) => p && existsSync(p));
  if (!refLockPy) throw new Error('scripts/ref_lock.py not found to resolve --template.');
  const tmpDir = mkdtempSync(join(tmpdir(), 'xhigh_mlock_'));
  const outJson = join(tmpDir, 'style_lock.json');
  try {
    execFileSync('python3', [refLockPy, '--template', template, '--out', outJson], { stdio: ['ignore', 'pipe', 'pipe'] });
    return JSON.parse(readFileSync(outJson, 'utf8'));
  } finally {
    rmSync(tmpDir, { recursive: true, force: true });
  }
}

function buildMotionHtml(spec, width, height, styleLock = null) {
  const safeJson = JSON.stringify(spec).replaceAll('</script>', '<\\/script>');
  const safeLock = JSON.stringify(styleLock).replaceAll('</script>', '<\\/script>');
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  *, *::before, *::after { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0;
    width: ${width}px; height: ${height}px;
    overflow: hidden;
    background: #0A0A0C; color: #F5F5F7;
    font-family: -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Inter, sans-serif;
  }
  #stage {
    position: relative; width: 100%; height: 100%;
    overflow: hidden;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: ${width < height ? '92px 76px 120px' : '64px 96px 72px'};
  }
  .grid {
    position: absolute; inset: 0; pointer-events: none;
    background-image:
      linear-gradient(to right, rgba(255,255,255,0.06) 1px, transparent 1px),
      linear-gradient(to bottom, rgba(255,255,255,0.06) 1px, transparent 1px);
    background-size: 72px 72px;
  }
  .accent-strip {
    position: absolute; left: 0; top: 0; bottom: 0; width: 16px;
    background: var(--hero-bg, var(--accent, #E5FF47));
  }
  .hero-top-bar {
    position: absolute; left: 0; right: 0; top: 0; height: 14px;
    background: var(--hero-bg, var(--accent, #E5FF47));
  }
  .progress-track {
    position: relative; z-index: 5; width: 100%; height: 6px;
    background: rgba(128,128,128,0.28); overflow: hidden;
  }
  .progress-fill {
    height: 100%; width: 0%;
    background: var(--accent, #E5FF47);
  }
  .top-row {
    position: relative; z-index: 5;
    display: flex; justify-content: space-between; align-items: center;
    font-family: 'SFMono-Regular', Menlo, monospace;
    font-size: ${width < height ? '22px' : '18px'};
    font-weight: 700; letter-spacing: 0.14em; text-transform: uppercase;
  }
  .kicker-pill {
    display: inline-block; padding: 10px 20px;
    background: var(--masthead-bg, var(--accent, #E5FF47));
    color: var(--masthead-ink, var(--accent-ink, #0A0A0C));
    border-radius: var(--radius, 0px);
  }
  .masthead-label {
    margin: 0 0 18px;
    font-family: var(--font-masthead, 'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif);
    font-size: ${width < height ? '56px' : '50px'};
    line-height: 0.94; letter-spacing: 0.03em; text-transform: uppercase;
    display: inline-block; padding: 10px 22px;
    background: var(--masthead-bg, var(--accent, #E5FF47));
    color: var(--masthead-ink, var(--accent-ink, #0A0A0C));
    border-radius: 10px;
  }
  .center {
    position: relative; z-index: 5;
    margin: auto 0; max-width: ${width < height ? '900px' : '1360px'};
  }
  .headline {
    margin: 0;
    font-family: Georgia, 'Times New Roman', serif;
    font-size: ${width < height ? '94px' : '88px'};
    line-height: 1.02; letter-spacing: -0.035em; font-weight: 800;
  }
  .headline .accent-word {
    color: var(--headline-accent, var(--accent, #E5FF47));
  }
  .body-copy {
    margin: 34px 0 0;
    font-size: ${width < height ? '36px' : '32px'};
    line-height: 1.42; color: var(--muted, #A1A1AA);
    max-width: ${width < height ? '840px' : '980px'};
  }
  .stat-card {
    margin-top: 48px; padding: 30px 36px;
    background: var(--surface, #141418);
    border: 2px solid var(--border, #26262E);
    border-radius: var(--radius, 0px);
    display: flex; align-items: center; justify-content: space-between; gap: 32px;
  }
  .stat-val {
    font-size: ${width < height ? '68px' : '64px'};
    font-weight: 800; letter-spacing: -0.04em; color: var(--stat-fg, var(--accent, #E5FF47));
    line-height: 1;
  }
  .stat-lbl {
    margin-top: 8px; font-family: monospace; font-size: 18px;
    letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted, #A1A1AA);
  }
  .bottom-row {
    position: relative; z-index: 5;
    display: flex; flex-direction: column; gap: 18px;
    font-family: monospace; font-size: 18px; letter-spacing: 0.1em; text-transform: uppercase;
  }
  .meta-line { display: flex; justify-content: space-between; color: var(--muted, #A1A1AA); }
</style>
</head>
<body>
<div id="stage">
  <div class="grid" id="grid"></div>
  <div class="hero-top-bar" id="heroTopBar"></div>
  <div class="accent-strip" id="accentStrip"></div>
  <div class="top-row">
    <span class="kicker-pill" id="kicker">SCENE 01</span>
    <span id="counter">01 / 01</span>
  </div>
  <div class="center" id="content">
    <div class="masthead-label" id="masthead" style="display:none;"></div>
    <h1 class="headline" id="headline"></h1>
    <p class="body-copy" id="body"></p>
    <div class="stat-card" id="statCard">
      <div>
        <div class="stat-val" id="statVal"></div>
        <div class="stat-lbl" id="statLbl"></div>
      </div>
      <svg width="240" height="84" viewBox="0 0 240 84" fill="none">
        <rect x="2" y="2" width="236" height="80" stroke="currentColor" stroke-opacity="0.22" stroke-width="2"/>
        <path id="sparkPath" d="M18 66 L72 52 L116 58 L168 26 L222 18" stroke="var(--accent)" stroke-width="5" stroke-linecap="square" stroke-dasharray="280" stroke-dashoffset="280"/>
        <circle id="sparkDot" cx="222" cy="18" r="7" fill="var(--accent)"/>
      </svg>
    </div>
  </div>
  <div class="bottom-row">
    <div class="meta-line"><span id="brand"></span><span id="timecode">00:00</span></div>
    <div class="progress-track"><div class="progress-fill" id="progressFill"></div></div>
  </div>
</div>
<script>
  const SPEC = ${safeJson};
  const STYLE_LOCK = ${safeLock};
  const MASTHEAD_STACK = "'Anton', 'Oswald', 'DIN Condensed', 'Impact', sans-serif";
  const HEADLINE_STACK = "'Plus Jakarta Sans', 'Inter', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', sans-serif";
  const THEMES = {
    'swiss-dark': { bg: '#0A0A0C', heroBg: '#E5FF47', mastheadBg: '#E5FF47', mastheadInk: '#0A0A0C', fg: '#F5F5F7', muted: '#A1A1AA', surface: '#141418', border: '#26262E', accent: '#E5FF47', accentInk: '#0A0A0C', statFg: '#E5FF47', headlineAccent: '#E5FF47' },
    'editorial-light': { bg: '#FAF9F6', heroBg: '#F4C430', mastheadBg: '#F4C430', mastheadInk: '#111113', fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#DEDBD2', accent: '#F4C430', accentInk: '#111113', statFg: '#111113', headlineAccent: '#8E6D08' },
    'editorial-grid': { bg: '#FAF9F6', heroBg: '#F4C430', mastheadBg: '#F4C430', mastheadInk: '#111113', fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#DEDBD2', accent: '#F4C430', accentInk: '#111113', statFg: '#8E6D08', headlineAccent: '#8E6D08' },
    'bold-magazine': { bg: '#FFFFFF', heroBg: '#0B0B0C', mastheadBg: '#C73000', mastheadInk: '#FFFFFF', fg: '#0B0B0C', muted: '#3F3F46', surface: '#F4F4F5', border: '#111111', accent: '#E63900', accentInk: '#FFFFFF', statFg: '#C73000', headlineAccent: '#C73000' },
    'clean-saas': { bg: '#FFFFFF', heroBg: '#1D4ED8', mastheadBg: '#1D4ED8', mastheadInk: '#FFFFFF', fg: '#0F172A', muted: '#475569', surface: '#F4F5F7', border: '#CBD5E1', accent: '#1D4ED8', accentInk: '#FFFFFF', statFg: '#1D4ED8', headlineAccent: '#1D4ED8' },
    'monochrome': { bg: '#0B0B0C', heroBg: '#E63900', mastheadBg: '#E63900', mastheadInk: '#FFFFFF', fg: '#FFFFFF', muted: '#D4D4D8', surface: '#16161A', border: '#3F3F46', accent: '#E63900', accentInk: '#FFFFFF', statFg: '#E63900', headlineAccent: '#E63900' },
    'sky-editorial': { bg: '#F7F9FC', heroBg: '#54A8E8', mastheadBg: '#1565D8', mastheadInk: '#FFFFFF', fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#D7E2EE', accent: '#54A8E8', accentInk: '#111113', statFg: '#1565D8', headlineAccent: '#1565D8', mastheadFont: MASTHEAD_STACK, displayFont: HEADLINE_STACK, bodyFont: HEADLINE_STACK, radius: '16px', creatorMode: true },
    'cobalt-studio': { bg: '#F6F4EE', heroBg: '#0E46C7', mastheadBg: '#0E46C7', mastheadInk: '#FFFFFF', fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#DCD8CE', accent: '#0E46C7', accentInk: '#FFFFFF', statFg: '#0E46C7', headlineAccent: '#0E46C7', mastheadFont: MASTHEAD_STACK, displayFont: HEADLINE_STACK, bodyFont: HEADLINE_STACK, radius: '16px', creatorMode: true },
    'emerald-creator': { bg: '#F5F8F7', heroBg: '#159A7D', mastheadBg: '#0D7A63', mastheadInk: '#FFFFFF', fg: '#111113', muted: '#45504D', surface: '#FFFFFF', border: '#D4E2DE', accent: '#159A7D', accentInk: '#111113', statFg: '#0D7A63', headlineAccent: '#0D7A63', mastheadFont: MASTHEAD_STACK, displayFont: HEADLINE_STACK, bodyFont: HEADLINE_STACK, radius: '16px', creatorMode: true },
    'offwhite-electric': { bg: '#F2F1EC', heroBg: '#1463FF', mastheadBg: '#1463FF', mastheadInk: '#FFFFFF', fg: '#111113', muted: '#4B4B52', surface: '#FFFFFF', border: '#D8D6CF', accent: '#1463FF', accentInk: '#FFFFFF', statFg: '#1463FF', headlineAccent: '#1463FF', mastheadFont: MASTHEAD_STACK, displayFont: HEADLINE_STACK, bodyFont: HEADLINE_STACK, radius: '16px', creatorMode: true },
  };
  const LOCK_THEME = STYLE_LOCK && STYLE_LOCK.palette ? {
    bg: STYLE_LOCK.palette.content_bg || STYLE_LOCK.palette.bg,
    heroBg: STYLE_LOCK.palette.hero_bg || STYLE_LOCK.palette.accent,
    mastheadBg: STYLE_LOCK.palette.masthead_pill_bg || STYLE_LOCK.palette.hero_bg || STYLE_LOCK.palette.accent,
    mastheadInk: STYLE_LOCK.palette.masthead_pill_ink || STYLE_LOCK.palette.accent_ink,
    fg: STYLE_LOCK.palette.ink,
    muted: STYLE_LOCK.palette.muted,
    surface: STYLE_LOCK.palette.surface,
    border: STYLE_LOCK.palette.border,
    accent: STYLE_LOCK.palette.accent,
    accentInk: STYLE_LOCK.palette.accent_ink,
    statFg: STYLE_LOCK.palette.headline_accent || STYLE_LOCK.palette.accent_text_safe || STYLE_LOCK.palette.ink,
    headlineAccent: STYLE_LOCK.palette.headline_accent || STYLE_LOCK.palette.accent_text_safe || STYLE_LOCK.palette.ink,
    mastheadFont: (STYLE_LOCK.typography && STYLE_LOCK.typography.masthead) || MASTHEAD_STACK,
    displayFont: (STYLE_LOCK.typography && (STYLE_LOCK.typography.headline || STYLE_LOCK.typography.display)) || null,
    bodyFont: (STYLE_LOCK.typography && (STYLE_LOCK.typography.headline || STYLE_LOCK.typography.body)) || null,
    radius: (STYLE_LOCK.layout && STYLE_LOCK.layout.border_radius) || '0px',
    creatorMode: (STYLE_LOCK.layout && STYLE_LOCK.layout.slide_style === 'creator-editorial'),
  } : null;
  function renderTwoColorHeadline(el, rawText, accentWord) {
    el.textContent = '';
    const txt = String(rawText || '');
    if (txt.includes('[[') && txt.includes(']]')) {
      const parts = txt.split(/(\[\[.+?\]\])/g);
      for (const part of parts) {
        if (part.startsWith('[[') && part.endsWith(']]')) {
          const sp = document.createElement('span');
          sp.className = 'accent-word';
          sp.textContent = part.slice(2, -2);
          el.appendChild(sp);
        } else if (part) {
          el.appendChild(document.createTextNode(part));
        }
      }
      return;
    }
    if (accentWord && txt.includes(accentWord)) {
      const idx = txt.indexOf(accentWord);
      if (idx > 0) el.appendChild(document.createTextNode(txt.slice(0, idx)));
      const sp = document.createElement('span');
      sp.className = 'accent-word';
      sp.textContent = accentWord;
      el.appendChild(sp);
      const tail = txt.slice(idx + accentWord.length);
      if (tail) el.appendChild(document.createTextNode(tail));
      return;
    }
    const words = txt.trim().split(/\s+/);
    if (words.length >= 4) {
      el.appendChild(document.createTextNode(words.slice(0, -2).join(' ') + ' '));
      const sp = document.createElement('span');
      sp.className = 'accent-word';
      sp.textContent = words.slice(-2).join(' ');
      el.appendChild(sp);
      return;
    }
    el.textContent = txt;
  }
  const scenes = SPEC.scenes || [];
  const totalDur = scenes.reduce((acc, s) => acc + Number(s.duration || 1.5), 0);
  const easeOut = (x) => 1 - Math.pow(1 - Math.max(0, Math.min(1, x)), 3);

  window.__setFrame = (t) => {
    let cursor = 0;
    let activeIdx = Math.max(0, scenes.length - 1);
    let localT = 0;
    let dur = 1;
    for (let i = 0; i < scenes.length; i++) {
      const d = Number(scenes[i].duration || 1.5);
      if (t < cursor + d || i === scenes.length - 1) {
        activeIdx = i;
        localT = Math.max(0, Math.min(d, t - cursor));
        dur = d;
        break;
      }
      cursor += d;
    }
    const sc = scenes[activeIdx] || {};
    const th = (LOCK_THEME && !sc.theme) ? LOCK_THEME : (THEMES[sc.theme || SPEC.theme || 'swiss-dark'] || LOCK_THEME || THEMES['swiss-dark']);
    const st = document.getElementById('stage');
    st.style.background = th.bg;
    st.style.color = th.fg;
    if (th.mastheadFont) st.style.setProperty('--font-masthead', th.mastheadFont);
    if (th.displayFont) document.getElementById('headline').style.fontFamily = th.displayFont;
    if (th.bodyFont) document.getElementById('body').style.fontFamily = th.bodyFont;
    st.style.setProperty('--hero-bg', sc.heroBg || th.heroBg || sc.accent || th.accent);
    st.style.setProperty('--masthead-bg', sc.mastheadBg || th.mastheadBg || sc.accent || th.accent);
    st.style.setProperty('--masthead-ink', sc.mastheadInk || th.mastheadInk || th.accentInk);
    st.style.setProperty('--accent', sc.accent || th.accent);
    st.style.setProperty('--accent-ink', th.accentInk);
    st.style.setProperty('--stat-fg', sc.statFg || th.statFg || sc.accent || th.accent);
    st.style.setProperty('--headline-accent', sc.headlineAccent || th.headlineAccent || th.statFg || th.accent);
    st.style.setProperty('--muted', th.muted);
    st.style.setProperty('--surface', th.surface);
    st.style.setProperty('--border', th.border);
    st.style.setProperty('--radius', th.radius || '0px');

    const mhEl = document.getElementById('masthead');
    const mastheadVal = sc.masthead || (th.creatorMode ? (sc.kicker || SPEC.brand || 'CREATOR STUDIO') : '');
    if (mastheadVal && (sc.masthead || th.creatorMode)) {
      mhEl.style.display = 'inline-block';
      mhEl.textContent = mastheadVal;
    } else {
      mhEl.style.display = 'none';
    }

    const enter = easeOut(localT / Math.min(0.45, dur * 0.45));
    const exit = localT > dur - 0.16 ? Math.max(0, (dur - localT) / 0.16) : 1;
    const alpha = Math.min(1, enter * (exit > 0 ? 0.35 + 0.65 * exit : 1));
    const shiftY = (1 - enter) * 44;

    const content = document.getElementById('content');
    content.style.opacity = String(alpha.toFixed(3));
    content.style.transform = \`translateY(\${shiftY.toFixed(1)}px)\`;

    const grid = document.getElementById('grid');
    grid.style.transform = \`translateY(\${-(t * 18) % 72}px)\`;

    document.getElementById('kicker').textContent = sc.kicker || ('SCENE ' + String(activeIdx + 1).padStart(2, '0'));
    document.getElementById('counter').textContent = String(activeIdx + 1).padStart(2, '0') + ' / ' + String(scenes.length).padStart(2, '0');
    renderTwoColorHeadline(document.getElementById('headline'), sc.headline || sc.title || '', sc.accentWord);
    document.getElementById('body').textContent = sc.body || '';
    document.getElementById('brand').textContent = SPEC.brand || 'ANTIGRAVITY V3 STUDIO';
    document.getElementById('timecode').textContent = t.toFixed(2) + 's / ' + totalDur.toFixed(2) + 's';
    document.getElementById('progressFill').style.width = ((t / Math.max(0.01, totalDur)) * 100).toFixed(2) + '%';

    const card = document.getElementById('statCard');
    if (sc.stat || sc.metric) {
      card.style.display = 'flex';
      document.getElementById('statVal').textContent = sc.stat || sc.metric;
      document.getElementById('statLbl').textContent = sc.statLabel || sc.metricLabel || 'KEY METRIC';
      const draw = easeOut((localT - 0.06) / Math.max(0.3, dur * 0.6));
      document.getElementById('sparkPath').setAttribute('stroke-dashoffset', String((280 * (1 - draw)).toFixed(1)));
      document.getElementById('sparkDot').setAttribute('opacity', draw > 0.7 ? '1' : '0');
    } else {
      card.style.display = 'none';
    }
  };
  window.__setFrame(0);
</script>
</body>
</html>`;
}

async function renderPlaywrightFfmpeg(spec, outPath, width, height, fps, crf, audioPath, styleLock = null) {
  const scenes = spec.scenes || [];
  if (!Array.isArray(scenes) || scenes.length === 0) {
    throw new Error('scenes.json must contain a non-empty "scenes" array');
  }
  const totalDur = scenes.reduce((acc, s) => acc + Number(s.duration || 1.5), 0);
  const totalFrames = Math.max(1, Math.round(totalDur * fps));

  const tempDir = mkdtempSync(join(tmpdir(), 'xhigh_motion_'));
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch({ headless: true });
  try {
    const context = await browser.newContext({
      viewport: { width, height },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();
    await page.setContent(buildMotionHtml(spec, width, height, styleLock), { waitUntil: 'load' });

    for (let f = 0; f < totalFrames; f++) {
      const t = f / fps;
      await page.evaluate((timeSec) => window.__setFrame(timeSec), t);
      const framePath = join(tempDir, `frame_${String(f).padStart(5, '0')}.png`);
      await page.screenshot({ path: framePath, animations: 'disabled' });
    }
  } finally {
    await browser.close();
  }

  mkdirSync(dirname(outPath), { recursive: true });
  const ffArgs = [
    '-y',
    '-hide_banner',
    '-framerate', String(fps),
    '-i', join(tempDir, 'frame_%05d.png'),
  ];

  if (audioPath && existsSync(audioPath)) {
    ffArgs.push('-i', audioPath, '-shortest');
    ffArgs.push('-af', 'loudnorm=I=-14:TP=-1.5:LRA=11');
  } else {
    // Generate subtle studio harmonic bed so motion exports carry real mastered audio
    ffArgs.push(
      '-f', 'lavfi',
      '-i', `sine=frequency=196:duration=${totalDur.toFixed(3)}:sample_rate=48000`,
      '-af', 'volume=-18dB,afade=t=in:st=0:d=0.15,afade=t=out:st=' + Math.max(0, totalDur - 0.25).toFixed(3) + ':d=0.25,loudnorm=I=-14:TP=-1.5:LRA=11',
      '-shortest'
    );
  }

  ffArgs.push(
    '-c:v', 'libx264',
    '-crf', String(crf),
    '-preset', 'medium',
    '-pix_fmt', 'yuv420p',
    '-r', String(fps),
    '-c:a', 'aac',
    '-b:a', '192k',
    '-ar', '48000',
    '-ac', '2',
    '-movflags', '+faststart',
    outPath
  );

  try {
    execFileSync('ffmpeg', ffArgs, { stdio: ['ignore', 'pipe', 'pipe'] });
  } finally {
    rmSync(tempDir, { recursive: true, force: true });
  }

  return { totalDur, totalFrames };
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
  const scenesArg = getArg('--scenes');
  const outArg = getArg('--out');
  const aspect = getArg('--aspect') || '9:16';
  const reqRenderer = getArg('--renderer') || 'auto';
  const styleLockArg = getArg('--style-lock');
  const templateArg = getArg('--template');
  const fps = Number(getArg('--fps') || '30');
  const crf = Number(getArg('--crf') || '17');
  const audioArg = getArg('--audio');

  if (!scenesArg || !outArg) {
    throw new Error('--scenes <scenes.json> and --out <video.mp4> are required');
  }
  if (styleLockArg && templateArg) {
    throw new Error('Use either --style-lock or --template, not both');
  }
  if (!['9:16', '16:9'].includes(aspect)) {
    throw new Error(`Invalid --aspect '${aspect}'. Use 9:16 or 16:9.`);
  }
  if (!['auto', 'hyperframes', 'remotion', 'playwright-ffmpeg'].includes(reqRenderer)) {
    throw new Error(`Invalid --renderer '${reqRenderer}'.`);
  }

  const styleLock = loadStyleLock({ styleLockPath: styleLockArg, template: templateArg });
  const scenesPath = resolve(scenesArg);
  if (!existsSync(scenesPath)) throw new Error(`scenes.json not found: ${scenesPath}`);
  const spec = JSON.parse(readFileSync(scenesPath, 'utf8'));
  const outPath = resolve(outArg);
  const audioPath = audioArg ? resolve(audioArg) : null;
  if (audioPath && !existsSync(audioPath)) throw new Error(`Audio file not found: ${audioPath}`);

  const width = aspect === '9:16' ? 1080 : 1920;
  const height = aspect === '9:16' ? 1920 : 1080;
  const chosen = chooseRenderer(reqRenderer);

  if (chosen === 'hyperframes') {
    console.log('[INFO] hyperframes CLI detected — delegating to hyperframes render...');
    const res = spawnSync('hyperframes', ['render', scenesPath, '--output', outPath], { stdio: 'inherit' });
    if (res.status === 0 && existsSync(outPath)) {
      console.log(`[PASS] Rendered via hyperframes -> ${outPath}`);
      return;
    }
    console.warn('[WARN] hyperframes render exited non-zero; falling back cleanly to playwright-ffmpeg.');
  } else if (chosen === 'remotion') {
    console.log('[INFO] remotion CLI detected — falling back to playwright-ffmpeg unless Remotion entry is configured.');
  }

  const stats = await renderPlaywrightFfmpeg(spec, outPath, width, height, fps, crf, audioPath, styleLock);
  const lockNote = styleLock ? ` [style_lock=${styleLock.source_ref}]` : '';
  console.log(
    `[PASS] Rendered via playwright-ffmpeg${lockNote} -> ${outPath} (${width}x${height} @${fps}fps, ${stats.totalFrames} frames, ${stats.totalDur.toFixed(2)}s)`
  );
}

main().catch((err) => {
  console.error(`[FAIL] ${err.message}`);
  process.exit(1);
});
