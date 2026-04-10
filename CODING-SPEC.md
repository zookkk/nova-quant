# 编码规范 — Quant Platform

量化交易平台项目的编码标准与约定。详细项目结构见 [`ARCHITECTURE.md`](./ARCHITECTURE.md)。

---

## 目录

1. [指导原则](#1-指导原则)
2. [前端规范](#2-前端规范)
3. [后端规范](#3-后端规范)
4. [测试规范](#4-测试规范)
5. [代码审查清单](#5-代码审查清单)

---

## 1. 指导原则

### 组件架构
- **单一职责**：每个组件只做一件事
- **组合优于继承**：优先使用组件组合而非类继承
- **数据向下，事件向上**：props 传递数据，回调传递事件

### 代码质量
- **类型安全优先**：props 和数据结构始终使用 TypeScript 接口
- **拒绝魔法数字**：提取为有描述性名称的常量
- **快速失败**：在组件边界验证输入

### 性能
- **计算密集型用 useMemo**
- **作为 props 的函数用 useCallback**
- **大组件考虑代码分割**
- **超过 50 项的列表使用虚拟滚动**

---

## 2. 前端规范

### 2.1 组件结构模板
```tsx
// 1. 导入
import { useState, useEffect } from 'react'
import './ComponentName.css'

// 2. 类型/接口
export interface ComponentProps {
  prop1: string
  prop2?: number
  onAction?: () => void
}

// 3. 常量
const DEFAULT_VALUE = 'example'

// 4. 辅助函数
function helperFunction(input: string): string {
  return input.trim()
}

// 5. 主组件
export function ComponentName({ prop1, prop2, onAction }: ComponentProps) {
  const [state, setState] = useState(DEFAULT_VALUE)
  const handleClick = () => { onAction?.() }
  return <div className="component-name">{/* JSX */}</div>
}
```

### 2.2 组件规模限制
| 指标 | 限制 | 处理 |
|---|---|---|
| 每文件行数 | 300 | 超出则拆分 |
| 每函数行数 | 50 | 提取子函数 |
| JSX 嵌套深度 | 4 层 | 提取子组件 |
| 每组件 props 数量 | 8 | 使用 props 对象或拆分 |

### 2.3 何时拆分组件
- 文件超过 300 行
- 组件处理多个不相关的关注点
- JSX 嵌套超过 4 层
- 组件有超过 8 个 props
- 相同逻辑在 2 个以上地方重复 → 提取为 hook

### 2.4 自定义 Hook 模式
```tsx
export function useMarketData(symbol: string, exchange: string, start: string, end: string) {
  const [data, setData] = useState<OHLCVData[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!symbol) return
    // 获取数据
  }, [symbol, exchange, start, end])

  return { data, loading, error }
}
```

### 2.5 TypeScript 约定

#### 类型定义
```tsx
// 导出接口供跨组件使用
export interface OrderRecord {
  orderId: string
  symbol: string
}

// 使用类型联合表示有限集合
type OrderStatus = 'pending' | 'partial' | 'filled' | 'cancelled' | 'rejected'
```

#### 避免使用 `any`
- 使用 `unknown` + 类型守卫代替 `any`
- 对字面量类型使用 `as const`
- 对可复用类型安全工具使用泛型

### 2.6 CSS 与主题

#### 设计令牌（CSS 变量）
所有样式必须使用 `index.css` 中定义的设计令牌：

```css
/* 颜色 */
--color-bg-base: #0a0f1a;
--color-up: #ff4d4f;
--color-down: #52c41a;
--color-primary: #3b82f6;
--color-border: rgba(255,255,255,0.08);

/* 字体 */
--font-sans: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
--font-mono: 'JetBrains Mono', 'SF Mono', monospace;

/* 间距 */
--space-1: 4px; --space-2: 8px; --space-3: 12px; --space-4: 16px;
--space-5: 20px; --space-6: 24px; --space-8: 32px;

/* 效果 */
--radius-sm: 4px; --radius-md: 8px; --radius-lg: 12px;
--transition-fast: 150ms ease;
```

#### 禁止硬编码值
```css
/* ❌ 错误 */
color: #ff4d4f;
padding: 16px;

/* ✅ 正确 */
color: var(--color-up);
padding: var(--space-4);
```

### 2.7 Mock 数据约定
- Mock 数据放在组件文件内部
- 导出接口，mock 数据保持私有
- 用 `// Mock 数据` 注释清晰标记

---

## 3. 后端规范

### 3.1 代码风格
- 遵循 [PEP 8](https://pep8.org/) 规范
- 使用 4 个空格缩进，禁止 Tab
- 每行不超过 100 个字符
- 使用 `black` 格式化代码
- 使用 `isort` 排序导入
- 使用 `flake8` 检查风格问题

### 3.2 类型注解
- 所有公共函数必须有类型注解
- 使用 `typing` 模块的类型（`List`, `Dict`, `Optional`, `Union`）
- 复杂类型使用 `TypedDict` 或 `dataclass`

```python
from typing import List, Optional
from dataclasses import dataclass

@dataclass
class Order:
    symbol: str
    exchange: str
    quantity: int
    price: Optional[float] = None

def submit_order(order: Order) -> bool:
    """提交订单"""
    pass
```

### 3.3 文档字符串
- 所有公共模块、类、函数必须有 docstring
- 使用 Google 风格 docstring

```python
def calculate_pnl(entries: List[Trade], exit_price: float) -> float:
    """计算盈亏

    Args:
        entries: 入场交易记录列表
        exit_price: 出场价格

    Returns:
        盈亏金额（正数表示盈利）
    """
    pass
```

### 3.4 错误处理
- 定义自定义异常类
- 不要在顶层捕获所有异常
- 使用 `logging` 而非 `print`

```python
class OrderExecutionError(Exception):
    """订单执行异常"""
    pass

def execute(order: Order) -> None:
    try:
        pass
    except ConnectionError as e:
        logger.error(f"连接失败: {e}")
        raise OrderExecutionError(f"无法执行订单: {order.symbol}") from e
```

### 3.5 配置管理
- 使用 `pydantic` 的 `BaseSettings` 管理配置
- 敏感信息通过环境变量注入

```python
from pydantic import BaseSettings

class Settings(BaseSettings):
    database_url: str
    api_key: str
    debug: bool = False

    class Config:
        env_file = ".env"
```

### 3.6 异步编程
- I/O 密集型操作使用 `async/await`
- CPU 密集型操作使用 `multiprocessing`
- 使用 `asyncio.Semaphore` 控制并发

---

## 4. 测试规范

### 前端测试
- 关键组件编写单元测试
- 使用 `@testing-library/react`
- 测试用户交互而非实现细节

### 后端测试
- 单元测试覆盖率 ≥ 80%
- 使用 `pytest` 作为测试框架
- 测试文件名以 `test_` 开头
- 使用 `pytest-asyncio` 测试异步代码

---

## 4. 代码审查清单

### TypeScript/前端
- [ ] TypeScript 编译无错误
- [ ] 组件文件 ≤ 300 行
- [ ] 所有 props 都有 TypeScript 类型
- [ ] CSS 使用设计令牌（无硬编码值）
- [ ] 无未使用的导入或变量
- [ ] Mock 数据有清晰标记
- [ ] 处理了空/加载/错误状态
- [ ] 中文标签正确
- [ ] 构建通过：`npm run build`

### Python/后端
- [ ] 通过 `flake8` 检查
- [ ] 通过 `black` 格式化
- [ ] 所有公共函数有类型注解
- [ ] 所有公共函数有 docstring
- [ ] 测试覆盖率 ≥ 80%
- [ ] 无硬编码配置（使用环境变量）
- [ ] 异常有清晰的消息
- [ ] 日志使用 `logging` 模块
