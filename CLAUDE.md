# CLAUDE.md — Agent 行为指南

## 核心原则

**构建者模式**：可运行代码优先 → 小步修改 → 每次修改后 `cd frontend/web && npm run build`

**沟通**：简洁直接，结论先行，代码引用用 `file:line` 格式

## 关键路由

| 需求 | 文件 |
|---|---|
| 颜色/字体/间距 | `frontend/web/src/index.css` |
| 布局/标签页 | `frontend/web/src/App.tsx` + `App.css` |
| 新组件 | `frontend/web/src/components/<领域>/<Name>.tsx` |
| 图表 | `frontend/web/src/components/chart/KlineChart.tsx` |
| 交易 | `frontend/web/src/components/trading/OrderPanel.tsx` |
| 架构文档 | `node .claude/scripts/update-architecture.js` |

## 设计令牌

```css
--color-bg-base: #0a0f1a; --color-bg-secondary: #111827;
--color-up: #ff4d4f; --color-down: #52c41a; --color-primary: #3b82f6;
--font-mono: 'JetBrains Mono', monospace;
--space-1:4px; --space-2:8px; --space-3:12px; --space-4:16px; --space-5:20px; --space-6:24px; --space-8:32px;
```

## 自动化

- **SessionStart Hook**：自动注入 `ARCHITECTURE.md`
- **PostToolUse Hook**：源码变化时自动更新 `ARCHITECTURE.md`

## 详细文档

- **编码规范** → [`CODING-SPEC.md`](./CODING-SPEC.md)
- **架构文档** → [`ARCHITECTURE.md`](./ARCHITECTURE.md)
- **领域知识** → [`DOMAIN.md`](./DOMAIN.md)

## 必须遵守

✅ 编辑前先阅读文件 · 每次修改后构建 · 颜色间距用CSS变量 · 使用TypeScript类型
❌ 不硬编码值 · 不使用any · 不修改未读文件 · 不添加未询问的依赖
