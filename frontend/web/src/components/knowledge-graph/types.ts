/**
 * 知识图谱类型定义（增强版）
 */

export interface GraphNode {
  id: string;
  label: string;       // 节点类型: STOCK, INDUSTRY, CONCEPT, INDEX, EVENT, MACRO
  name: string;        // 显示名称
  properties: Record<string, any>;
  x?: number;
  y?: number;
}

export interface GraphLink {
  source: string;      // 源节点ID
  target: string;      // 目标节点ID
  type: string;        // 关系类型: BELONGS_TO, RELATED_TO, AFFECTED_BY, HAS_EVENT
  properties?: Record<string, any>;
}

export interface GraphData {
  nodes: GraphNode[];
  links: GraphLink[];
}

export interface NodeDetail {
  node: GraphNode;
  neighbors: GraphNode[];
  relationships: GraphLink[];
  events?: EventInfo[];
}

export interface EventInfo {
  id: string;
  type: string;
  title: string;
  publish_time: string;
  sentiment_score?: number;
  impact_score?: number;
}

export interface GraphFilter {
  nodeTypes: string[];
  relationshipTypes: string[];
  minConfidence?: number;
  dateRange?: {
    start?: string;
    end?: string;
  };
}

export interface GraphStats {
  nodeCount: number;
  edgeCount: number;
  labelCounts: { label: string; count: number }[];
  relationshipCounts: { type: string; count: number }[];
}

export interface SearchParams {
  query: string;
  labels?: string[];
  limit?: number;
}

export interface NeighborQueryParams {
  label: string;
  id_value: string;
  hops?: number;
  rel_types?: string[];
  node_types?: string[];
}

export interface PathQueryParams {
  from_label: string;
  from_id: string;
  to_label: string;
  to_id: string;
  max_length?: number;
  rel_types?: string[];
}

// ==================== KG Bridge Types ====================

// Graph RAG 搜索
export interface RAGSearchRequest {
  query: string;
  symbol?: string;
  limit?: number;
}

export interface RAGSearchResult {
  success: boolean;
  query: string;
  intent: string;
  results: Array<{
    id?: string;
    type?: string;
    title?: string;
    symbol?: string;
    name?: string;
    sentiment_score?: number;
    semantic_score?: number;
    [key: string]: any;
  }>;
}

// 股票上下文
export interface StockContext {
  symbol: string;
  basic_info: {
    symbol: string;
    name: string;
    exchange: string;
    market_cap?: number;
  } | null;
  industries: Array<{ code: string; name: string; level: number }>;
  concepts: Array<{ code: string; name: string; source: string }>;
  related_stocks: Array<{ symbol: string; name: string; shared_count: number }>;
  events: EventInfo[];
  macro_factors: Array<{ category: string; title: string; value: number; unit: string }>;
  decisions: any[];
  gnn_signals: { signal: string; score: number; embedding?: number[] } | null;
  graph_summary: {
    num_industries: number;
    num_concepts: number;
    num_related_stocks: number;
    num_events: number;
    num_macro_factors: number;
    has_gnn_signals: boolean;
    avg_event_sentiment: number;
  };
}

// 图谱信号
export interface GraphSignal {
  symbol: string;
  event_sentiment_signal: { signal: string; score: number; event_count: number };
  industry_signal: { signal: string; score: number; peer_count: number };
  macro_sensitivity_signal: { signal: string; sensitivity: string };
  chain_reaction_signal: { signal: string; score: number; related_industries: number };
  composite_signal: { signal: string; score: number };
  confidence: number;
  evidence: Array<{ type: string; description: string; score: number }>;
}

// GNN 信号
export interface GNNSignal {
  success: boolean;
  symbol: string;
  signal: 'BUY' | 'HOLD' | 'SELL';
  score: number;
  probabilities: { BUY: number; HOLD: number; SELL: number };
  model_source: string;
}

// 因果验证
export interface CausalVerification {
  success: boolean;
  symbol: string;
  treatment: string;
  outcome: string;
  causal_effect: number;
  confidence: number;
  is_significant: boolean;
  refutation_passed: boolean;
}

// 图分析
export interface PageRankResult {
  success: boolean;
  algorithm: string;
  num_nodes: number;
  top_nodes: Array<{ symbol: string; name: string; pagerank: number }>;
}

export interface CommunityResult {
  success: boolean;
  algorithm: string;
  num_communities: number;
  communities: Array<{ community: string; members: string[]; size: number }>;
}

export interface SimilarStocksResult {
  success: boolean;
  algorithm: string;
  target_symbol: string;
  similar_nodes: Array<{ symbol: string; name: string; jaccard_similarity: number }>;
}

// 流式更新
export interface StreamingUpdate {
  type: 'graph_update' | 'signal_update' | 'pagerank_update';
  symbol: string;
  change_type?: string;
  data: any;
  timestamp: string;
}

// 自选栏
export interface WatchlistGroup {
  id: string;
  name: string;
  icon: string;
  stocks: WatchlistStock[];
  expanded: boolean;
}

export interface WatchlistStock {
  symbol: string;
  exchange: string;
  name: string;
  changePercent?: number;
  price?: number;
  pe?: number;
  gnnSignal?: 'BUY' | 'HOLD' | 'SELL';
  macroSensitivity?: 'high' | 'medium' | 'low';
}

// 节点类型配置
export const NODE_TYPE_CONFIG: Record<string, { color: string; size: number; icon: string }> = {
  STOCK: { color: '#52C41A', size: 20, icon: 'stock' },
  INDUSTRY: { color: '#3B82F6', size: 30, icon: 'industry' },
  CONCEPT: { color: '#F59E0B', size: 25, icon: 'concept' },
  INDEX: { color: '#8B5CF6', size: 28, icon: 'index' },
  EVENT: { color: '#F97316', size: 15, icon: 'event' },
  MACRO: { color: '#EF4444', size: 22, icon: 'macro' },
};

// 关系类型配置
export const REL_TYPE_CONFIG: Record<string, { color: string; width: number; label: string }> = {
  BELONGS_TO: { color: '#3B82F6', width: 2, label: '属于' },
  RELATED_TO: { color: '#10B981', width: 1.5, label: '相关' },
  AFFECTED_BY: { color: '#F59E0B', width: 2, label: '受影响' },
  HAS_EVENT: { color: '#F97316', width: 1.5, label: '发生事件' },
};

// 节点类型中文映射
export const NODE_TYPE_LABELS: Record<string, string> = {
  STOCK: '股票',
  INDUSTRY: '行业',
  CONCEPT: '概念',
  INDEX: '指数',
  EVENT: '事件',
  MACRO: '宏观指标',
};

// 热门项目数据结构
export interface PopularItem {
  id: string;
  name: string;
  symbol?: string;
  exchange?: string;
  changePercent?: number;
  type: 'stock' | 'industry';
}

// 自选股项目数据结构
export interface WatchlistItem {
  symbol: string;
  exchange: string;
  name: string;
  changePercent?: number;
}
