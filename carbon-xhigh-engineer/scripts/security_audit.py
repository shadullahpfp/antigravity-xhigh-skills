#!/usr/bin/env python3
"""Static defensive security audit scanner.
Flags hardcoded API keys/secrets, shell=True, raw SQL f-string interpolation,
eval()/exec(), and missing .env entry in .gitignore.
Exits non-zero on high severity findings unless --json only requested.
"""
import argparse, json, pathlib, re, sys

SECRET_PATTERNS = [
    re.compile(r'(?i)(api[_-]?key|secret[_-]?key|access[_-]?token|password|passwd|pwd)\s*[:=]\s*["\']?[A-Za-z0-9+/=]{8,}["\']?'),
    re.compile(r'(?i)(sk-[A-Za-z0-9]{20,})'),
    re.compile(r'(?i)AIza[0-9A-Za-z\\-]{35}'),
    re.compile(r'(?i)(ghp_[A-Za-z0-9]{36})'),
]
SHELL_TRUE = re.compile(r'shell\s*=\s*True')
RAW_SQL_FSTRING = re.compile(r'(?i)(f["\'](SELECT|INSERT|UPDATE|DELETE|DROP|CREATE)|cursor\.execute\(f["\'])')
EVAL_EXEC = re.compile(r'\b(eval|exec)\s*\(')

def scan_file(path, findings):
    try:
        content = path.read_text(encoding='utf-8', errors='ignore')
    except Exception:
        return
    for i, line in enumerate(content.splitlines(), start=1):
        lc = line.lower()
        for pat in SECRET_PATTERNS:
            if pat.search(line):
                findings.append({'file': str(path), 'line': i, 'severity': 'HIGH', 'rule': 'hardcoded_secret', 'snippet': line.strip()})
        if SHELL_TRUE.search(lc):
            findings.append({'file': str(path), 'line': i, 'severity': 'MEDIUM', 'rule': 'shell_true', 'snippet': line.strip()})
        if RAW_SQL_FSTRING.search(line):
            findings.append({'file': str(path), 'line': i, 'severity': 'HIGH', 'rule': 'raw_sql_fstring', 'snippet': line.strip()})
        if EVAL_EXEC.search(lc):
            findings.append({'file': str(path), 'line': i, 'severity': 'HIGH', 'rule': 'eval_exec', 'snippet': line.strip()})

def scan_repo(root, out_json=False):
    findings = []
    root = pathlib.Path(root)
    if root.is_file():
        root_dir = root.parent
    else:
        root_dir = root
    for pattern in ('*.py','*.js','*.mjs','*.ts','*.tsx','*.jsx','*.sh','*.env'):
        target_iter = [root] if root.is_file() else root_dir.rglob(pattern)
        for p in target_iter:
            if any(part.startswith('.') for part in p.parts) or 'node_modules' in p.parts or '.venv' in p.parts:
                continue
            if p.is_file():
                scan_file(p, findings)
    # .env in .gitignore check
    gitignore = root_dir / '.gitignore'
    env_missing = True
    if gitignore.exists():
        gi = gitignore.read_text(errors='ignore')
        if '.env' in gi:
            env_missing = False
    if env_missing:
        findings.append({'file': '.gitignore', 'line': None, 'severity': 'HIGH', 'rule': 'missing_env_gitignore', 'snippet': 'add .env to .gitignore'})
    high = [f for f in findings if f['severity'] == 'HIGH']
    if out_json:
        print(json.dumps({'findings': findings, 'high_severity': len(high)}, indent=2))
    else:
        for f in findings:
            print(f"{f['file']}:{f.get('line') or '-'} [{f['severity']}] {f['rule']}: {f['snippet'][:80]}")
    if high:
        sys.exit(1)
    sys.exit(0)

def main():
    ap = argparse.ArgumentParser(description='Static security audit scanner')
    ap.add_argument('path', nargs='?', default='.')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    scan_repo(args.path, out_json=args.json)

if __name__ == '__main__':
    main()
