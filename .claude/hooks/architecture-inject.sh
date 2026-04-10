#!/bin/bash
# architecture-inject.sh — SessionStart hook: inject project architecture into context
# Reads ARCHITECTURE.md tree structure and presents it at session start.

if [ ! -f "ARCHITECTURE.md" ]; then
  exit 0
fi

echo '## Project Architecture Reference'
echo ''
echo 'The following directory structure is provided for immediate codebase orientation:'
echo ''
echo '```'
awk '/^```/,/^```/{print}' ARCHITECTURE.md | head -200
echo '```'
echo ''
echo 'Use this structure to quickly locate relevant files when working on tasks.'
exit 0
