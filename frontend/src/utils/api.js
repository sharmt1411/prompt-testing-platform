/**
 * API 请求工具
 */
// 动态获取当前访问的域名或 IP，假设后端始终运行在 8766 端口
const BASE_URL = `http://${window.location.hostname}:8766/api`

function getAuthHeader() {
  const token = localStorage.getItem('token')
  return token ? { 'Authorization': `Bearer ${token}` } : {}
}

export async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`
  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...getAuthHeader(),
      ...options.headers,
    },
    ...options,
  }

  if (config.body && typeof config.body === 'object') {
    config.body = JSON.stringify(config.body)
  }

  const response = await fetch(url, config)

  if (!response.ok) {
    let errorDetail = '请求失败'
    try {
      const errorJson = await response.json()
      errorDetail = typeof errorJson.detail === 'object' ? JSON.stringify(errorJson.detail) : errorJson.detail
    } catch (e) {
      // ignore
    }

    if (response.status === 401) {
      localStorage.removeItem('token')
      // 延迟跳转，以便能看到 toast 或者 console
      setTimeout(() => {
        window.location.href = '/login'
      }, 1500)
      throw new Error(`认证失败 (401): ${errorDetail}`)
    }
    throw new Error(errorDetail || `HTTP ${response.status}`)
  }

  return response.json()
}

export const api = {
  // Auth & Users
  login: (data) => request('/auth/login', { method: 'POST', body: data }),
  changePassword: (data) => request('/auth/password', { method: 'PUT', body: data }),
  getUsers: () => request('/users'),
  createUser: (data) => request('/users', { method: 'POST', body: data }),
  deleteUser: (id) => request(`/users/${id}`, { method: 'DELETE' }),

  // API Keys
  getKeys: () => request('/keys'),
  createKey: (data) => request('/keys', { method: 'POST', body: data }),
  updateKey: (id, data) => request(`/keys/${id}`, { method: 'PUT', body: data }),
  deleteKey: (id) => request(`/keys/${id}`, { method: 'DELETE' }),

  // Models
  getModels: () => request('/models'),
  createModel: (data) => request('/models', { method: 'POST', body: data }),
  updateModel: (id, data) => request(`/models/${id}`, { method: 'PUT', body: data }),
  deleteModel: (id) => request(`/models/${id}`, { method: 'DELETE' }),

  // Conversations
  getConversations: () => request('/conversations'),
  getConversation: (id) => request(`/conversations/${id}`),
  saveConversation: (data) => request('/conversations', { method: 'POST', body: data }),
  deleteConversation: (id) => request(`/conversations/${id}`, { method: 'DELETE' }),
  deleteMessage: (convId, msgId) => request(`/conversations/${convId}/messages/${msgId}`, { method: 'DELETE' }),
  updateMessage: (convId, msgId, data) =>
    request(`/conversations/${convId}/messages/${msgId}`, { method: 'PUT', body: data }),

  // Settings
  getSettings: () => request('/settings'),
  updateSettings: (data) => request('/settings', { method: 'PUT', body: data }),

  // Chat (SSE - handled separately)
  chatStreamUrl: `${BASE_URL}/chat/send`,
  regenerateStreamUrl: `${BASE_URL}/chat/regenerate`,

  // Datasets
  getDatasets: () => request('/datasets'),
  getDataset: (id) => request(`/datasets/${id}`),
  createDataset: (data) => request('/datasets', { method: 'POST', body: data }),
  updateDataset: (id, data) => request(`/datasets/${id}`, { method: 'PUT', body: data }),
  deleteDataset: (id) => request(`/datasets/${id}`, { method: 'DELETE' }),
  
  // Dataset Items
  createDatasetItem: (datasetId, data) => request(`/datasets/${datasetId}/items`, { method: 'POST', body: data }),
  updateDatasetItem: (datasetId, itemId, data) => request(`/datasets/${datasetId}/items/${itemId}`, { method: 'PUT', body: data }),
  deleteDatasetItem: (datasetId, itemId) => request(`/datasets/${datasetId}/items/${itemId}`, { method: 'DELETE' }),

  // Evaluation
  startEvalTask: (data) => request('/eval/start', { method: 'POST', body: data }),
  getEvalTasks: () => request('/eval/tasks'),
  getEvalTask: (id) => request(`/eval/tasks/${id}`),
  deleteEvalTask: (id) => request(`/eval/tasks/${id}`, { method: 'DELETE' }),

  // Detect
  detectThinking: (data) => request('/detect/thinking', { method: 'POST', body: data }),
}

/**
 * SSE 流式请求
 */
export async function streamChat(url, body, callbacks, signal) {
  const { onToken, onStats, onDone, onError } = callbacks

  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(body),
      signal,
    })

    if (!response.ok) {
      if (response.status === 401) {
        localStorage.removeItem('token')
        window.location.href = '/login'
        onError?.('认证已过期，请重新登录')
        return
      }
      const error = await response.json().catch(() => ({ detail: '请求失败' }))
      onError?.(error.detail || `HTTP ${response.status}`)
      return
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (data.content) {
              onToken?.(data.content)
            }
          } catch (e) {
            // ignore parse errors
          }
        } else if (line.startsWith('event: stats')) {
          // 下一行是 stats 数据
        } else if (line.startsWith('event: done')) {
          onDone?.()
        } else if (line.startsWith('event: error')) {
          // 下一行是 error 数据
        } else if (line.startsWith('data: ') && buffer.includes('stats')) {
          // handled above
        }

        // 处理 event 后面的 data 行
        if (line.startsWith('data: ') && lines.length > 0) {
          // Stats data parsing
        }
      }
    }

    // 处理剩余的 buffer
    if (buffer.trim()) {
      const lines = buffer.split('\n')
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (data.content) onToken?.(data.content)
            if (data.error) onError?.(data.error)
          } catch (e) {}
        }
      }
    }

    onDone?.()
  } catch (error) {
    if (error.name === 'AbortError' || signal?.aborted) {
      onDone?.({ aborted: true })
    } else {
      onError?.(error.message)
    }
  }
}

/**
 * 更完善的 SSE 流式请求处理
 */
export async function streamChatSSE(url, body, callbacks, signal) {
  const { onToken, onStats, onDone, onError } = callbacks

  try {
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeader() },
      body: JSON.stringify(body),
      signal,
    })

    if (!response.ok) {
      if (response.status === 401) {
        localStorage.removeItem('token')
        window.location.href = '/login'
        onError?.('认证已过期，请重新登录')
        return
      }
      const error = await response.json().catch(() => ({ detail: '请求失败' }))
      onError?.(error.detail || `HTTP ${response.status}`)
      return
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    let currentEvent = 'message'

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })

      // 按双换行分割 SSE 事件，兼容 \r\n
      const events = buffer.split(/\r?\n\r?\n/)
      buffer = events.pop() || ''

      for (const eventBlock of events) {
        const lines = eventBlock.split('\n')
        let eventType = 'message'
        let eventData = ''

        for (const line of lines) {
          if (line.startsWith('event: ')) {
            eventType = line.slice(7).trim()
          } else if (line.startsWith('data: ')) {
            eventData = line.slice(6)
          }
        }

        if (!eventData) continue

        try {
          if (eventType === 'stats') {
            const stats = JSON.parse(eventData)
            onStats?.(stats)
          } else if (eventType === 'done') {
            onDone?.()
            return
          } else if (eventType === 'error') {
            const errData = JSON.parse(eventData)
            onError?.(errData.error)
            return
          } else if (eventType === 'tool_calls') {
            const toolCallsData = JSON.parse(eventData)
            callbacks.onToolCalls?.(toolCallsData)
          } else {
            // 默认 message 事件 → token
            const data = JSON.parse(eventData)
            if (data.reasoning_content) {
              callbacks.onReasoningToken?.(data.reasoning_content)
            }
            if (data.content) {
              onToken?.(data.content)
            }
          }
        } catch (e) {
          console.error("SSE Parsing or Callback Error:", e, "EventData:", eventData, "EventType:", eventType)
        }
      }
    }

    onDone?.()
  } catch (error) {
    if (error.name === 'AbortError' || signal?.aborted) {
      onDone?.({ aborted: true })
    } else {
      onError?.(error.message)
    }
  }
}
