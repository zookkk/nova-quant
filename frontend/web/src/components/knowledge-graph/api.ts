/**
 * 知识图谱 API 服务
 */
import axios from 'axios';
import type {
  GraphData,
  GraphStats,
  SearchParams,
  NeighborQueryParams,
  PathQueryParams,
  PopularItem,
  RAGSearchRequest,
  RAGSearchResult,
  StockContext,
  GraphSignal,
  GNNSignal,
  CausalVerification,
  PageRankResult,
  CommunityResult,
  SimilarStocksResult
} from './types';

const API_BASE = '/api/graph';
const KG_BRIDGE_BASE = '/api/kg-bridge';

const api = axios.create({
  baseURL: API_BASE,
  timeout: 30000
});

const kgBridgeApi = axios.create({
  baseURL: KG_BRIDGE_BASE,
  timeout: 60000
});

export const graphApi = {
  // 节点查询
  getNode: async (label: string, idValue: string) => {
    const response = await api.get(`/nodes/${label}/${encodeURIComponent(idValue)}`);
    return response.data.data;
  },

  listNodes: async (label: string, skip = 0, limit = 50) => {
    const response = await api.get('/nodes', { params: { label, skip, limit } });
    return response.data;
  },

  // 搜索
  search: async (params: SearchParams) => {
    const response = await api.post('/search', params);
    return response.data.data;
  },

  // 邻居查询
  getNeighbors: async (params: NeighborQueryParams) => {
    const response = await api.get('/neighbors', { params });
    return response.data.data;
  },

  // 关系查询
  getRelationships: async (
    fromLabel: string,
    fromId: string,
    toLabel?: string,
    toId?: string,
    relType?: string
  ) => {
    const response = await api.get('/relationships', {
      params: { from_label: fromLabel, from_id: fromId, to_label: toLabel, to_id: toId, rel_type: relType }
    });
    return response.data.data;
  },

  // 路径分析
  findShortestPath: async (params: PathQueryParams) => {
    const response = await api.get('/shortest-path', { params });
    return response.data.data;
  },

  findAllPaths: async (params: PathQueryParams & { limit?: number }) => {
    const { limit, ...rest } = params;
    const response = await api.get('/all-paths', {
      params: { ...rest, limit: limit || 10 }
    });
    return response.data.data;
  },

  // 图统计
  getStats: async (): Promise<GraphStats> => {
    const response = await api.get('/stats');
    return response.data.data;
  },

  getLabels: async (): Promise<string[]> => {
    const response = await api.get('/labels');
    return response.data.data;
  },

  getRelationshipTypes: async (): Promise<string[]> => {
    const response = await api.get('/relationship-types');
    return response.data.data;
  },

  // 数据同步
  triggerFullSync: async () => {
    const response = await api.post('/sync/full');
    return response.data;
  },

  createIndexes: async () => {
    const response = await api.post('/sync/indexes');
    return response.data;
  },

  getSyncStatus: async () => {
    const response = await api.get('/sync/status');
    return response.data.data;
  },

  // 热门数据
  getPopularStocks: async (limit = 10): Promise<PopularItem[]> => {
    const response = await api.get('/nodes', {
      params: { label: 'STOCK', skip: 0, limit }
    });
    return (response.data.data || []).map((node: any) => ({
      id: node.symbol,
      name: node.name,
      symbol: node.symbol,
      exchange: node.exchange,
      type: 'stock'
    }));
  },

  getPopularIndustries: async (limit = 5): Promise<PopularItem[]> => {
    const response = await api.get('/nodes', {
      params: { label: 'INDUSTRY', skip: 0, limit }
    });
    return (response.data.data || []).map((node: any) => ({
      id: node.code,
      name: node.name,
      type: 'industry'
    }));
  },

  // ==================== KG Bridge API ====================

  // Graph RAG 搜索
  ragSearch: async (request: RAGSearchRequest): Promise<RAGSearchResult> => {
    const response = await kgBridgeApi.post('/rag-search', request);
    return response.data;
  },

  // 股票图谱上下文
  getStockContext: async (symbol: string, hops = 2, includeEventsDays = 30): Promise<StockContext> => {
    const response = await kgBridgeApi.get('/stock-context', {
      params: { symbol, hops, include_events_days: includeEventsDays }
    });
    return response.data.context;
  },

  getStockContextText: async (symbol: string): Promise<string> => {
    const response = await kgBridgeApi.get('/stock-context/text', {
      params: { symbol }
    });
    return response.data.context_text;
  },

  // 图谱信号
  getGraphSignals: async (symbol: string): Promise<GraphSignal> => {
    const response = await kgBridgeApi.get('/signals', { params: { symbol } });
    return response.data.signals;
  },

  // GNN 信号
  getGNNSignals: async (symbol?: string): Promise<GNNSignal | GNNSignal[]> => {
    const response = await kgBridgeApi.get('/gnn/signals', { params: { symbol } });
    return response.data;
  },

  getGNNEmbedding: async (symbol: string): Promise<number[]> => {
    const response = await kgBridgeApi.get(`/gnn/embedding/${symbol}`);
    return response.data.embedding;
  },

  // 因果验证
  getCausalVerification: async (
    symbol: string,
    treatment: string,
    outcome: string,
    commonCauses?: string[]
  ): Promise<CausalVerification> => {
    const response = await kgBridgeApi.post('/causal-verification', {
      symbol,
      treatment,
      outcome,
      common_causes: commonCauses
    });
    return response.data.verification;
  },

  getCausalVerificationBySymbol: async (symbol: string, eventIds?: string[]): Promise<CausalVerification[]> => {
    const response = await kgBridgeApi.get(`/causal-verification/${symbol}`, {
      params: { event_ids: eventIds?.join(',') }
    });
    return response.data.verification;
  },

  // 图分析
  getPageRank: async (damping = 0.85, maxIterations = 20): Promise<PageRankResult> => {
    const response = await kgBridgeApi.get('/analytics/pagerank', {
      params: { damping, max_iterations: maxIterations }
    });
    return response.data;
  },

  getCommunityDetection: async (resolution = 1.0): Promise<CommunityResult> => {
    const response = await kgBridgeApi.get('/analytics/community', { params: { resolution } });
    return response.data;
  },

  getSimilarStocks: async (symbol: string, limit = 10): Promise<SimilarStocksResult> => {
    const response = await kgBridgeApi.get(`/analytics/similar/${symbol}`, { params: { limit } });
    return response.data;
  },

  getGraphStats: async () => {
    const response = await kgBridgeApi.get('/analytics/stats');
    return response.data;
  },

  // 流式更新
  getStreamingStatus: async () => {
    const response = await kgBridgeApi.get('/streaming/status');
    return response.data;
  },

  // WebSocket 连接
  connectStreaming: (onMessage: (data: any) => void, onOpen?: () => void, onClose?: () => void) => {
    const ws = new WebSocket(`ws://${window.location.host}/api/kg-bridge/ws/streaming`);
    ws.onopen = () => onOpen?.();
    ws.onmessage = (event) => onMessage(JSON.parse(event.data));
    ws.onclose = () => onClose?.();
    return {
      subscribe: (symbols: string[]) => ws.send(JSON.stringify({ action: 'subscribe', symbols })),
      unsubscribe: (symbols: string[]) => ws.send(JSON.stringify({ action: 'unsubscribe', symbols })),
      close: () => ws.close()
    };
  }
};

// 将原始图数据转换为可视化友好的格式
export function transformGraphData(rawData: { nodes: any[]; relationships: any[] }): GraphData {
  const nodes = rawData.nodes.map((node: any) => ({
    id: node.symbol || node.code || node.id,
    label: Array.isArray(node.labels) ? node.labels[0] : node.label || 'UNKNOWN',
    name: node.name || node.title || node.symbol || node.code || 'Unknown',
    properties: node
  }));

  const links = rawData.relationships.map((rel: any) => {
    // Support multiple formats:
    // 1. { source: "id1", target: "id2", type: "BELONGS_TO" } (from backend)
    // 2. { start: { nodeId: "id1" }, end: { nodeId: "id2" }, type: "BELONGS_TO" } (from Neo4j)
    // 3. { _start: "id1", _end: "id2", type: "BELONGS_TO" } (fallback)
    let source: string;
    let target: string;

    if (rel.source) {
      source = rel.source;
      target = rel.target;
    } else if (rel.start?.nodeId) {
      source = rel.start.nodeId;
      target = rel.end.nodeId;
    } else if (rel._start) {
      source = rel._start;
      target = rel._end;
    } else {
      source = 'unknown';
      target = 'unknown';
    }

    return {
      source,
      target,
      type: rel.type || rel._type || 'RELATED_TO',
      properties: rel
    };
  });

  return { nodes, links };
}
