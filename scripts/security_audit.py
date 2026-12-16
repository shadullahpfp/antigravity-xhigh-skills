#!/usr/bin/env python3
import argparse, json, os, pathlib, re, sys

def scan_files(root):
    issues = []
    # Patterns for potential secrets or dangerous calls
    dangerous_patterns = [
        (re.compile(r'eval\s*\('), 'Use of eval() detected'),
        (re.compile(r'exec\s*\('), 'Use of exec() detected'),
        (re.compile(r'(api_key|password|secret|token)\s*='), 'Potential hardcoded secret'),
    ]
    
    # Required files
    required_files = ['.env', '.gitignore']
    
    # Check for missing files
    for rf in required_files:
        if not (root / rf).exists():
            issues.append({'severity': 'high', 'message': f'Missing required project file: {rf}'})
            
    # Scan files
    for path in root.rglob('*'):
        if path.is_file() and path.suffix in ['.py', '.sh', '.js', '.mjs']:
            try:
                content = path.read_text(encoding='utf-8')
                for pattern, msg in dangerous_patterns:
                    if pattern.search(content):
                        issues.append({'severity': 'high', 'message': f'{msg} in {path}'})
            except Exception as e:
                pass
                
    return issues

def main():
    parser = argparse.ArgumentParser(description='Security audit tool')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    
    root = pathlib.Path(__file__).parent.parent.resolve()
    issues = scan_files(root)
    
    if args.json:
        print(json.dumps(issues, indent=2))
    
    # Return exit code non-zero if high severity issues exist
    high_issues = [i for i in issues if i['severity'] == 'high']
    if high_issues:
        sys.exit(1)
    sys.exit(0)

if __name__ == '__main__':
    main()
