---
name: carbon-xhigh-engineer
description: Carbon skill toolchain for engineering tasks.
---
# Carbon Skill Toolchain

**SKILL_DIR Resolution Order:**
1. `.agents/skills/carbon-xhigh-engineer` (project install)
2. `~/.gemini/config/skills/carbon-xhigh-engineer` (global install)
3. `./carbon-xhigh-engineer` (inside skill repo)

This skill provides engineering tools for carbon-xhigh-engineer.

## Usage

Run preflight checks before starting:
```bash
python3 scripts/check_setup.py
```

**SKILL_DIR Invocation (ALWAYS resolve before running any script):**
```bash
# Resolve skill directory in order of precedence
SKILL_DIR=""
if [ -d ".agents/skills/carbon-xhigh-engineer" ]; then
    SKILL_DIR=".agents/skills/carbon-xhigh-engineer"
elif [ -d "$HOME/.gemini/config/skills/carbon-xhigh-engineer" ]; then
    SKILL_DIR="$HOME/.gemini/config/skills/carbon-xhigh-engineer"
elif [ -d "./carbon-xhigh-engineer" ]; then
    SKILL_DIR="./carbon-xhigh-engineer"
fi
if [ -z "$SKILL_DIR" ]; then
    echo "ERROR: Could not locate carbon-xhigh-engineer skill directory. Expected one of:" >&2
    echo "  .agents/skills/carbon-xhigh-engineer (project install)" >&2
    echo "  ~/.gemini/config/skills/carbon-xhigh-engineer (global install)" >&2
    echo "  ./carbon-xhigh-engineer (skill repo)" >&2
    exit 1
fi
echo "Using skill directory: $SKILL_DIR"
```

Run security audit:
```bash
python3 "$SKILL_DIR/scripts/security_audit.py"
```

Run project loop gate:
```bash
python3 "$SKILL_DIR/scripts/loop_gate.py"
```