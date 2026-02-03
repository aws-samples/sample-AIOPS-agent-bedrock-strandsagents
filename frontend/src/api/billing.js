/**
 * 账单分析 API
 */
const API_BASE = 'http://localhost:8000/api/v1/billing'

export async function getBillingSummary() {
  const res = await fetch(`${API_BASE}/summary`)
  if (!res.ok) throw new Error('获取账单摘要失败')
  return res.json()
}

export async function getMonthlyCost(months = 6) {
  const res = await fetch(`${API_BASE}/monthly?months=${months}`)
  if (!res.ok) throw new Error('获取月度成本失败')
  return res.json()
}

export async function getDailyCost(days = 30) {
  const res = await fetch(`${API_BASE}/daily?days=${days}`)
  if (!res.ok) throw new Error('获取日成本失败')
  return res.json()
}

export async function getServiceBreakdown(days = 30) {
  const res = await fetch(`${API_BASE}/services?days=${days}`)
  if (!res.ok) throw new Error('获取服务成本失败')
  return res.json()
}

export async function getCostForecast(days = 30) {
  const res = await fetch(`${API_BASE}/forecast?days=${days}`)
  if (!res.ok) throw new Error('获取成本预测失败')
  return res.json()
}

export async function getTopResources(days = 30, limit = 20) {
  const res = await fetch(`${API_BASE}/top-resources?days=${days}&limit=${limit}`)
  if (!res.ok) throw new Error('获取资源成本失败')
  return res.json()
}

export async function chatWithBilling(message, sessionId = 'default', lang = 'zh') {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId, lang })
  })
  if (!res.ok) throw new Error('Chat failed')
  return res.json()
}

export async function chatWithBillingStream(message, sessionId = 'default', lang = 'zh', onChunk, onDone, onError) {
  try {
    const res = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session_id: sessionId, lang })
    })
    
    if (!res.ok) throw new Error('对话失败')
    
    const reader = res.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''
    
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''
      
      for (const line of lines) {
        const trimmedLine = line.trim()
        if (trimmedLine.startsWith('data: ')) {
          const data = trimmedLine.slice(6)
          if (data === '[DONE]') {
            onDone && onDone()
            return
          } else if (data.startsWith('[ERROR]')) {
            onError && onError(data.slice(8))
            return
          } else if (data) {
            try {
              const text = JSON.parse(data)
              onChunk && onChunk(text)
            } catch {
              onChunk && onChunk(data)
            }
          }
        }
      }
    }
    onDone && onDone()
  } catch (e) {
    onError && onError(e.message)
  }
}

export async function clearChatHistory(sessionId = 'default') {
  const res = await fetch(`${API_BASE}/chat/clear?session_id=${sessionId}`, {
    method: 'POST'
  })
  if (!res.ok) throw new Error('清除历史失败')
  return res.json()
}

export async function getChatHistory(sessionId = 'default') {
  const res = await fetch(`${API_BASE}/chat/history?session_id=${sessionId}`)
  if (!res.ok) throw new Error('获取历史失败')
  return res.json()
}
