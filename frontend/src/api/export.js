import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1/export',
  timeout: 60000
})

// 列出 S3 存储桶
export async function listBuckets(region) {
  const { data } = await api.get('/buckets', { params: { region } })
  return data.buckets
}

// 实时拓扑导出
export function getLiveDownloadUrl(vpcId, region) {
  return `/api/v1/export/live/${vpcId}/download?region=${region}`
}

export async function exportLiveToS3(vpcId, region, bucket, prefix = 'vpc-topology') {
  const { data } = await api.post(`/live/${vpcId}/s3?region=${region}`, { bucket, prefix })
  return data
}

// 快照导出
export function getSnapshotDownloadUrl(workspaceId, snapshotId) {
  return `/api/v1/export/snapshot/${workspaceId}/${snapshotId}/download`
}

export async function exportSnapshotToS3(workspaceId, snapshotId, bucket, prefix = 'vpc-topology') {
  const { data } = await api.post(`/snapshot/${workspaceId}/${snapshotId}/s3`, { bucket, prefix })
  return data
}

// 导出历史
export async function listExportHistory(bucket, region, prefix = 'vpc-topology', vpcId = null, workspaceId = null) {
  const params = { bucket, prefix, region }
  if (vpcId) params.vpc_id = vpcId
  if (workspaceId) params.workspace_id = workspaceId
  const { data } = await api.get('/history', { params })
  return data.exports
}
