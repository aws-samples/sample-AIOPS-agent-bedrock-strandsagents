/**
 * 运维驾驶舱 API
 * 
 * 封装所有 Dashboard API 调用，提供统一的运维数据聚合和问题管理接口。
 * 
 * Requirements: 1.1-1.6, 5.1, 5.2
 */

const API_BASE = 'http://localhost:8000/api/v1/dashboard'

/**
 * 获取驾驶舱概览数据
 * 
 * 聚合所有数据源（告警、健康事件、案例、成本）的摘要信息，
 * 并进行 AI 关联分析。
 * 
 * @param {string} region - AWS 区域，默认 'cn-north-1'
 * @param {string} lang - 语言 (zh/en)，默认 'zh'
 * @returns {Promise<Object>} 驾驶舱概览数据，包含 summary_cards, issues, correlations, last_updated
 */
export async function getDashboardOverview(region = 'cn-north-1', lang = 'zh') {
  const params = new URLSearchParams({ region, lang })
  const res = await fetch(`${API_BASE}/overview?${params}`)
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: '获取驾驶舱概览失败' }))
    throw new Error(error.detail || '获取驾驶舱概览失败')
  }
  return res.json()
}

/**
 * 获取问题列表（支持筛选）
 * 
 * 返回所有问题项，支持按类型、优先级、状态进行筛选。
 * 
 * @param {string} region - AWS 区域，默认 'cn-north-1'
 * @param {Object} filters - 筛选条件
 * @param {string} [filters.issue_type] - 问题类型 (alarm, health_event, case, cost_anomaly)
 * @param {string} [filters.priority] - 优先级 (紧急, 重要, 一般)
 * @param {string} [filters.status] - 状态 (new, acknowledged, in_progress, resolved)
 * @param {string} lang - 语言 (zh/en)，默认 'zh'
 * @returns {Promise<Object>} 问题列表响应，包含 issues, total, filtered_count
 */
export async function getIssues(region = 'cn-north-1', filters = {}, lang = 'zh') {
  const params = new URLSearchParams({ region, lang })
  
  // 添加筛选条件
  if (filters.issue_type) {
    params.append('issue_type', filters.issue_type)
  }
  if (filters.priority) {
    params.append('priority', filters.priority)
  }
  if (filters.status) {
    params.append('status', filters.status)
  }
  
  const res = await fetch(`${API_BASE}/issues?${params}`)
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: '获取问题列表失败' }))
    throw new Error(error.detail || '获取问题列表失败')
  }
  return res.json()
}

/**
 * 获取问题详情
 * 
 * 返回单个问题的详细信息，包括状态历史记录。
 * 
 * @param {string} issueId - 问题 ID
 * @param {string} region - AWS 区域，默认 'cn-north-1'
 * @returns {Promise<Object>} 问题详情，包含 issue, state, priority_label, priority_color
 */
export async function getIssueDetail(issueId, region = 'cn-north-1') {
  const params = new URLSearchParams({ region })
  const res = await fetch(`${API_BASE}/issues/${encodeURIComponent(issueId)}?${params}`)
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: '获取问题详情失败' }))
    throw new Error(error.detail || '获取问题详情失败')
  }
  return res.json()
}

/**
 * 更新问题状态
 * 
 * 更新问题的状态，并记录状态变更历史。
 * 
 * @param {string} issueId - 问题 ID
 * @param {string} status - 新状态 (new, acknowledged, in_progress, resolved)
 * @param {string} operator - 操作人
 * @param {string} [comment] - 备注
 * @param {string} region - AWS 区域，默认 'cn-north-1'
 * @returns {Promise<Object>} 更新后的状态信息
 */
export async function updateIssueStatus(issueId, status, operator, comment = null, region = 'cn-north-1') {
  const params = new URLSearchParams({ region })
  const body = {
    status,
    operator
  }
  if (comment) {
    body.comment = comment
  }
  
  const res = await fetch(`${API_BASE}/issues/${encodeURIComponent(issueId)}/status?${params}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  })
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: '更新问题状态失败' }))
    throw new Error(error.detail || '更新问题状态失败')
  }
  return res.json()
}

/**
 * 获取关联分析结果
 * 
 * 对当前所有问题进行 AI 关联分析，返回关联组列表。
 * 
 * @param {string} region - AWS 区域，默认 'cn-north-1'
 * @param {string} lang - 语言 (zh/en)，默认 'zh'
 * @returns {Promise<Object>} 关联分析结果，包含 correlations, total_groups, total_correlated_issues
 */
export async function getCorrelations(region = 'cn-north-1', lang = 'zh') {
  const params = new URLSearchParams({ region, lang })
  const res = await fetch(`${API_BASE}/correlations?${params}`)
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: '获取关联分析失败' }))
    throw new Error(error.detail || '获取关联分析失败')
  }
  return res.json()
}
