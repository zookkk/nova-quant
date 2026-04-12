/**
 * 自选股管理组件
 *
 * 支持添加/删除股票、管理分组、拖拽排序等功能
 */
import React, { useState } from 'react';
import {
  Box,
  Typography,
  TextField,
  IconButton,
  Tooltip,
  Chip,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  Divider,
  Menu,
  MenuItem,
  InputAdornment,
} from '@mui/material';
import {
  Add,
  Delete,
  Edit,
  Folder,
  FolderOpen,
  Search,
  MoreVert,
  ExpandMore,
  ExpandLess,
  Star,
} from '@mui/icons-material';
import type { WatchlistGroup, WatchlistStock } from './types';
import { WatchlistStockItem, WatchlistEmptyState } from './WatchlistStockItem';

interface WatchlistManagerProps {
  groups: WatchlistGroup[];
  availableStocks?: WatchlistStock[];
  onGroupChange?: (groups: WatchlistGroup[]) => void;
  onStockAdd?: (groupId: string, stock: WatchlistStock) => void;
  onStockRemove?: (groupId: string, symbol: string) => void;
  onStockSelect?: (symbol: string, exchange: string) => void;
  onGroupCreate?: (name: string) => void;
  onGroupDelete?: (groupId: string) => void;
  onGroupRename?: (groupId: string, name: string) => void;
}

export const WatchlistManager: React.FC<WatchlistManagerProps> = ({
  groups,
  availableStocks = [],
  onStockAdd,
  onStockRemove,
  onStockSelect,
  onGroupCreate,
  onGroupDelete,
  onGroupRename,
}) => {
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({});
  const [selectedGroup, setSelectedGroup] = useState<string | null>(null);
  const [selectedStock, setSelectedStock] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [activeGroupId, setActiveGroupId] = useState<string | null>(null);
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [showCreateGroupDialog, setShowCreateGroupDialog] = useState(false);
  const [newGroupName, setNewGroupName] = useState('');
  const [renameValue, setRenameValue] = useState('');

  const toggleGroup = (groupId: string) => {
    setExpandedGroups(prev => ({
      ...prev,
      [groupId]: !prev[groupId],
    }));
  };

  const handleGroupContextMenu = (e: React.MouseEvent, groupId: string) => {
    e.preventDefault();
    e.stopPropagation();
    setActiveGroupId(groupId);
    setAnchorEl(e.currentTarget as HTMLElement);
  };

  const handleDeleteGroup = () => {
    if (activeGroupId) {
      onGroupDelete?.(activeGroupId);
    }
    setAnchorEl(null);
    setActiveGroupId(null);
  };

  const handleRenameGroup = () => {
    if (activeGroupId && renameValue.trim()) {
      onGroupRename?.(activeGroupId, renameValue.trim());
    }
    setAnchorEl(null);
    setActiveGroupId(null);
    setRenameValue('');
  };

  const handleCreateGroup = () => {
    if (newGroupName.trim()) {
      onGroupCreate?.(newGroupName.trim());
    }
    setShowCreateGroupDialog(false);
    setNewGroupName('');
  };

  const handleAddStock = (stock: WatchlistStock) => {
    if (selectedGroup) {
      onStockAdd?.(selectedGroup, stock);
    }
    setShowAddDialog(false);
  };

  const handleRemoveStock = (groupId: string, symbol: string) => {
    onStockRemove?.(groupId, symbol);
  };

  const filteredStocks = availableStocks.filter(stock =>
    stock.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    stock.symbol.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const getGroupStockCount = (group: WatchlistGroup) => {
    return group.stocks.length;
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* 头部操作栏 */}
      <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>
            自选股管理
          </Typography>
          <Box sx={{ display: 'flex', gap: 0.5 }}>
            <Tooltip title="创建分组">
              <IconButton size="small" onClick={() => setShowCreateGroupDialog(true)}>
                <Add fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="添加股票">
              <IconButton size="small" onClick={() => setShowAddDialog(true)} disabled={!selectedGroup}>
                <Star fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>

        {/* 搜索框 */}
        <TextField
          size="small"
          placeholder="搜索股票..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          fullWidth
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <Search fontSize="small" color="action" />
                </InputAdornment>
              ),
            },
          }}
          sx={{ '& .MuiOutlinedInput-root': { borderRadius: 2 } }}
        />
      </Box>

      {/* 分组列表 */}
      <Box sx={{ flex: 1, overflow: 'auto' }}>
        {groups.length === 0 ? (
          <WatchlistEmptyState message="暂无分组，点击右上角创建" />
        ) : (
          <List disablePadding>
            {groups.map((group) => (
              <React.Fragment key={group.id}>
                {/* 分组头 */}
                <ListItem
                  secondaryAction={
                    <IconButton
                      size="small"
                      onClick={(e) => handleGroupContextMenu(e, group.id)}
                    >
                      <MoreVert fontSize="small" />
                    </IconButton>
                  }
                  sx={{ py: 0.5, px: 2 }}
                >
                  <ListItemButton
                    onClick={() => toggleGroup(group.id)}
                    sx={{ pl: 0 }}
                  >
                    <ListItemIcon sx={{ minWidth: 32 }}>
                      {expandedGroups[group.id] ? (
                        <FolderOpen fontSize="small" color="primary" />
                      ) : (
                        <Folder fontSize="small" color="action" />
                      )}
                    </ListItemIcon>
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
                          <Typography variant="body2" sx={{ fontWeight: 600 }}>
                            {group.name}
                          </Typography>
                          <Chip
                            label={getGroupStockCount(group)}
                            size="small"
                            sx={{ height: 16, fontSize: '9px', minWidth: 20 }}
                          />
                        </Box>
                      }
                    />
                    <Box sx={{ display: 'flex', alignItems: 'center' }}>
                      {expandedGroups[group.id] ? (
                        <ExpandMore fontSize="small" color="action" />
                      ) : (
                        <ExpandLess fontSize="small" color="action" />
                      )}
                    </Box>
                  </ListItemButton>
                </ListItem>

                {/* 分组内股票 */}
                {expandedGroups[group.id] && (
                  <Box sx={{ pl: 2 }}>
                    {group.stocks.length === 0 ? (
                      <Typography variant="caption" color="text.secondary" sx={{ px: 2, py: 1, display: 'block' }}>
                        该分组暂无股票
                      </Typography>
                    ) : (
                      <List disablePadding>
                        {group.stocks.map((stock) => (
                          <ListItem key={stock.symbol} disablePadding>
                            <WatchlistStockItem
                              stock={stock}
                              selected={selectedStock === stock.symbol}
                              onRemove={() => handleRemoveStock(group.id, stock.symbol)}
                              onClick={() => {
                                setSelectedStock(stock.symbol);
                                setSelectedGroup(group.id);
                                onStockSelect?.(stock.symbol, stock.exchange);
                              }}
                            />
                          </ListItem>
                        ))}
                      </List>
                    )}
                  </Box>
                )}

                <Divider />
              </React.Fragment>
            ))}
          </List>
        )}
      </Box>

      {/* 分组操作菜单 */}
      <Menu
        anchorEl={anchorEl}
        open={!!anchorEl}
        onClose={() => { setAnchorEl(null); setActiveGroupId(null); }}
      >
        <MenuItem onClick={handleRenameGroup}>
          <ListItemIcon>
            <Edit fontSize="small" />
          </ListItemIcon>
          重命名
        </MenuItem>
        <MenuItem onClick={handleDeleteGroup} sx={{ color: 'error.main' }}>
          <ListItemIcon>
            <Delete fontSize="small" />
          </ListItemIcon>
          删除分组
        </MenuItem>
      </Menu>

      {/* 添加股票对话框 */}
      <Dialog
        open={showAddDialog}
        onClose={() => setShowAddDialog(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>添加股票到分组</DialogTitle>
        <DialogContent>
          <TextField
            size="small"
            placeholder="搜索股票名称或代码..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            fullWidth
            sx={{ mb: 2 }}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <Search fontSize="small" color="action" />
                  </InputAdornment>
                ),
              },
            }}
          />
          {filteredStocks.length === 0 ? (
            <Typography variant="body2" color="text.secondary" align="center" sx={{ py: 4 }}>
              未找到匹配的股票
            </Typography>
          ) : (
            <List>
              {filteredStocks.slice(0, 10).map((stock) => (
                <ListItem
                  key={stock.symbol}
                  secondaryAction={
                    <Button size="small" onClick={() => handleAddStock(stock)}>
                      添加
                    </Button>
                  }
                >
                  <ListItemText
                    primary={stock.name}
                    secondary={`${stock.exchange}.${stock.symbol}`}
                  />
                </ListItem>
              ))}
            </List>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowAddDialog(false)}>取消</Button>
        </DialogActions>
      </Dialog>

      {/* 创建分组对话框 */}
      <Dialog
        open={showCreateGroupDialog}
        onClose={() => setShowCreateGroupDialog(false)}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>创建新分组</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            size="small"
            placeholder="输入分组名称..."
            value={newGroupName}
            onChange={(e) => setNewGroupName(e.target.value)}
            fullWidth
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowCreateGroupDialog(false)}>取消</Button>
          <Button onClick={handleCreateGroup} variant="contained" disabled={!newGroupName.trim()}>
            创建
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
