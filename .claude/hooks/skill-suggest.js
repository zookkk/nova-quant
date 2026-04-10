#!/usr/bin/env node
// Skill Suggest — PostToolUse hook (ENFORCED)
// Uses userMessage instead of additionalContext to force acknowledgment.
// Lowered threshold (1 match instead of 2) for more aggressive suggestions.
// The agent CANNOT ignore user messages, making skill suggestions mandatory.

const fs = require('fs');
const path = require('path');

const SKILL_PATTERNS = {
  gsd: [
    /\b(plan|planning|phase|milestone|roadmap|backlog|task|todo|epic|sprint)\b/i,
    /\b(implement|build|develop|create|add|new feature|new module|new hook)\b/i,
    /\b(architecture|refactor|migrate|restructure|modular)\b/i,
    /\b(debug|fix|bug|issue|troubleshoot|investigate)\b/i,
    /\b(test|testing|unit test|integration test|e2e|coverage)\b/i,
    /\b(deploy|ci|cd|pipeline|release|ship|merge)\b/i,
    /(规划|计划|阶段|里程碑|路线图|待办|任务|蓝图)/,
    /(实现|构建|开发|创建|添加|新功能|新模块|新hook)/,
    /(架构|重构|迁移|模块化)/,
    /(调试|修复|bug|问题|故障|排查)/,
    /(测试|单元测试|集成测试|覆盖|测试用例)/,
    /(部署|发布|发布|合并|上线)/,
  ],
  'react-best-practices': [
    /\b(react|component|hook|props|state|context|reducer)\b/i,
    /\b(useState|useEffect|useCallback|useMemo|useRef|useContext)\b/i,
    /\b(render|re-render|memo|optimization|performance)\b/i,
    /\b(next\.js|nextjs|ssr|ssg|getServerSideProps|getStaticProps)\b/i,
    /(React|组件|钩子|props|状态|上下文|context)/,
    /(useState|useEffect|useCallback|useMemo|useRef|useContext)/,
    /(渲染|重新渲染|优化|性能|缓存)/,
    /(Next\.js|服务端渲染|静态生成|TypeScript)/,
  ],
  'ui-ux-pro-max': [
    /\b(ui|ux|design|layout|style|css|theme|color|font|typography)\b/i,
    /\b(button|form|input|modal|dialog|dropdown|navigation|menu|tab)\b/i,
    /\b(responsive|mobile|dark mode|light mode|accessibility|a11y)\b/i,
    /\b(animation|transition|interaction|micro-interaction)\b/i,
    /\b(dashboard|page|view|screen|interface|frontend)\b/i,
    /(界面|设计|布局|样式|CSS|主题|颜色|字体|排版)/,
    /(按钮|表单|输入|对话框|菜单|导航|标签页|组件)/,
    /(响应式|移动端|暗色模式|亮色模式|无障碍|可访问性)/,
    /(动画|过渡|交互|微交互|页面设计)/,
    /(仪表板|页面|视图|屏幕|界面|前端|页面布局)/,
  ],
};

function findLastUserMessage() {
  const projectHistory = path.join(process.cwd(), '.claude', 'history.jsonl');
  const globalHistory = path.join(require('os').homedir(), '.claude', 'history.jsonl');

  for (const historyPath of [projectHistory, globalHistory]) {
    try {
      if (!fs.existsSync(historyPath)) continue;
      const lines = fs.readFileSync(historyPath, 'utf8').trim().split('\n');
      for (let i = lines.length - 1; i >= 0; i--) {
        try {
          const entry = JSON.parse(lines[i]);
          if (entry.role === 'user' && entry.content) {
            return typeof entry.content === 'string'
              ? entry.content
              : (entry.content[0]?.text || '');
          }
        } catch {
          continue;
        }
      }
    } catch {
      // silent
    }
  }
  return '';
}

let input = '';
const stdinTimeout = setTimeout(() => process.exit(0), 3000);
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => input += chunk);
process.stdin.on('end', () => {
  clearTimeout(stdinTimeout);
  try {
    const lastUserMessage = findLastUserMessage();

    if (!lastUserMessage || lastUserMessage.length < 3) {
      process.exit(0);
    }

    const suggestions = [];

    for (const [skillName, patterns] of Object.entries(SKILL_PATTERNS)) {
      const matchCount = patterns.reduce((count, pattern) => {
        return count + (pattern.test(lastUserMessage) ? 1 : 0);
      }, 0);

      // Lowered threshold: 1 match instead of 2 for more aggressive suggestions
      if (matchCount >= 1) {
        suggestions.push(skillName);
      }
    }

    if (suggestions.length === 0) {
      process.exit(0);
    }

    const skillHints = suggestions.map(s => {
      if (s === 'gsd') return '`/gsd-plan-phase` (plan first) or `/gsd-execute-phase` (implement)';
      if (s === 'react-best-practices') return '`react-best-practices` for React/TypeScript work';
      if (s === 'ui-ux-pro-max') return '`ui-ux-pro-max` for UI/UX design decisions';
      return s;
    });

    // Use userMessage instead of additionalContext — agent CANNOT ignore this
    const output = {
      hookSpecificOutput: {
        hookEventName: 'PostToolUse',
        userMessage: `⚠️ SKILL REQUIRED: Your request matches ${skillHints.join(', ')}. You MUST invoke the appropriate skill before proceeding. Do not attempt to implement without using these skills.`,
      },
    };

    process.stdout.write(JSON.stringify(output));
  } catch {
    process.exit(0);
  }
});
