# PLAN Template — Architectural Spec (Opus XHigh)

## Goal & Non-Goals
- **Goal:** (one sentence: exactly what this plan delivers)
- **Non-Goals:** (explicit out-of-scope boundaries)

## System Architecture
- **Module boundaries:** (list modules and their responsibilities)
- **Data flow:** (describe how data moves between modules)
- **File tree:** (show relevant file layout)
- **State ownership:** (who owns which state / config / database / cache)

## Failure Mode Matrix
| # | Failure Mode | Trigger | Mitigation |
|---|--------------|---------|------------|
| 1 | Bad inputs | malformed or missing user input | validate schema early; return structured errors |
| 2 | Race conditions | concurrent writes / parallel execution | use locks or idempotent keys; serialize critical sections |
| 3 | Missing env vars | required config absent at runtime | preflight check fails fast with clear message |
| 4 | Large files | oversized inputs blow memory | stream / chunk processing; set size limits |
| 5 | Cross-platform paths | POSIX vs Windows path separators | use pathlib / os.path; never hardcode separators |
| 6 | API timeouts | external service slow or down | retry with backoff; circuit breaker; graceful degradation |

## Verification Contract
```bash
# Run preflight check
python3 scripts/check_setup.py --json
# Expect exit code 0
```
Expected exit code: `0`
