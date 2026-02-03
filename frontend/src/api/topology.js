import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000
})

export async function getRegions() {
  const { data } = await api.get('/regions')
  return data.regions
}

export async function getVpcs(region) {
  const { data } = await api.get('/vpcs', { params: { region } })
  return data.vpcs
}

export async function getTopology(vpcId, region) {
  const { data } = await api.get(`/topology/${vpcId}`, { params: { region } })
  return data
}

export function getDiagramUrl(vpcId, region) {
  return `/api/v1/topology/${vpcId}/diagram?region=${region}`
}
