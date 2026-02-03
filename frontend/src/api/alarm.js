import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1/alarms',
  timeout: 60000
})

export async function listAlarms(region, state = null) {
  const params = { region }
  if (state) params.state = state
  const { data } = await api.get('', { params })
  return data
}

export async function getResourceAlarms(resourceId, region) {
  const { data } = await api.get(`/resource/${resourceId}`, { params: { region } })
  return data.alarms
}

export async function getResourcesAlarms(resourceIds, region) {
  const { data } = await api.post(`/resources?region=${region}`, resourceIds)
  return data.alarms_by_resource
}

export async function getAlarmSummary(region) {
  const { data } = await api.get('/summary', { params: { region } })
  return data
}

// 告警自动分析
export async function getMonitorStatus(region) {
  const { data } = await api.get('/monitor/status', { params: { region } })
  return data
}

export async function startMonitor(region, snsTopicArn = null) {
  const { data } = await api.post(`/monitor/start?region=${region}`, { sns_topic_arn: snsTopicArn })
  return data
}

export async function stopMonitor(region) {
  const { data } = await api.post(`/monitor/stop?region=${region}`)
  return data
}

export async function analyzeAlarm(region, alarm, snsTopicArn = null) {
  const { data } = await api.post(`/analyze?region=${region}`, { alarm, sns_topic_arn: snsTopicArn })
  return data
}

export async function getAnalysisHistory(region, limit = 20) {
  const { data } = await api.get('/analysis/history', { params: { region, limit } })
  return data.history
}

export async function listSnsTopics(region) {
  const { data } = await api.get('/sns/topics', { params: { region } })
  return data.topics
}
