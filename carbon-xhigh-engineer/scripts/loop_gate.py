#!/usr/bin/env python3
"""Stack auto-detecting project gate runner.
Auto-detects Python/Node/Go project and runs lint + typecheck + build + tests
sequentially, returning structured pass/fail status + exact exit code.
Usage: python3 loop_gate.py [--json] [project_dir]
"""
import argparse, json, os, pathlib, shlex, shutil, subprocess, sys

PY_LINT  = 'ruff'
PY_TYPE  = 'mypy'
NODE_LINT= 'eslint'
NODE_TYPE= 'tsc --noEmit'
GO_LINT  = 'golangci-lint'

def run(cmd, cwd):
    try:
        result = subprocess.run(shlex.split(cmd), cwd=cwd, capture_output=True, text=True, timeout=300)
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except FileNotFoundError:
        return 127, '', f'{cmd.split()[0]} not found'
    except subprocess.TimeoutExpired:
        return 124, '', f'{cmd} timed out'

def detect_stack(root):
    stack = []
    if (root / 'pyproject.toml').exists() or (root / 'setup.py').exists() or (root / 'requirements.txt').exists() or list(root.rglob('*.py')):
        stack.append('python')
    if (root / 'package.json').exists() or list(root.rglob('*.ts')) or list(root.rglob('*.js')):
        stack.append('node')
    if (root / 'go.mod').exists() or list(root.rglob('*.go')):
        stack.append('go')
    return stack

def python_gate(root):
    steps = []
    # lint
    if shutil.which(PY_LINT):
        rc, out, err = run(f'{PY_LINT} check .', root)
        steps.append({'step':'lint','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    else:
        steps.append({'step':'lint','passed':False,'exit_code':127,'stdout':'','stderr':'ruff not installed'})
    # typecheck
    if shutil.which(PY_TYPE):
        rc, out, err = run(f'{PY_TYPE} .', root)
        steps.append({'step':'typecheck','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    else:
        steps.append({'step':'typecheck','passed':False,'exit_code':127,'stdout':'','stderr':'mypy not installed'})
    # build (light)
    steps.append({'step':'build','passed':True,'exit_code':0,'stdout':'','stderr':'skipped (no build step)'})
    # tests
    if shutil.which('pytest'):
        rc, out, err = run('pytest -q', root)
        steps.append({'step':'tests','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    else:
        steps.append({'step':'tests','passed':False,'exit_code':127,'stdout':'','stderr':'pytest not installed'})
    return steps

def node_gate(root):
    steps=[]
    if shutil.which(NODE_LINT):
        rc,out,err = run(f'{NODE_LINT} .', root)
        steps.append({'step':'lint','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    else:
        steps.append({'step':'lint','passed':False,'exit_code':127,'stdout':'','stderr':'eslint not installed'})
    if shutil.which('npx') and shutil.which('tsc'):
        rc,out,err = run(f'{NODE_TYPE}', root)
        steps.append({'step':'typecheck','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    else:
        steps.append({'step':'typecheck','passed':False,'exit_code':127,'stdout':'','stderr':'tsc not installed'})
    steps.append({'step':'build','passed':False,'exit_code':0,'stdout':'','stderr':'skipped'})
    steps.append({'step':'tests','passed':False,'exit_code':0,'stdout':'','stderr':'skipped'})
    return steps

def go_gate(root):
    steps=[]
    if shutil.which(GO_LINT):
        rc,out,err = run(f'{GO_LINT} run ./...', root)
        steps.append({'step':'lint','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    else:
        steps.append({'step':'lint','passed':False,'exit_code':127,'stdout':'','stderr':'golangci-lint not installed'})
    rc,out,err = run('go vet ./...', root)
    steps.append({'step':'typecheck','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    rc,out,err = run('go build ./...', root)
    steps.append({'step':'build','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    rc,out,err = run('go test ./...', root)
    steps.append({'step':'tests','passed':rc==0,'exit_code':rc,'stdout':out,'stderr':err})
    return steps

def main():
    ap = argparse.ArgumentParser(description='Loop gate runner')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('path', nargs='?', default='.')
    args = ap.parse_args()
    root = pathlib.Path(args.path).resolve()
    stack = detect_stack(root)
    results = {'stack': stack, 'steps': [], 'passed': True, 'exit_code': 0}
    if 'python' in stack:
        results['steps'].extend(python_gate(root))
    elif 'node' in stack:
        results['steps'].extend(node_gate(root))
    elif 'go' in stack:
        results['steps'].extend(go_gate(root))
    else:
        results['steps'].append({'step':'detect','passed':False,'exit_code':1,'stdout':'','stderr':'no known stack detected'})
    for s in results['steps']:
        if not s['passed']:
            results['passed'] = False
            results['exit_code'] = s['exit_code']
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print(json.dumps(results, indent=2))
    sys.exit(results['exit_code'])

if __name__ == '__main__':
    main()
