const API_BASE = 'http://localhost:8000/api/v1/health'

export async function chatWithHealth(message, sessionId = 'default', region = 'us-east-1', lang = 'zh') {
  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId, region, lang })
  })
  return response.json()
}

export async function chatWithHealthStream(message, sessionId = 'default', region = 'us-east-1', lang = 'zh', onChunk, onDone, onError) {
  try {
    const res = await fetch(`${API_BASE}/chat/stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session_id: sessionId, region, lang })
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

export async function clearHealthHistory(sessionId = 'default') {
  const response = await fetch(`${API_BASE}/chat/clear?session_id=${sessionId}`, {
    method: 'POST'
  })
  return response.json()
}

export async function getHealthHistory(sessionId = 'default') {
  const response = await fetch(`${API_BASE}/chat/history?session_id=${sessionId}`)
  return response.json()
}

export async function getHealthSummary(region = 'us-east-1') {
  const response = await fetch(`${API_BASE}/summary?region=${region}`)
  return response.json()
}
