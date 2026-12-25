#!/usr/bin/env node
// Pre-install npm package version & major-drift gatekeeper (v4.0).
// Eliminates stale/deprecated SDK mismatches (e.g. Next 14 vs 16, Clerk Core 2 vs Core 3).
import { execFileSync } from 'child_process';
import { existsSync, readFileSync } from 'fs';
import { resolve } from 'path';

const DEFAULT_WATCHLIST = [
  'next',
  'react',
  'react-dom',
  'tailwindcss',
  '@clerk/nextjs',
  '@supabase/supabase-js',
];

function printHelp() {
  console.log(`Usage: node scripts/pkg_version_gate.mjs [options] [pkg ...]

Options:
  --package-json <path>   Inspect declared dependencies in package.json (default: ./package.json if present)
  --fail-on-drift         Exit non-zero if a declared package is behind the live npm major version
  --offline               Skip network npm lookups and emit declared versions + watchlist reminder
  --json                  Output structured JSON report
  --help, -h              Show this help and exit

Examples:
  node scripts/pkg_version_gate.mjs next @clerk/nextjs react tailwindcss
  node scripts/pkg_version_gate.mjs --package-json package.json --fail-on-drift`);
}

function parseSemverMajor(spec) {
  if (!spec || typeof spec !== 'string') return null;
  const cleaned = spec.trim().replace(/^[^\d]*/, '');
  const m = cleaned.match(/^(\d+)(?:\.\d+)?(?:\.\d+)?/);
  return m ? Number(m[1]) : null;
}

function fetchLatestNpmVersion(pkgName) {
  try {
    const out = execFileSync('npm', ['view', pkgName, 'version', '--json'], {
      encoding: 'utf8',
      timeout: 10000,
      stdio: ['ignore', 'pipe', 'pipe'],
    }).trim();
    if (!out) return { ok: false, version: null, error: 'empty npm response' };
    try {
      const parsed = JSON.parse(out);
      return { ok: true, version: Array.isArray(parsed) ? parsed[parsed.length - 1] : String(parsed), error: null };
    } catch {
      return { ok: true, version: out.replaceAll('"', ''), error: null };
    }
  } catch (err) {
    return { ok: false, version: null, error: err.message || 'npm view failed' };
  }
}

function main() {
  const argv = process.argv.slice(2);
  if (argv.includes('--help') || argv.includes('-h')) {
    printHelp();
    process.exit(0);
  }

  let pkgJsonPath = null;
  let failOnDrift = false;
  let offline = false;
  let asJson = false;
  const positional = [];

  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--package-json') pkgJsonPath = argv[++i] || null;
    else if (a === '--fail-on-drift') failOnDrift = true;
    else if (a === '--offline') offline = true;
    else if (a === '--json') asJson = true;
    else if (a.startsWith('-')) {
      console.error(`[FAIL] Unknown option: ${a}`);
      process.exit(1);
    } else {
      positional.push(a);
    }
  }

  const declared = {};
  const targetJson = pkgJsonPath ? resolve(pkgJsonPath) : resolve(process.cwd(), 'package.json');
  if (pkgJsonPath && !existsSync(targetJson)) {
    console.error(`[FAIL] package.json not found: ${targetJson}`);
    process.exit(1);
  }
  if (existsSync(targetJson)) {
    const raw = JSON.parse(readFileSync(targetJson, 'utf8'));
    Object.assign(declared, raw.dependencies || {}, raw.devDependencies || {});
  }

  const targets = positional.length
    ? positional
    : Object.keys(declared).length
      ? Object.keys(declared).filter((name) => DEFAULT_WATCHLIST.includes(name) || positional.includes(name))
      : DEFAULT_WATCHLIST;

  const effectiveTargets = targets.length ? targets : DEFAULT_WATCHLIST;
  const results = [];
  let driftCount = 0;

  for (const pkg of effectiveTargets) {
    const declSpec = declared[pkg] || null;
    const declMajor = parseSemverMajor(declSpec);
    if (offline) {
      results.push({
        package: pkg,
        declared: declSpec,
        declared_major: declMajor,
        latest: null,
        latest_major: null,
        status: 'OFFLINE',
      });
      continue;
    }

    const live = fetchLatestNpmVersion(pkg);
    const liveMajor = parseSemverMajor(live.version);
    let status = 'OK';
    if (!live.ok) {
      status = 'UNVERIFIED_OFFLINE';
    } else if (declMajor !== null && liveMajor !== null && declMajor < liveMajor) {
      status = 'MAJOR_DRIFT';
      driftCount += 1;
    }
    results.push({
      package: pkg,
      declared: declSpec,
      declared_major: declMajor,
      latest: live.version,
      latest_major: liveMajor,
      status,
      error: live.error,
    });
  }

  const report = {
    ok: !failOnDrift || driftCount === 0,
    drift_count: driftCount,
    checked: results,
    reminder: 'Always query context7 MCP for breaking API changes on major versions before writing Auth/App Router middleware.',
  };

  if (asJson) {
    console.log(JSON.stringify(report, null, 2));
  } else {
    console.log('=== Package Version & Live-Docs Gate ===');
    for (const r of results) {
      const dec = r.declared ? `declared=${r.declared}` : 'declared=(new install)';
      const lat = r.latest ? `latest=${r.latest}` : `latest=(${r.status.toLowerCase()})`;
      console.log(`[${r.status}] ${r.package.padEnd(26)} ${dec.padEnd(22)} ${lat}`);
    }
    console.log(`Reminder: ${report.reminder}`);
  }

  if (!report.ok) {
    process.exit(1);
  }
}

main();
