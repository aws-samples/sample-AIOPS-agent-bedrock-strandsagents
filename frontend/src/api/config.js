import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1/config',
  timeout: 30000
})

export async function getConfig() {
  const { data } = await api.get('')
  return data
}

export async function getLLMConfig() {
  const { data } = await api.get('/llm')
  return data
}

export async function updateLLMConfig(config) {
  const { data } = await api.put('/llm', config)
  return data
}

export async function testLLMConnection() {
  const { data } = await api.post('/llm/test')
  return data
}

export async function getLLMProviders() {
  const { data } = await api.get('/llm/providers')
  return data.providers
}
