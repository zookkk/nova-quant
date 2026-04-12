/**
 * 底部信息栏组件
 *
 * 展示图统计信息、社区检测、节点计数等
 */
import React, { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Grid,
  Chip,
  LinearProgress,
  Tab,
  Tabs,
} from '@mui/material';
import {
  Hub,
  AccountTree,
  Timeline,
  Insights,
} from '@mui/icons-material';
import { graphApi } from './api';
import type { GraphStats, PageRankResult, CommunityResult } from './types';

interface BottomPanelProps {
  symbol?: string;
  height?: number;
}

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel({ children, value, index, ...other }: TabPanelProps) {
  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`bottom-tabpanel-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 2 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

export const BottomPanel: React.FC<BottomPanelProps> = ({
  height = 200,
}) => {
  const [tab, setTab] = useState(0);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState<GraphStats | null>(null);
  const [pagerank, setPageRank] = useState<PageRankResult | null>(null);
  const [communities, setCommunities] = useState<CommunityResult | null>(null);

  const fetchStats = async () => {
    setLoading(true);
    try {
      const [statsData, prData, commData] = await Promise.all([
        graphApi.getGraphStats().catch(() => null),
        graphApi.getPageRank().catch(() => null),
        graphApi.getCommunityDetection().catch(() => null),
      ]);
      if (statsData) setStats(statsData);
      if (prData) setPageRank(prData);
      if (commData) setCommunities(commData);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  const handleTabChange = (_: React.SyntheticEvent, newValue: number) => {
    setTab(newValue);
  };

  return (
    <Paper
      elevation={0}
      variant="outlined"
      sx={{ height, display: 'flex', flexDirection: 'column' }}
    >
      <Tabs value={tab} onChange={handleTabChange} sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tab
          icon={<Hub fontSize="small" />}
          iconPosition="start"
          label="图统计"
          sx={{ fontSize: '12px', minHeight: 36 }}
        />
        <Tab
          icon={<Timeline fontSize="small" />}
          iconPosition="start"
          label="PageRank"
          sx={{ fontSize: '12px', minHeight: 36 }}
        />
        <Tab
          icon={<AccountTree fontSize="small" />}
          iconPosition="start"
          label="社区检测"
          sx={{ fontSize: '12px', minHeight: 36 }}
        />
      </Tabs>

      {loading && <LinearProgress />}

      {/* 图统计 */}
      <TabPanel value={tab} index={0}>
        {stats ? (
          <Grid container spacing={3}>
            <Grid size={3}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Insights fontSize="small" color="primary" />
                <Typography variant="h6" sx={{ fontWeight: 700 }}>
                  {stats.nodeCount?.toLocaleString() || 0}
                </Typography>
              </Box>
              <Typography variant="caption" color="text.secondary">
                节点总数
              </Typography>
            </Grid>
            <Grid size={3}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Hub fontSize="small" color="primary" />
                <Typography variant="h6" sx={{ fontWeight: 700 }}>
                  {stats.edgeCount?.toLocaleString() || 0}
                </Typography>
              </Box>
              <Typography variant="caption" color="text.secondary">
                关系总数
              </Typography>
            </Grid>
            <Grid size={3}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <AccountTree fontSize="small" color="primary" />
                <Typography variant="h6" sx={{ fontWeight: 700 }}>
                  {stats.labelCounts?.length || 0}
                </Typography>
              </Box>
              <Typography variant="caption" color="text.secondary">
                节点类型
              </Typography>
            </Grid>
            <Grid size={3}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Timeline fontSize="small" color="primary" />
                <Typography variant="h6" sx={{ fontWeight: 700 }}>
                  {stats.relationshipCounts?.length || 0}
                </Typography>
              </Box>
              <Typography variant="caption" color="text.secondary">
                关系类型
              </Typography>
            </Grid>
          </Grid>
        ) : (
          <Typography variant="caption" color="text.secondary">
            暂无统计数据
          </Typography>
        )}
      </TabPanel>

      {/* PageRank */}
      <TabPanel value={tab} index={1}>
        {pagerank ? (
          <>
            <Box sx={{ mb: 2 }}>
              <Typography variant="caption" color="text.secondary">
                算法: {pagerank.algorithm} | 节点数: {pagerank.num_nodes}
              </Typography>
            </Box>
            <Grid container spacing={1}>
              {(pagerank.top_nodes || []).slice(0, 8).map((node, i) => (
                <Grid size={3} key={i}>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                    <Chip
                      label={`#${i + 1}`}
                      size="small"
                      color={i === 0 ? 'primary' : 'default'}
                      sx={{ width: 36, height: 20, fontSize: '10px' }}
                    />
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Typography variant="caption" sx={{ fontWeight: 600 }} noWrap>
                        {node.name}
                      </Typography>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                        <LinearProgress
                          variant="determinate"
                          value={node.pagerank * 1000}
                          sx={{ flex: 1, height: 3 }}
                        />
                        <Typography variant="caption" color="text.secondary">
                          {(node.pagerank * 100).toFixed(2)}%
                        </Typography>
                      </Box>
                    </Box>
                  </Box>
                </Grid>
              ))}
            </Grid>
          </>
        ) : (
          <Typography variant="caption" color="text.secondary">
            暂无 PageRank 数据
          </Typography>
        )}
      </TabPanel>

      {/* 社区检测 */}
      <TabPanel value={tab} index={2}>
        {communities ? (
          <>
            <Box sx={{ mb: 2 }}>
              <Typography variant="caption" color="text.secondary">
                算法: {communities.algorithm} | 社区数: {communities.num_communities}
              </Typography>
            </Box>
            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
              {(communities.communities || []).slice(0, 10).map((comm, i) => {
                const colors = ['primary', 'secondary', 'success', 'error', 'warning', 'info'] as const;
                const color = colors[i % colors.length];
                return (
                  <Chip
                    key={i}
                    label={`${comm.community || `社区${i + 1}`} (${comm.size}个节点)`}
                    color={color}
                    size="small"
                  />
                );
              })}
            </Box>
          </>
        ) : (
          <Typography variant="caption" color="text.secondary">
            暂无社区检测数据
          </Typography>
        )}
      </TabPanel>
    </Paper>
  );
};
