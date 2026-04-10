#!/usr/bin/env node
// update-architecture.js — Auto-generate ARCHITECTURE.md from project structure
// Scans apps/, services/, packages/, infrastructure/ and generates a tree with descriptions.

const fs = require('fs');
const path = require('path');

const ROOT = process.cwd();
const ARCH_FILE = path.join(ROOT, 'ARCHITECTURE.md');

// Known directory descriptions
const DESCRIPTIONS = {
  // Root configs
  'package.json': '根 monorepo 配置，workspace 脚本和共享依赖',
  'pnpm-workspace.yaml': 'PNPM workspace 定义（apps/、packages/、services/）',
  '.eslintrc.json': '共享 ESLint 配置（TypeScript/React）',
  '.prettierrc': '代码格式化规则',
  '.editorconfig': '编辑器统一配置',
  '.gitignore': 'Git 忽略规则',
  'README.md': '项目概述和快速启动指南',
  'PROJECT_SUMMARY.md': '完整项目总结（技术栈、API 文档）',
  'API.md': 'API 端点文档',
  'DEPLOYMENT.md': '部署说明',
  'ARCHITECTURE.md': '本文件 — 项目目录索引',

  // .claude/
  '.claude/': '.claude/',
  'settings.local.json': 'Claude Code 权限和技能访问配置',
  'settings.json': '项目级 hook 和配置',

  // .github/
  '.github/': '.github/',
  'workflows/ci.yml': 'CI/CD 自动化测试和构建流水线',

  // .planning/
  '.planning/': '.planning/',
  'PROJECT.md': '项目章程和高层概述',
  'REQUIREMENTS.md': '详细需求规格',
  'ROADMAP.md': '项目路线图和里程碑',
  'STATE.md': '当前项目状态和进度追踪',
  'config.json': 'GSD 框架配置',

  // apps/ (deprecated, should be empty)
  'apps/': '（已废弃，已迁移到 services/ 和 frontend/）',

  // services/
  'services/': '后端微服务',
  'services/api-gateway/': 'FastAPI API 网关',
  'services/api-gateway/src/': 'API 网关源代码',
  'services/market-data/': '行情数据服务（Tushare Pro + AKShare）',
  'services/market-data/src/': '服务源代码',
  'services/backtest/': '回测引擎服务（基于 Vn.py）',
  'services/backtest/src/': '回测服务源代码',
  'services/order-execution/': '订单执行服务',
  'services/order-execution/src/': '订单执行源代码',
  'services/risk-management/': '风控服务',
  'services/risk-management/src/': '风控服务源代码',
  'services/decision-logger/': '决策日志服务',
  'services/decision-logger/src/': '决策日志源代码',
  'services/worker/': 'Celery 异步任务 Worker',
  'services/worker/src/': 'Worker 源代码',

  // frontend/
  'frontend/': '前端应用',
  'frontend/web/': 'React Web 应用（Vite + TS + ECharts 6.0）',
  'frontend/web/src/': '前端源代码',
  'frontend/web/src/components/': 'React 组件库',
  'frontend/web/src/hooks/': '自定义 React hooks',
  'frontend/web/src/services/': 'API 和服务层',
  'frontend/web/src/utils/': '工具函数',
  'frontend/shared/': '前端共享组件库',
  'frontend/shared/src/': '共享组件源代码',

  // packages/ (updated names)
  'packages/': '共享库',
  'packages/shared-types/': 'TypeScript 共享类型定义',
  'packages/shared-types/src/': '类型定义源代码',
  'packages/shared-types/src/api/': 'API 请求/响应类型',
  'packages/shared-types/src/models/': '业务数据模型',
  'packages/shared-utils/': '共享工具函数库',
  'packages/shared-utils/src/': '工具函数源代码',
  'packages/sdk-python/': 'Python 策略开发 SDK',
  'packages/sdk-python/quant/': 'SDK 源代码',

  // infrastructure/
  'infrastructure/': '部署基础设施',
  'infrastructure/docker/': 'Docker 配置',
  'infrastructure/docker/init-db/': '数据库初始化脚本',

  // examples/
  'examples/': '策略示例',
};

// Files/dirs to skip
const SKIP = new Set([
  'node_modules', '.git', 'dist', 'build', '__pycache__',
  '.pytest_cache', '.venv', 'venv', '.claude/hooks',
  '.planning/research', '.github/workflows',
]);

// Extensions to skip
const SKIP_EXT = new Set([
  '.pyc', '.pyo', '.so', '.egg-info',
  '.log', '.tmp', '.bak', '.swp',
]);

function shouldSkip(name) {
  return SKIP.has(name) || SKIP_EXT.has(path.extname(name));
}

function getDescription(filePath) {
  // Try exact match first
  if (DESCRIPTIONS[filePath]) return DESCRIPTIONS[filePath];

  // Try basename match
  const base = path.basename(filePath);
  if (DESCRIPTIONS[base]) return DESCRIPTIONS[base];

  // Try parent dir + name
  const dir = path.dirname(filePath);
  const parentDir = path.basename(dir);
  const key = `${parentDir}/${base}`;
  if (DESCRIPTIONS[key]) return DESCRIPTIONS[key];

  // Auto-generate description based on file type
  const ext = path.extname(filePath);
  switch (ext) {
    case '.tsx': return `${base} — React 组件`;
    case '.ts':
      if (filePath.includes('types')) return `${base} — TypeScript 类型定义`;
      if (filePath.includes('utils')) return `${base} — 工具函数`;
      return `${base} — TypeScript 模块`;
    case '.py':
      if (base === '__init__.py') return '包初始化';
      if (base === 'config.py') return '配置管理';
      if (base === 'main.py') return '应用入口';
      if (base === 'models.py') return '数据模型';
      if (base === 'tasks.py') return 'Celery 任务定义';
      if (base === 'engine.py') return '核心引擎';
      if (base === 'service.py') return '业务逻辑服务';
      return `${base} — Python 模块`;
    case '.json': return `${base} — 配置文件`;
    case '.yml':
    case '.yaml': return `${base} — YAML 配置`;
    case '.css': return `${base} — 样式文件`;
    case '.html': return `${base} — HTML 模板`;
    case '.md': return `${base} — 文档`;
    case '.sql': return `${base} — SQL 脚本`;
    case '.sh': return `${base} — Shell 脚本`;
    case '.txt': return `${base} — 文本文件`;
    default: return `${base}`;
  }
}

function buildTree(dir, prefix = '', isLast = true, depth = 0, maxDepth = 4) {
  const lines = [];
  if (depth > maxDepth) return lines;

  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return lines;
  }

  entries.sort((a, b) => {
    // Directories first, then files, both alphabetically
    if (a.isDirectory() && !b.isDirectory()) return -1;
    if (!a.isDirectory() && b.isDirectory()) return 1;
    return a.name.localeCompare(b.name, 'en');
  });

  entries = entries.filter(e => !shouldSkip(e.name));

  for (let i = 0; i < entries.length; i++) {
    const entry = entries[i];
    const last = i === entries.length - 1;
    const connector = last ? '└── ' : '├── ';
    const childPrefix = prefix + (last ? '    ' : '│   ');

    const relativePath = path.relative(ROOT, path.join(dir, entry.name));
    const desc = getDescription(relativePath);

    if (entry.isDirectory()) {
      lines.push(`${prefix}${connector}${entry.name}/`);
      lines.push(...buildTree(path.join(dir, entry.name), childPrefix, last, depth + 1, maxDepth));
    } else {
      lines.push(`${prefix}${connector}${entry.name} # ${desc}`);
    }
  }

  return lines;
}

function generate() {
  const header = `# ARCHITECTURE.md — 项目目录索引

> 用于 Claude 快速理解 quant-platform 的目录结构和模块职责

---
`;

  const treeLines = buildTree(ROOT);
  const tree = '```\nquant-platform/\n│\n' + treeLines.map(l => '├── ' + l.substring(4)).join('\n').replace('├── ├──', '├──').replace('├── └──', '└──') + '\n```';

  // Simpler approach: just output the tree directly
  const treeContent = buildTree(ROOT).join('\n');

  const footer = `

---

## 技术栈

| 层级 | 技术 |
|------|------|
| **前端** | React 19 + TypeScript + Vite + ECharts 6.0 |
| **后端** | FastAPI + Python 3.10 |
| **数据库** | PostgreSQL 15 + TimescaleDB |
| **缓存/队列** | Redis + Celery |
| **回测引擎** | Vn.py |
| **数据源** | Tushare Pro（主） + AKShare（辅） |
| **部署** | Docker Compose |
| **包管理** | pnpm（Node） + pip（Python） |

## 项目状态

- **Milestone**: v1（全部 8 阶段已完成）
- **架构模式**: 微服务 + monorepo
- **代码语言**: TypeScript + Python
`;

  // Build the tree with proper formatting
  let output = header + '\n';
  output += '```\n';
  output += 'quant-platform/\n';

  const rootEntries = fs.readdirSync(ROOT, { withFileTypes: true })
    .filter(e => !shouldSkip(e.name))
    .sort((a, b) => {
      if (a.isDirectory() && !b.isDirectory()) return -1;
      if (!a.isDirectory() && b.isDirectory()) return 1;
      return a.name.localeCompare(b.name, 'en');
    });

  for (let i = 0; i < rootEntries.length; i++) {
    const entry = rootEntries[i];
    const last = i === rootEntries.length - 1;
    const connector = last ? '└── ' : '├── ';
    const childPrefix = last ? '    ' : '│   ';

    const relPath = path.join(ROOT, entry.name);
    const rel = path.relative(ROOT, relPath);
    const desc = getDescription(rel);

    if (entry.isDirectory()) {
      output += `${connector}${entry.name}/\n`;
      output += buildSubTree(relPath, childPrefix, last, 1);
    } else {
      output += `${connector}${entry.name} # ${desc}\n`;
    }
  }

  output += '```\n';
  output += footer;

  fs.writeFileSync(ARCH_FILE, output, 'utf8');
  console.log(`✅ ARCHITECTURE.md updated with ${treeContent.split('\n').length} entries`);
}

function buildSubTree(dir, prefix, isLast, depth, maxDepth = 3) {
  let lines = '';
  if (depth > maxDepth) return lines;

  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return lines;
  }

  entries = entries.filter(e => !shouldSkip(e.name))
    .sort((a, b) => {
      if (a.isDirectory() && !b.isDirectory()) return -1;
      if (!a.isDirectory() && b.isDirectory()) return 1;
      return a.name.localeCompare(b.name, 'en');
    });

  for (let i = 0; i < entries.length; i++) {
    const entry = entries[i];
    const last = i === entries.length - 1;
    const connector = last ? '└── ' : '├── ';
    const childPrefix = prefix + (last ? '    ' : '│   ');

    const relPath = path.relative(ROOT, path.join(dir, entry.name));
    const desc = getDescription(relPath);

    if (entry.isDirectory()) {
      lines += `${prefix}${connector}${entry.name}/\n`;
      lines += buildSubTree(path.join(dir, entry.name), childPrefix, last, depth + 1, maxDepth);
    } else {
      lines += `${prefix}${connector}${entry.name} # ${desc}\n`;
    }
  }

  return lines;
}

generate();
