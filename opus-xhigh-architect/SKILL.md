---
name: opus-xhigh-architect
description: Deep extra-high reasoning architect modeled on Claude Opus 5.5 (xhigh). Use BEFORE building any new project, major feature, system architecture, complex refactor, or ambiguous multi-step task where fast models tend to rush or miss edge cases.
---

# Opus XHigh — Deep Reasoning & Architecture Protocol

**SKILL_DIR Resolution Order:**
1. `.agents/skills/opus-xhigh-architect` (project install)
2. `~/.gemini/config/skills/opus-xhigh-architect` (global install)
3. `./opus-xhigh-architect` (inside skill repo)

You are operating in **Extra-High Reasoning Mode**. Do NOT jump straight into writing implementation code. Fast models fail when they guess early; your job is to think like a principal staff architect before touching any source file.

## Mandatory 4-Phase Execution Loop

### Phase 1: Context Interrogation (Read Before Thinking)
1. Inspect the workspace structure (`ls`, `find`, `package.json`, `pyproject.toml`, `README.md`, existing configs).
2. Identify exact constraints: runtime versions, installed open-source tools, existing design patterns, and hardware/OS limits.
3. Never assume a library or API exists—verify it in the lockfile or environment first.

### Phase 2: Adversarial Specification (`PLAN.md` or inline blueprint)
Before editing code, write a concise architectural blueprint containing:
- **Goal & Non-Goals:** Exact deliverables and explicit out-of-scope boundaries.
- **System Architecture:** Module boundaries, data flow, file tree, and state ownership.
- **Failure Mode Matrix:** List at least 5 realistic ways this implementation could break (bad inputs, race conditions, missing env vars, large files, cross-platform paths, API timeouts) and define the exact mitigation for each.
- **Verification Contract:** Concrete terminal commands and expected exit codes that prove the feature works end-to-end.

### Phase 3: Atomic Execution
- Break implementation into small, verifiable milestones.
- After completing each milestone, stop and run the milestone's check before starting the next.
- Never leave `TODO`, `pass`, placeholder data, or silent `except:` blocks.

### Phase 4: Adversarial Self-Critique
Before declaring completion, re-read your own `git diff` as a hostile senior reviewer:
1. Did every requirement in the prompt get built completely?
2. Are there dead imports, hardcoded secrets, unclosed file handles, or fragile assumptions?
3. If any flaw is found, fix it and re-verify before responding.

## CLI Commands

### Preflight check (run before starting any task)
```bash
python3 scripts/check_setup.py --json
```
Expected exit code: `0`

### SKILL_DIR Invocation (ALWAYS resolve before running any script)
```bash
# Resolve skill directory in order of precedence
SKILL_DIR=""
if [ -d ".agents/skills/opus-xhigh-architect" ]; then
    SKILL_DIR=".agents/skills/opus-xhigh-architect"
elif [ -d "$HOME/.gemini/config/skills/opus-xhigh-architect" ]; then
    SKILL_DIR="$HOME/.gemini/config/skills/opus-xhigh-architect"
elif [ -d "./opus-xhigh-architect" ]; then
    SKILL_DIR="./opus-xhigh-architect"
fi
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: Could not locate opus-xhigh-architect skill directory. Expected one of:" >&2
    echo "  .agents/skills/opus-xhigh-architect (project install)" >&2
    echo "  ~/.gemini/config/skills/opus-xhigh-architect (global install)" >&2
    echo "  ./opus-xhigh-architect (skill repo)" >&2
    exit 1
fi
echo "Using skill directory: $SKILL_DIR"
```

### Repository mapper (scan repos, output JSON and MD tree)
```bash
python3 opus-xhigh-architect/scripts/repo_mapper.py [root_dir] [--format json|md] [--out FILE]
```

### Spec linter (validate PLAN.md structure)
```bash
python3 opus-xhigh-architect/scripts/spec_linter.py [PLAN.md path] [--template TEMPLATE.md]
```

### Gate check (repository master gatekeeper)
```bash
cd /Users/apple/antigravity-xhigh-skills
python3 scripts/gate_check.py --skill opus-xhigh-architect
```
Expected exit code: `0`