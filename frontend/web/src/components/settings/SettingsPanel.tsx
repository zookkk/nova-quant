import { useState } from 'react'
import './SettingsPanel.css'

interface ApiKey {
  id: string
  name: string
  key: string
  secret: string
  exchange: string
  status: 'active' | 'inactive'
  createdAt: string
}

interface DataSource {
  id: string
  name: string
  type: 'market_data' | 'fundamental' | 'news'
  provider: string
  status: 'connected' | 'disconnected'
  latency: number
}

interface Broker {
  id: string
  name: string
  type: string
  status: 'connected' | 'disconnected'
  account: string
}

const MOCK_API_KEYS: ApiKey[] = [
  { id: 'AK001', name: '主交易密钥', key: 'sk_live_••••••••••••••••', secret: '••••••••••••••••••••', exchange: '华泰证券', status: 'active', createdAt: '2026-01-15' },
  { id: 'AK002', name: '备用密钥', key: 'sk_live_••••••••••••••••', secret: '••••••••••••••••••••', exchange: '中信证券', status: 'inactive', createdAt: '2026-02-20' },
]

const MOCK_DATA_SOURCES: DataSource[] = [
  { id: 'DS001', name: 'A股实时行情', type: 'market_data', provider: 'Tushare Pro', status: 'connected', latency: 45 },
  { id: 'DS002', name: '基本面数据', type: 'fundamental', provider: 'Wind API', status: 'connected', latency: 120 },
  { id: 'DS003', name: '财经新闻', type: 'news', provider: '新浪财经', status: 'disconnected', latency: 0 },
]

const MOCK_BROKERS: Broker[] = [
  { id: 'BR001', name: '华泰证券', type: 'A股交易', status: 'connected', account: '****8821' },
  { id: 'BR002', name: '中信证券', type: 'A股交易', status: 'disconnected', account: '****3392' },
]

type SettingsTab = 'api' | 'data' | 'broker' | 'general'

export function SettingsPanel() {
  const [activeTab, setActiveTab] = useState<SettingsTab>('api')
  const [apiKeys, setApiKeys] = useState<ApiKey[]>(MOCK_API_KEYS)
  const [dataSources, setDataSources] = useState<DataSource[]>(MOCK_DATA_SOURCES)
  const [brokers] = useState<Broker[]>(MOCK_BROKERS)

  const tabs: { key: SettingsTab; label: string; icon: string }[] = [
    { key: 'api', label: 'API密钥', icon: '🔑' },
    { key: 'data', label: '数据源', icon: '📡' },
    { key: 'broker', label: '券商配置', icon: '🏦' },
    { key: 'general', label: '通用设置', icon: '⚙️' },
  ]

  const toggleApiKey = (id: string) => {
    setApiKeys(apiKeys.map(k =>
      k.id === id ? { ...k, status: k.status === 'active' ? 'inactive' : 'active' } : k
    ))
  }

  const testDataSource = (id: string) => {
    setDataSources(dataSources.map(ds =>
      ds.id === id ? { ...ds, latency: Math.floor(Math.random() * 200) } : ds
    ))
  }

  return (
    <div className="settings-panel">
      {/* Left: Navigation */}
      <aside className="settings-nav">
        <h3>系统设置</h3>
        <nav className="nav-list">
          {tabs.map(tab => (
            <button
              key={tab.key}
              className={`nav-item ${activeTab === tab.key ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.key)}
            >
              <span className="nav-icon">{tab.icon}</span>
              <span className="nav-label">{tab.label}</span>
            </button>
          ))}
        </nav>
      </aside>

      {/* Right: Content */}
      <div className="settings-content">
        {/* API Keys */}
        {activeTab === 'api' && (
          <div className="settings-section">
            <div className="section-header">
              <h3>API密钥管理</h3>
              <button className="add-btn">+ 添加密钥</button>
            </div>

            <div className="settings-table">
              <table>
                <thead>
                  <tr>
                    <th>名称</th>
                    <th>API Key</th>
                    <th>券商</th>
                    <th>状态</th>
                    <th>创建时间</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  {apiKeys.map(key => (
                    <tr key={key.id}>
                      <td className="name-cell">{key.name}</td>
                      <td className="mono-cell">{key.key}</td>
                      <td>{key.exchange}</td>
                      <td>
                        <span className={`status-tag ${key.status}`}>
                          {key.status === 'active' ? '启用' : '禁用'}
                        </span>
                      </td>
                      <td className="mono-cell">{key.createdAt}</td>
                      <td>
                        <div className="action-buttons">
                          <button className="action-link">编辑</button>
                          <button
                            className="action-link"
                            onClick={() => toggleApiKey(key.id)}
                          >
                            {key.status === 'active' ? '禁用' : '启用'}
                          </button>
                          <button className="action-link danger">删除</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="security-notice">
              <span className="notice-icon">⚠️</span>
              <p>API密钥加密存储于本地，不会上传至服务器。请妥善保管您的密钥信息。</p>
            </div>
          </div>
        )}

        {/* Data Sources */}
        {activeTab === 'data' && (
          <div className="settings-section">
            <div className="section-header">
              <h3>数据源配置</h3>
              <button className="add-btn">+ 添加数据源</button>
            </div>

            <div className="cards-grid">
              {dataSources.map(ds => (
                <div key={ds.id} className="source-card">
                  <div className="card-header">
                    <span className="card-icon">{ds.type === 'market_data' ? '📈' : ds.type === 'fundamental' ? '📊' : '📰'}</span>
                    <div className="card-title">
                      <h4>{ds.name}</h4>
                      <span className="card-provider">{ds.provider}</span>
                    </div>
                    <span className={`connection-dot ${ds.status}`} />
                  </div>
                  <div className="card-body">
                    <div className="card-stat">
                      <span className="stat-label">状态</span>
                      <span className={`stat-value ${ds.status}`}>
                        {ds.status === 'connected' ? '已连接' : '已断开'}
                      </span>
                    </div>
                    {ds.status === 'connected' && (
                      <div className="card-stat">
                        <span className="stat-label">延迟</span>
                        <span className="stat-value mono">{ds.latency}ms</span>
                      </div>
                    )}
                  </div>
                  <div className="card-actions">
                    <button className="card-btn" onClick={() => testDataSource(ds.id)}>
                      测试连接
                    </button>
                    <button className="card-btn secondary">配置</button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Broker Config */}
        {activeTab === 'broker' && (
          <div className="settings-section">
            <div className="section-header">
              <h3>券商连接配置</h3>
              <button className="add-btn">+ 添加券商</button>
            </div>

            <div className="cards-grid">
              {brokers.map(b => (
                <div key={b.id} className="source-card">
                  <div className="card-header">
                    <span className="card-icon">🏦</span>
                    <div className="card-title">
                      <h4>{b.name}</h4>
                      <span className="card-provider">{b.type}</span>
                    </div>
                    <span className={`connection-dot ${b.status}`} />
                  </div>
                  <div className="card-body">
                    <div className="card-stat">
                      <span className="stat-label">账户</span>
                      <span className="stat-value mono">{b.account}</span>
                    </div>
                    <div className="card-stat">
                      <span className="stat-label">状态</span>
                      <span className={`stat-value ${b.status}`}>
                        {b.status === 'connected' ? '已连接' : '已断开'}
                      </span>
                    </div>
                  </div>
                  <div className="card-actions">
                    {b.status === 'disconnected' ? (
                      <button className="card-btn primary">连接</button>
                    ) : (
                      <button className="card-btn">断开</button>
                    )}
                    <button className="card-btn secondary">配置</button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* General Settings */}
        {activeTab === 'general' && (
          <div className="settings-section">
            <div className="section-header">
              <h3>通用设置</h3>
            </div>

            <div className="settings-form">
              <div className="form-group">
                <label>默认交易模式</label>
                <select defaultValue="simulation">
                  <option value="simulation">模拟交易</option>
                  <option value="live">实盘交易</option>
                </select>
                <span className="form-hint">新会话启动时的默认交易模式</span>
              </div>

              <div className="form-group">
                <label>默认佣金比例</label>
                <input type="number" defaultValue={0.0003} step={0.0001} min={0} />
                <span className="form-hint">用于回测和交易计算的手续费比例</span>
              </div>

              <div className="form-group">
                <label>默认滑点</label>
                <input type="number" defaultValue={0.002} step={0.001} min={0} />
                <span className="form-hint">下单时的价格滑点估计</span>
              </div>

              <div className="form-group">
                <label>数据刷新频率</label>
                <select defaultValue="3000">
                  <option value="1000">1秒</option>
                  <option value="3000">3秒</option>
                  <option value="5000">5秒</option>
                </select>
                <span className="form-hint">行情数据的刷新间隔</span>
              </div>

              <div className="form-group">
                <label>主题</label>
                <select defaultValue="dark">
                  <option value="dark">深色</option>
                </select>
                <span className="form-hint">当前仅支持深色主题</span>
              </div>

              <div className="form-group">
                <div className="checkbox-group">
                  <input type="checkbox" id="soundEnabled" defaultChecked />
                  <label htmlFor="soundEnabled">启用声音提醒</label>
                </div>
                <span className="form-hint">成交、风控触发时播放提示音</span>
              </div>

              <div className="form-group">
                <div className="checkbox-group">
                  <input type="checkbox" id="confirmOrders" defaultChecked />
                  <label htmlFor="confirmOrders">下单前确认</label>
                </div>
                <span className="form-hint">提交订单前弹出确认对话框</span>
              </div>
            </div>

            <div className="form-actions">
              <button className="save-btn">保存设置</button>
              <button className="reset-btn">重置为默认</button>
            </div>

            <div className="version-info">
              <span>Quant Platform v2.0.0</span>
              <span>Build 20260410</span>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
