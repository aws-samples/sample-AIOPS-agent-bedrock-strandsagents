/**
 * 案例管理 API
 */
const API_BASE = 'http://localhost:8000/api/v1/cases'

export async function getCases(includeResolved = false, region = 'us-east-1') {
  const res = await fetch(`${API_BASE}?include_resolved=${includeResolved}&region=${region}`)
  if (!res.ok) throw new Error('获取案例列表失败')
  return res.json()
}

export async function getCaseById(caseId, region = 'us-east-1') {
  const res = await fetch(`${API_BASE}/${caseId}?region=${region}`)
  if (!res.ok) throw new Error('获取案例详情失败')
  return res.json()
}

export async function getCasesNeedingReminder(hours = 24, region = 'us-east-1') {
  const res = await fetch(`${API_BASE}/pending/reminder?hours=${hours}&region=${region}`)
  if (!res.ok) throw new Error('获取待催促案例失败')
  return res.json()
}

export async function setAutoRemind(caseId, enabled, intervalHours = 24, region = 'us-east-1') {
  const res = await fetch(`${API_BASE}/auto-remind`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      case_id: caseId,
      enabled,
      interval_hours: intervalHours,
      region
    })
  })
  if (!res.ok) throw new Error('设置自动催促失败')
  return res.json()
}

export async function setWatchMode(caseId, enabled, snsTopicArn = '', region = 'us-east-1') {
  const res = await fetch(`${API_BASE}/watch-mode`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      case_id: caseId,
      enabled,
      sns_topic_arn: snsTopicArn,
      region
    })
  })
  if (!res.ok) throw new Error('设置看守模式失败')
  return res.json()
}

export async function getWatchStatus() {
  const res = await fetch(`${API_BASE}/watch/status`)
  if (!res.ok) throw new Error('获取看守状态失败')
  return res.json()
}

export async function analyzeQuality(caseData, region = 'us-east-1') {
  const res = await fetch(`${API_BASE}/analyze-quality`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ case: caseData, region })
  })
  if (!res.ok) throw new Error('分析质量失败')
  return res.json()
}

export async function suggestReply(caseData) {
  const res = await fetch(`${API_BASE}/suggest-reply`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ case: caseData })
  })
  if (!res.ok) throw new Error('生成回复建议失败')
  return res.json()
}

export async function getSnsTopics(region = 'us-east-1') {
  const res = await fetch(`${API_BASE}/sns/topics?region=${region}`)
  if (!res.ok) throw new Error('获取 SNS 主题失败')
  return res.json()
}
