/**
 * 事件调查 API
 */
const API_BASE = 'http://localhost:8000/api/v1/investigation'

export async function chatWithInvestigation(message, sessionId = 'default', region = 'cn-north-1', lang = 'zh') {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId, region, lang })
  })
  if (!res.ok) throw new Error('Chat failed')
  return res.json()
}

/**
 * 流式对话 - 返回 EventSource 风格的流
 */
export async function chatWithInvestigationStream(message, sessionId = 'default', region = 'cn-north-1', lang = 'zh', onChunk, onDone, onError) {
  try {
    const res = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session_id: sessionId, region, lang })
    })
    
    if (!res.ok) {
      throw new Error('对话失败')
    }
    
    const reader = res.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''
    
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      
      buffer += decoder.decode(value, { stream: true })
      
      // 按完整行处理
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
              // 解析 JSON 编码的数据
              const text = JSON.parse(data)
              onChunk && onChunk(text)
            } catch {
              // 如果不是 JSON，直接使用原始数据
              onChunk && onChunk(data)
            }
          }
        }
      }
    }
    
    // 处理剩余的 buffer
    if (buffer.trim()) {
      const trimmedLine = buffer.trim()
      if (trimmedLine.startsWith('data: ')) {
        const data = trimmedLine.slice(6)
        if (data && data !== '[DONE]' && !data.startsWith('[ERROR]')) {
          try {
            const text = JSON.parse(data)
            onChunk && onChunk(text)
          } catch {
            onChunk && onChunk(data)
          }
        }
      }
    }
    
    onDone && onDone()
  } catch (e) {
    onError && onError(e.message)
  }
}

export async function clearInvestigationHistory(sessionId = 'default') {
  const res = await fetch(`${API_BASE}/chat/clear?session_id=${sessionId}`, {
    method: 'POST'
  })
  if (!res.ok) throw new Error('清除历史失败')
  return res.json()
}

export async function getInvestigationHistory(sessionId = 'default') {
  const res = await fetch(`${API_BASE}/chat/history?session_id=${sessionId}`)
  if (!res.ok) throw new Error('获取历史失败')
  return res.json()
}

export async function getInvestigationSummary(sessionId = 'default') {
  const res = await fetch(`${API_BASE}/summary?session_id=${sessionId}`)
  if (!res.ok) throw new Error('获取摘要失败')
  return res.json()
}

export async function createCaseFromInvestigation(sessionId, subject, severity = 'normal', serviceCode = 'general-info') {
  const res = await fetch(`${API_BASE}/create-case`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      subject,
      severity,
      service_code: serviceCode
    })
  })
  if (!res.ok) throw new Error('创建案例失败')
  return res.json()
}
