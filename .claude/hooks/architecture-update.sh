#!/bin/bash
# architecture-update.sh — PostToolUse hook: auto-update ARCHITECTURE.md when files change
# Detects file additions, deletions, and semantic changes, then regenerates the tree.
#
# Triggers on: Write, Edit, Bash (file operations)
# Skips: .planning/, .git/, node_modules/, memory/, .md files (except ARCHITECTURE.md itself)

ARCH_FILE="ARCHITECTURE.md"

# Skip if the changed file is ARCHITECTURE.md itself (avoid loops)
if [ -n "$CLAUDE_CODE_LAST_TOOL_OUTPUT" ]; then
  LAST_FILE="$CLAUDE_CODE_LAST_TOOL_OUTPUT"
  if [[ "$LAST_FILE" == *"$ARCH_FILE"* ]]; then
    exit 0
  fi
fi

# Skip non-source file changes
should_skip() {
  local path="$1"
  case "$path" in
    .planning/*|.git/*|node_modules/*|*.md|*.json|*.lock|*.log)
      # But don't skip if it's a config file that affects structure
      if [[ "$path" == "package.json" ]] || [[ "$path" == "pnpm-workspace.yaml" ]]; then
        return 1
      fi
      return 0
      ;;
    */__pycache__/*|*/.pytest_cache/*|*/dist/*|*/build/*)
      return 0
      ;;
  esac
  return 1
}

# Get the last modified file from the tool use
# This is a simplified approach - in practice, the hook system should pass the file
if [ -z "$WATCHED_FILE" ]; then
  # No specific file tracked, do a quick check for recent changes
  RECENT=$(find apps services packages -type f \( -name "*.py" -o -name "*.ts" -o -name "*.tsx" -o -name "*.js" \) -mmin -1 2>/dev/null | head -5)
  if [ -z "$RECENT" ]; then
    exit 0
  fi
fi

# Check if any skipped files
for f in $RECENT; do
  if should_skip "$f"; then
    continue
  fi
  # A relevant source file changed - trigger update
  echo "## Architecture Update Detected"
  echo "Source file changed: $f"
  echo ""
  if [ -f ".claude/scripts/update-architecture.js" ]; then
    echo "Auto-updating ARCHITECTURE.md..."
    node .claude/scripts/update-architecture.js
    echo ""
    echo "✅ ARCHITECTURE.md updated automatically."
  else
    echo "ARCHITECTURE.md may need manual update if new directories or files were added."
    echo "Run: node .claude/scripts/update-architecture.js"
  fi
  exit 0
done

exit 0
