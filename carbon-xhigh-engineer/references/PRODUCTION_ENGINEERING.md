# Production Engineering & Root-Cause Debugging Protocol (Carbon XHigh v3)

## 1. Root-Cause Debugging Loop (No Guessing)
1. **Reproduce deterministically** — capture exact command, input, status code, and traceback.
2. **Isolate the smallest failing unit** — binary-search layers (UI -> network -> handler -> query -> binary/file).
3. **Read the real stderr/stack trace** — verify hypotheses against runtime data, never edit blindly.
4. **Fix the root cause** — never silence exceptions, delete failing tests, or relax gate assertions.
5. **Prove recovery** — re-run the failing test PLUS `loop_gate.py` and `security_audit.py` until exit `0`.

## 2. Production Code Standards
- Handle error states, empty states, timeouts, and non-zero subprocess exits explicitly.
- Use `pathlib.Path` (Python) and `path.resolve` (Node) so paths with spaces and cross-platform separators never break.
- Stream/chunk large files and bound subprocess timeouts.
- Write atomic commits only after every relevant gate exits `0`.

## 3. Verification Stack
- Static security: `python3 "$SKILL_DIR/scripts/security_audit.py" .`
- Full CI gate: `python3 "$SKILL_DIR/scripts/loop_gate.py" .`
- Local API smoke: `python3 "$SKILL_DIR/scripts/api_smoke.py" --url http://127.0.0.1:<port>/health --expect-status 200 --expect-keys ok`
