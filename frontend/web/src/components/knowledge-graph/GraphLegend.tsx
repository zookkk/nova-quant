/**
 * 图例组件
 */
import React from 'react';
import { Box, Typography } from '@mui/material';
import { NODE_TYPE_CONFIG, NODE_TYPE_LABELS, REL_TYPE_CONFIG } from './types';

const GraphLegend: React.FC = () => {
  return (
    <Box
      sx={{
        position: 'absolute',
        top: 8,
        right: 8,
        p: 1.5,
        bgcolor: 'rgba(255, 255, 255, 0.9)',
        borderRadius: 2,
        boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
        maxWidth: 200
      }}
    >
      <Typography variant="caption" sx={{ fontWeight: 'bold', display: 'block', mb: 0.5 }}>
        节点类型
      </Typography>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mb: 1 }}>
        {Object.entries(NODE_TYPE_CONFIG).slice(0, 5).map(([key, config]) => (
          <Box key={key} sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Box
              sx={{
                width: 10,
                height: 10,
                borderRadius: '50%',
                bgcolor: config.color
              }}
            />
            <Typography variant="caption">{NODE_TYPE_LABELS[key]}</Typography>
          </Box>
        ))}
      </Box>

      <Typography variant="caption" sx={{ fontWeight: 'bold', display: 'block', mb: 0.5 }}>
        关系类型
      </Typography>
      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5 }}>
        {Object.entries(REL_TYPE_CONFIG).slice(0, 4).map(([key, config]) => (
          <Box key={key} sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Box
              sx={{
                width: 16,
                height: 2,
                bgcolor: config.color
              }}
            />
            <Typography variant="caption">{config.label}</Typography>
          </Box>
        ))}
      </Box>
    </Box>
  );
};

export default GraphLegend;
