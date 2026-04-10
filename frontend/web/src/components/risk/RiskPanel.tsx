import { useState } from 'react'
import './RiskPanel.css'

export interface RiskRule {
  id: string
  name: string
  type: 'max_position' | 'max_loss' | 'max_drawdown' | 'position_limit' | 'time_limit'
  enabled: boolean
  params: Record<string, number | string | boolean>
  description: string
}

const MOCK_RULES: RiskRule[] = [
  {
    id: 'RULE001',
    name: '单票仓位限制',
    type: 'max_position',
    enabled: true,
    params: { maxPercent: 20 },
    description: '单只股票持仓不超过总资产的20%',
  },
  {
    id: 'RULE002',
    name: '单日最大亏损',
    type: 'max_loss',
    enabled: true,
    params: { maxLoss: 5000 },
    description: '单日亏损超过5000元时停止交易',
  },
  {
    id: 'RULE003',
    name: '最大回撤控制',
    type: 'max_drawdown',
    enabled: true,
    params: { maxDrawdown: 10 },
    description: '总资产从高点回撤超过10%时清仓',
  },
  {
    id: 'RULE004',
    name: '持仓数量限制',
    type: 'position_limit',
    enabled: false,
    params: { maxPositions: 5 },
    description: '最多同时持有5只股票',
  },
  {
    id: 'RULE005',
    name: '交易时间限制',
    type: 'time_limit',
    enabled: true,
    params: { startTime: '09:30', endTime: '14:50' },
    description: '仅在09:30-14:50之间执行交易',
  },
]

export function RiskPanel() {
  const [rules, setRules] = useState<RiskRule[]>(MOCK_RULES)
  const [selectedRule, setSelectedRule] = useState<string | null>(MOCK_RULES[0].id)
  const [totalDrawdownAlert, setTotalDrawdownAlert] = useState(15)
  const [dailyLossAlert, setDailyLossAlert] = useState(3)

  const toggleRule = (id: string) => {
    setRules(rules.map(r =>
      r.id === id ? { ...r, enabled: !r.enabled } : r
    ))
  }

  const updateRuleParam = (id: string, key: string, value: number | string) => {
    setRules(rules.map(r =>
      r.id === id ? { ...r, params: { ...r.params, [key]: value } } : r
    ))
  }

  const selectedRuleData = rules.find(r => r.id === selectedRule)

  const enabledCount = rules.filter(r => r.enabled).length

  return (
    <div className="risk-panel">
      {/* Left: Rule List */}
      <aside className="rules-sidebar">
        <div className="sidebar-header">
          <h3>风控规则</h3>
          <span className="rule-count">{enabledCount}/{rules.length} 已启用</span>
        </div>
        <div className="rules-list">
          {rules.map(rule => (
            <div
              key={rule.id}
              className={`rule-item ${selectedRule === rule.id ? 'active' : ''}`}
              onClick={() => setSelectedRule(rule.id)}
            >
              <div className="rule-header">
                <span className="rule-name">{rule.name}</span>
                <button
                  className={`toggle-switch ${rule.enabled ? 'on' : 'off'}`}
                  onClick={(e) => {
                    e.stopPropagation()
                    toggleRule(rule.id)
                  }}
                >
                  <span className="toggle-knob" />
                </button>
              </div>
              <div className="rule-desc">{rule.description}</div>
              <div className="rule-status">
                <span className={`status-dot ${rule.enabled ? 'active' : ''}`} />
                {rule.enabled ? '运行中' : '已禁用'}
              </div>
            </div>
          ))}
        </div>

        <div className="add-rule-section">
          <button className="add-rule-btn">
            + 添加自定义规则
          </button>
        </div>
      </aside>

      {/* Center: Rule Configuration */}
      <div className="rules-config">
        <div className="config-header">
          <h3>规则配置</h3>
        </div>

        {selectedRuleData && (
          <div className="config-content">
            <div className="config-section">
              <div className="section-header">
                <h4>{selectedRuleData.name}</h4>
                <span className={`status-badge ${selectedRuleData.enabled ? 'active' : 'inactive'}`}>
                  {selectedRuleData.enabled ? '已启用' : '已禁用'}
                </span>
              </div>
              <p className="section-desc">{selectedRuleData.description}</p>

              <div className="config-fields">
                {selectedRuleData.type === 'max_position' && (
                  <div className="config-field">
                    <label>最大仓位比例 (%)</label>
                    <input
                      type="number"
                      value={selectedRuleData.params.maxPercent as number}
                      onChange={(e) => updateRuleParam(selectedRuleData.id, 'maxPercent', Number(e.target.value))}
                      min={1}
                      max={100}
                    />
                    <span className="field-hint">单只股票最大持仓占总资产比例</span>
                  </div>
                )}

                {selectedRuleData.type === 'max_loss' && (
                  <div className="config-field">
                    <label>单日最大亏损 (元)</label>
                    <input
                      type="number"
                      value={selectedRuleData.params.maxLoss as number}
                      onChange={(e) => updateRuleParam(selectedRuleData.id, 'maxLoss', Number(e.target.value))}
                      min={0}
                    />
                    <span className="field-hint">触发后当日停止所有交易</span>
                  </div>
                )}

                {selectedRuleData.type === 'max_drawdown' && (
                  <div className="config-field">
                    <label>最大回撤 (%)</label>
                    <input
                      type="number"
                      value={selectedRuleData.params.maxDrawdown as number}
                      onChange={(e) => updateRuleParam(selectedRuleData.id, 'maxDrawdown', Number(e.target.value))}
                      min={1}
                      max={50}
                    />
                    <span className="field-hint">从资产高点回撤超过此值时清仓</span>
                  </div>
                )}

                {selectedRuleData.type === 'position_limit' && (
                  <div className="config-field">
                    <label>最大持仓数量 (只)</label>
                    <input
                      type="number"
                      value={selectedRuleData.params.maxPositions as number}
                      onChange={(e) => updateRuleParam(selectedRuleData.id, 'maxPositions', Number(e.target.value))}
                      min={1}
                      max={20}
                    />
                    <span className="field-hint">同时持有的最大股票数量</span>
                  </div>
                )}

                {selectedRuleData.type === 'time_limit' && (
                  <>
                    <div className="config-field row">
                      <div className="field-half">
                        <label>开始时间</label>
                        <input
                          type="time"
                          value={selectedRuleData.params.startTime as string}
                          onChange={(e) => updateRuleParam(selectedRuleData.id, 'startTime', e.target.value)}
                        />
                      </div>
                      <div className="field-half">
                        <label>结束时间</label>
                        <input
                          type="time"
                          value={selectedRuleData.params.endTime as string}
                          onChange={(e) => updateRuleParam(selectedRuleData.id, 'endTime', e.target.value)}
                        />
                      </div>
                    </div>
                    <span className="field-hint">仅在指定时间段内执行交易</span>
                  </>
                )}
              </div>
            </div>

            <div className="config-section">
              <div className="section-header">
                <h4>触发记录</h4>
              </div>
              <div className="trigger-log">
                <div className="log-entry">
                  <span className="log-date">2026-04-09 10:32</span>
                  <span className="log-type warning">单日亏损预警</span>
                  <span className="log-detail">当日亏损达到 3,200 元</span>
                </div>
                <div className="log-entry">
                  <span className="log-date">2026-04-08 14:48</span>
                  <span className="log-type info">时间限制</span>
                  <span className="log-detail">超出交易时间，停止买入</span>
                </div>
                <div className="log-entry">
                  <span className="log-date">2026-04-05 11:15</span>
                  <span className="log-type success">仓位限制</span>
                  <span className="log-detail">单票仓位未超限，正常执行</span>
                </div>
                <div className="log-empty">最近30天无风控强平记录</div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Right: Risk Dashboard */}
      <aside className="risk-dashboard">
        <div className="dashboard-header">
          <h3>风险监控</h3>
        </div>

        <div className="dashboard-content">
          {/* Portfolio Risk Metrics */}
          <div className="metric-card">
            <div className="metric-label">当前持仓集中度</div>
            <div className="metric-value">
              <div className="progress-bar">
                <div className="progress-fill" style={{ width: '45%' }} />
              </div>
              <span className="metric-number">45%</span>
            </div>
            <span className="metric-status safe">正常</span>
          </div>

          <div className="metric-card">
            <div className="metric-label">当前回撤</div>
            <div className="metric-value">
              <div className="progress-bar">
                <div className="progress-fill warning" style={{ width: '32%' }} />
              </div>
              <span className="metric-number">3.2%</span>
            </div>
            <span className="metric-status safe">正常</span>
          </div>

          <div className="metric-card">
            <div className="metric-label">今日盈亏</div>
            <div className="metric-value up">
              <span className="metric-number">+2,450</span>
            </div>
            <span className="metric-status safe">正常</span>
          </div>

          {/* Risk Level Indicator */}
          <div className="risk-level">
            <div className="level-label">当前风险等级</div>
            <div className="level-indicator low">
              <span className="level-dot" />
              低
            </div>
            <div className="level-bars">
              <div className="level-bar filled" />
              <div className="level-bar" />
              <div className="level-bar" />
              <div className="level-bar" />
              <div className="level-bar" />
            </div>
          </div>

          {/* Quick Settings */}
          <div className="quick-settings">
            <div className="quick-label">全局风控阈值</div>
            <div className="quick-field">
              <label>总资产回撤预警 (%)</label>
              <input
                type="number"
                value={totalDrawdownAlert}
                onChange={(e) => setTotalDrawdownAlert(Number(e.target.value))}
              />
            </div>
            <div className="quick-field">
              <label>日度亏损预警 (%)</label>
              <input
                type="number"
                value={dailyLossAlert}
                onChange={(e) => setDailyLossAlert(Number(e.target.value))}
              />
            </div>
          </div>
        </div>
      </aside>
    </div>
  )
}
