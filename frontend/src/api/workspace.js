import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1/workspaces',
  timeout: 30000
})

// 工作空间
export async function listWorkspaces() {
  const { data } = await api.get('')
  return data.workspaces
}

export async function createWorkspace(workspace) {
  const { data } = await api.post('', workspace)
  return data
}

export async function getWorkspace(id) {
  const { data } = await api.get(`/${id}`)
  return data
}

export async function updateWorkspace(id, updates) {
  const { data } = await api.put(`/${id}`, updates)
  return data
}

export async function deleteWorkspace(id) {
  await api.delete(`/${id}`)
}

// 快照
export async function listSnapshots(workspaceId) {
  const { data } = await api.get(`/${workspaceId}/snapshots`)
  return data.snapshots
}

export async function createSnapshot(workspaceId, snapshot) {
  const { data } = await api.post(`/${workspaceId}/snapshots`, snapshot)
  return data
}

export async function getSnapshot(workspaceId, snapshotId) {
  const { data } = await api.get(`/${workspaceId}/snapshots/${snapshotId}`)
  return data
}

export async function deleteSnapshot(workspaceId, snapshotId) {
  await api.delete(`/${workspaceId}/snapshots/${snapshotId}`)
}

// 对比
export async function compareSnapshots(workspaceId, snapshotA, snapshotB) {
  const { data } = await api.get(`/${workspaceId}/compare`, {
    params: { snapshot_a: snapshotA, snapshot_b: snapshotB }
  })
  return data
}
