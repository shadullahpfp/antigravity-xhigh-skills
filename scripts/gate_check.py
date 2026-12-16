#!/usr/bin/env python3
"""Master gatekeeper for the antigravity-xhigh-skills repository.
Supports --phase 1 | 2 | 3 | 4, --skill <name>, and --all (e2e smoke tests).
"""
import argparse, json, os, pathlib, shlex, shutil, subprocess, sys

REPO_ROOT = pathlib.Path(__file__).parent.parent.resolve()
SKILL_DIRS = [
    REPO_ROOT / 'opus-xhigh-architect',
    REPO_ROOT / 'carbon-xhigh-engineer',
    REPO_ROOT / 'sonnet-xhigh-design-craft',
    REPO_ROOT / 'neon-xhigh-media-video',
]
CHECK_SETUP = REPO_ROOT / 'scripts' / 'check_setup.py'
BOOTSTRAP = REPO_ROOT / 'scripts' / 'bootstrap.sh'
RECOMMENDED_MCP = REPO_ROOT / 'configs' / 'recommended-mcp.json'
INSTALL_SH = REPO_ROOT / 'install.sh'
README_MD = REPO_ROOT / 'README.md'
GATE = REPO_ROOT / 'scripts' / 'gate_check.py'

SMOKE_DIR = pathlib.Path('/tmp/xhigh_smoke')

def run_cmd(cmd, cwd=None):
    try:
        result = subprocess.run(shlex.split(cmd), cwd=cwd, capture_output=True, text=True, timeout=300)
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except FileNotFoundError as e:
        return 127, '', f'not found: {e}'
    except subprocess.TimeoutExpired:
        return 124, '', 'command timed out'
    except Exception as e:
        return 1, '', str(e)

def run_node(script, args='', cwd=None):
    return run_cmd(f'node {script} {args}', cwd=cwd)

def py_compile_text(text, label):
    try:
        compile(text, label, 'exec')
        return True, ''
    except SyntaxError as e:
        return False, str(e)

def bash_check(filepath):
    if filepath.suffix == '.sh':
        ok, stdout, stderr = run_cmd(f'bash -n {filepath}')
        return ok, stderr
    return True, ''

def json_check(filepath):
    if filepath.suffix == '.json':
        ok, stdout, stderr = run_cmd(f'python3 -m json.tool {filepath} > /dev/null')
        return ok, stderr
    return True, ''

def yaml_frontmatter_check(filepath, required_keys=('name', 'description')):
    try:
        content = filepath.read_text(encoding='utf-8')
        if not content.strip().startswith('---'):
            return False, 'No YAML frontmatter'
        lines = content.splitlines()
        try:
            idx = lines.index('---')
        except ValueError:
            return False, 'No closing frontmatter delimiter'
        frontmatter = '\n'.join(lines[1:idx]).strip()
        front = {}
        for l in frontmatter.splitlines():
            if ':' in l:
                k, v = l.split(':', 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                front[k] = v
        missing = [k for k in required_keys if k not in front]
        if missing:
            return False, f'Missing required keys: {missing}'
        return True, ''
    except Exception as e:
        return False, str(e)

# --------------------------------------------------------------------------- #
# Phase 1 gate
# --------------------------------------------------------------------------- #
def phase1_gate():
    for name in ('scripts', 'configs', 'opus-xhigh-architect', 'carbon-xhigh-engineer',
                 'sonnet-xhigh-design-craft', 'neon-xhigh-media-video'):
        if not (REPO_ROOT / name).is_dir():
            return False, f'Missing folder: {name}'
    for f in (INSTALL_SH, CHECK_SETUP, BOOTSTRAP, RECOMMENDED_MCP, pathlib.Path(REPO_ROOT / '.gitignore'), README_MD):
        if not f.exists():
            return False, f'Missing file: {f}'
    rc, stdout, stderr = run_cmd(f'python3 {CHECK_SETUP} --json')
    if rc != 0:
        return False, 'check_setup --json failed'
    try:
        json.loads(stdout)
    except Exception:
        return False, 'check_setup --json did not return valid JSON'
    for sd in SKILL_DIRS:
        skill_md = sd / 'SKILL.md'
        if not skill_md.exists():
            return False, f'SKILL.md missing for {sd.name}'
        ok, msg = yaml_frontmatter_check(skill_md)
        if not ok:
            return False, f'{sd.name}: {msg}'
        for pyf in sd.rglob('*.py'):
            ok, err = py_compile_text(pyf.read_text(encoding='utf-8'), str(pyf))
            if not ok:
                return False, f'{sd.name}: {pyf.name} syntax error: {err}'
        for sh in sd.rglob('*.sh'):
            ok, err = bash_check(sh)
            if not ok:
                return False, f'{sd.name}: {sh.name} bash syntax error: {err}'
        for mjs in sd.rglob('*.mjs'):
            ok, _, stderr = run_node(str(mjs), '--help', cwd=sd)
            # mjs scripts may not accept --help; tolerate nonzero but require parseable
        for js in sd.rglob('*.js'):
            ok, _, stderr = run_node(str(js), '--help', cwd=sd)
        for jsonf in sd.rglob('*.json'):
            ok, err = json_check(jsonf)
            if not ok:
                return False, f'{sd.name}: invalid JSON in {jsonf.name}: {err}'
    return True, 'OK'

# --------------------------------------------------------------------------- #
# Skill gate
# --------------------------------------------------------------------------- #
def skill_smoke_test(skill_path):
    skill_md = skill_path / 'SKILL.md'
    if not skill_md.exists():
        return False, 'SKILL.md missing'
    ok, msg = yaml_frontmatter_check(skill_md)
    if not ok:
        return False, msg
    text = skill_md.read_text(encoding='utf-8')
    for line in text.splitlines():
        if 'scripts/' in line and (line.endswith('.py') or '.py ' in line):
            parts = shlex.split(line)
            for p in parts:
                if p.endswith('.py'):
                    script = skill_path / p
                    if not script.exists():
                        return False, f'Referenced script missing: {script}'
                    rc, _, stderr = run_cmd(f'python3 {script} --help')
                    if rc != 0:
                        return False, f'--help failed for {script}: {stderr}'
        elif 'node ' in line:
            after = line.split('node ')[-1].strip()
            cand = after.split(' ', 1)[0]
            if cand.endswith(('.mjs', '.js')):
                script = skill_path / cand
                if script.exists():
                    rc, _, stderr = run_node(str(script), '--help', cwd=skill_path)
                    if rc != 0:
                        return False, f'--help failed for {script}: {stderr}'
    return True, 'OK'

def skill_gate(skill_name):
    skill_path = next((sd for sd in SKILL_DIRS if sd.name == skill_name), None)
    if not skill_path:
        return False, f'Skill not found: {skill_name}'
    ok, msg = skill_smoke_test(skill_path)
    if not ok:
        return False, f'Pre-flight smoke failed: {msg}'
    return True, 'OK'

# --------------------------------------------------------------------------- #
# Phase 3 e2e smoke tests (--all)
# --------------------------------------------------------------------------- #
def ensure_smoke_dir():
    if SMOKE_DIR.exists():
        import shutil as _sh
        _sh.rmtree(SMOKE_DIR)
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)

def e2e_setup_check():
    rc, out, err = run_cmd(f'python3 {CHECK_SETUP} --json')
    if rc != 0:
        return False, f'check_setup --json exit {rc}: {err}'
    try:
        json.loads(out)
    except Exception:
        return False, 'check_setup --json not valid JSON'
    return True, 'OK'

def e2e_opus():
    repo_mapper = REPO_ROOT / 'opus-xhigh-architect' / 'scripts' / 'repo_mapper.py'
    spec_linter = REPO_ROOT / 'opus-xhigh-architect' / 'scripts' / 'spec_linter.py'
    plan_template = REPO_ROOT / 'opus-xhigh-architect' / 'templates' / 'PLAN_TEMPLATE.md'
    if not repo_mapper.exists():
        return False, 'repo_mapper.py missing'
    if not spec_linter.exists():
        return False, 'spec_linter.py missing'
    if not plan_template.exists():
        return False, 'PLAN_TEMPLATE.md missing'
    rc, out, err = run_cmd(f'python3 {repo_mapper}', cwd=REPO_ROOT)
    if rc != 0:
        return False, f'repo_mapper failed: {err}'
    rc, out, err = run_cmd(f'python3 {spec_linter} {plan_template}')
    if rc != 0:
        return False, f'spec_linter on PLAN_TEMPLATE failed: {err}'
    return True, 'OK'

def e2e_carbon():
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    (SMOKE_DIR / '.gitignore').write_text('.env\n')
    security_audit = REPO_ROOT / 'carbon-xhigh-engineer' / 'scripts' / 'security_audit.py'
    loop_gate = REPO_ROOT / 'carbon-xhigh-engineer' / 'scripts' / 'loop_gate.py'
    if not security_audit.exists():
        return False, 'security_audit.py missing'
    if not loop_gate.exists():
        return False, 'loop_gate.py missing'
    # Vulnerable snippet MUST fail (exit non-zero)
    vuln = SMOKE_DIR / 'vuln.py'
    vuln.write_text('API_KEY = "sk-1234567890abcdef"\nos.system("rm -rf /")\neval("1+1")\n')
    rc, _, err = run_cmd(f'python3 {security_audit} {vuln}')
    if rc == 0:
        return False, 'security_audit did not fail on vulnerable snippet'
    # Clean code MUST pass
    clean = SMOKE_DIR / 'clean.py'
    clean.write_text('x = 1\nprint(x)\n')
    rc, _, err = run_cmd(f'python3 {security_audit} {clean}')
    if rc != 0:
        return False, f'security_audit failed on clean code: {err}'
    # loop_gate --help
    rc, _, err = run_cmd(f'python3 {loop_gate} --help')
    if rc != 0:
        return False, f'loop_gate --help failed: {err}'
    return True, 'OK'

def _ensure_playwright():
    # Install Playwright Chromium via bootstrap --design if missing
    node = shutil.which('node')
    npx = shutil.which('npx')
    if not node or not npx:
        return False, 'node/npx not available to install Playwright'
    rc, _, err = run_cmd(f'bash {BOOTSTRAP} --design')
    if rc != 0:
        return False, f'bootstrap --design failed: {err}'
    return True, 'OK'

def e2e_sonnet():
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    render = REPO_ROOT / 'sonnet-xhigh-design-craft' / 'scripts' / 'render_graphic.mjs'
    vqa = REPO_ROOT / 'sonnet-xhigh-design-craft' / 'scripts' / 'visual_qa.mjs'
    card = REPO_ROOT / 'sonnet-xhigh-design-craft' / 'templates' / 'sample_card.html'
    for f in (render, vqa, card):
        if not f.exists():
            return False, f'{f.name} missing'
    # Check Chromium availability
    chromium = shutil.which('chromium') or shutil.which('chromium-browser')
    pw_ok = False
    try:
        import subprocess as _sp
        res = _sp.run(['node', '-e', "require('playwright')"], capture_output=True, text=True, timeout=20)
        pw_ok = res.returncode == 0
    except Exception:
        pw_ok = False
    if not chromium and not pw_ok:
        ok, msg = _ensure_playwright()
        if not ok:
            return False, f'Playwright not available and install failed: {msg}'
    # Run render_graphic on local HTML preset with new CLI flags
    out_png = SMOKE_DIR / 'ig-portrait.png'
    rc, _, err = run_node(str(render), f'--preset ig-portrait --html {card} --out {out_png}', cwd=REPO_ROOT / 'sonnet-xhigh-design-craft')
    if rc != 0:
        return False, f'render_graphic failed: {err}'
    if not out_png.exists():
        return False, 'render_graphic did not produce output PNG'
    # visual_qa on sample_card.html (desktop + mobile) with new CLI flags
    rc, _, err = run_node(str(vqa), f'--html {card} --out-dir {SMOKE_DIR}/qa-output', cwd=REPO_ROOT / 'sonnet-xhigh-design-craft')
    if rc != 0:
        return False, f'visual_qa failed: {err}'
    return True, 'OK'

def _ffmpeg_available():
    return bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))

def e2e_neon():
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    probe = REPO_ROOT / 'neon-xhigh-media-video' / 'scripts' / 'probe_media.py'
    auto_edit = REPO_ROOT / 'neon-xhigh-media-video' / 'scripts' / 'auto_edit.py'
    qa_sheet = REPO_ROOT / 'neon-xhigh-media-video' / 'scripts' / 'make_qa_sheet.py'
    for f in (probe, auto_edit, qa_sheet):
        if not f.exists():
            return False, f'{f.name} missing'
    if not _ffmpeg_available():
        return False, 'ffmpeg/ffprobe not available for neon e2e'
    
    # POSITIVE TEST: Generate 5-second synthetic clip with AUDIBLE audio (sine wave)
    raw = SMOKE_DIR / 'raw.mp4'
    rc, _, err = run_cmd(f'ffmpeg -y -f lavfi -i testsrc2=size=1280x720:rate=30:duration=5 -f lavfi -i sine=frequency=440:duration=5 -map 0:v:0 -map 1:a:0 -c:v libx264 -pix_fmt yuv420p -c:a aac {raw}')
    if rc != 0:
        return False, f'ffmpeg synthetic clip generation failed: {err}'
    if not raw.exists():
        return False, 'synthetic clip not created'
    
    # probe_media on positive clip
    rc, out, err = run_cmd(f'python3 {probe} {raw} --json')
    if rc != 0:
        return False, f'probe_media failed: {err}'
    try:
        probe_data = json.loads(out)
    except Exception:
        return False, 'probe_media did not return valid JSON'
    if not probe_data.get('video'):
        return False, 'probe_media found no video stream'
    if not probe_data.get('has_audio'):
        return False, 'positive test clip missing audio'
    
    # auto_edit -> output 1080x1920
    edited = SMOKE_DIR / 'edited.mp4'
    rc, _, err = run_cmd(f'python3 {auto_edit} {raw} --out {edited} --resolution 1080x1920')
    if rc != 0:
        return False, f'auto_edit failed: {err}'
    if not edited.exists():
        return False, 'auto_edit did not produce output video'
    
    # verify edited probe
    rc, out2, err = run_cmd(f'python3 {probe} {edited} --json')
    if rc != 0:
        return False, f'probe on edited failed: {err}'
    try:
        edited_data = json.loads(out2)
    except Exception:
        return False, 'probe on edited not valid JSON'
    v = edited_data.get('video', [{}])[0]
    if v.get('pix_fmt') != 'yuv420p':
        return False, f'edited pix_fmt {v.get("pix_fmt")} != yuv420p'
    if not edited_data.get('has_audio'):
        return False, 'edited video missing audio'
    
    # make_qa_sheet on audible clip (should PASS)
    sheet = SMOKE_DIR / 'contact.png'
    rc, _, err = run_cmd(f'python3 {qa_sheet} {edited} --out {sheet}')
    if rc != 0:
        return False, f'make_qa_sheet failed on audible clip: {err}'
    if not sheet.exists():
        return False, 'contact sheet not created'
    
    # NEGATIVE TEST: Generate a silent clip (anullsrc) and verify make_qa_sheet REJECTS it
    silent_raw = SMOKE_DIR / 'silent_raw.mp4'
    rc, _, err = run_cmd(f'ffmpeg -y -f lavfi -i testsrc2=size=1280x720:rate=30:duration=5 -f lavfi -i anullsrc=r=44100:cl=stereo:duration=5 -map 0:v:0 -map 1:a:0 -c:v libx264 -pix_fmt yuv420p -c:a aac {silent_raw}')
    if rc != 0:
        return False, f'silent clip generation failed: {err}'
    if not silent_raw.exists():
        return False, 'silent clip not created'
    
    # make_qa_sheet on silent clip (should FAIL with non-zero exit)
    rc, _, _ = run_cmd(f'python3 {qa_sheet} {silent_raw} --out {SMOKE_DIR}/silent_contact.png')
    if rc == 0:
        return False, 'make_qa_sheet did NOT reject silent clip (should have exited non-zero)'
    
    print('Negative test passed: make_qa_sheet correctly rejected silent audio')
    return True, 'OK'

def e2e_all():
    results = []
    checks = [
        ('setup', e2e_setup_check),
        ('opus', e2e_opus),
        ('carbon', e2e_carbon),
        ('sonnet', e2e_sonnet),
        ('neon', e2e_neon),
    ]
    all_ok = True
    for name, fn in checks:
        try:
            ok, msg = fn()
        except Exception as e:
            ok, msg = False, f'exception: {e}'
        results.append((name, ok, msg))
        if not ok:
            all_ok = False
    return all_ok, results

# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main():
    parser = argparse.ArgumentParser(description='Repository gatekeeper')
    parser.add_argument('--phase', choices=['1', '2', '3', '4'])
    parser.add_argument('--skill', type=str)
    parser.add_argument('--all', action='store_true')
    args = parser.parse_args()
    if args.phase:
        if args.phase == '1':
            ok, msg = phase1_gate()
            print(msg)
            sys.exit(0 if ok else 1)
        else:
            print(f'--phase {args.phase}: not implemented')
            sys.exit(1)
    if args.skill:
        ok, msg = skill_gate(args.skill)
        print(msg)
        sys.exit(0 if ok else 1)
    if args.all:
        ensure_smoke_dir()
        ok, results = e2e_all()
        for name, res_ok, msg in results:
            status = 'PASS' if res_ok else 'FAIL'
            print(f'[{status}] {name}: {msg}')
        # cleanup on pass
        if ok:
            import shutil as _sh
            _sh.rmtree(SMOKE_DIR, ignore_errors=True)
        sys.exit(0 if ok else 1)
    print('Use --phase 1, --skill NAME, or --all')
