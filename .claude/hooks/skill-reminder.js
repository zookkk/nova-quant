#!/usr/bin/env node
// Skill Reminder — SessionStart hook (ENFORCED)
// This hook uses userMessage instead of additionalContext to force the agent
// to acknowledge available skills. The agent CANNOT ignore user messages.

const output = {
  hookSpecificOutput: {
    hookEventName: 'SessionStart',
    additionalContext: '⚠️ 本项目必须遵守以下技能使用协议 / MANDATORY SKILL PROTOCOL:\n\n' +
      '中文版本 / Chinese:\n' +
      '本项目要求使用以下技能 — 不要尝试在不使用这些技能的情况下实现：\n\n' +
      '  1. `/gsd-plan-phase` — 在任何实现之前。始终先规划。\n' +
      '  2. `/gsd-execute-phase` — 用于所有代码更改，原子化提交。\n' +
      '  3. `react-best-practices` — 用于任何 React/TypeScript 组件工作。\n' +
      '  4. `ui-ux-pro-max` — 用于任何 页面布局/UI/UX/设计相关的更改。\n' +
      '  5. `/gsd-code-review` — 在任何 PR 或合并之前。\n\n' +
      '🚫 不要：跳过规划、直接实现、或声称技能"不必要"。\n' +
      '✅ 要：在开始任何任务之前调用适当的技能。\n\n' +
      '---\n\n' +
      'English Version / 英文版本:\n' +
      'This project REQUIRES using the following skills — do NOT attempt to implement without them:\n\n' +
      '  1. `/gsd-plan-phase` — BEFORE any implementation. Always plan first.\n' +
      '  2. `/gsd-execute-phase` — For all code changes with atomic commits.\n' +
      '  3. `react-best-practices` — For ANY React/TypeScript component work.\n' +
      '  4. `ui-ux-pro-max` — For ANY UI/UX/design-related changes.\n' +
      '  5. `/gsd-code-review` — BEFORE any PR or merge.\n\n' +
      '🚫 DO NOT: skip planning, implement directly, or claim a skill is "unnecessary".\n' +
      '✅ DO: invoke the appropriate skill BEFORE starting work on any task.',
  },
};

process.stdout.write(JSON.stringify(output));
