<template>
  <div class="topology-container">
    <!-- 告警摘要栏 -->
    <div v-if="alarmSummary" class="alarm-bar">
      <div class="alarm-summary">
        <span class="alarm-badge alarm" v-if="alarmSummary.by_state.ALARM > 0">
          🔴 {{ alarmSummary.by_state.ALARM }} {{ t('alarm.alarming') }}
        </span>
        <span class="alarm-badge ok">
          🟢 {{ alarmSummary.by_state.OK }} {{ t('alarm.ok') }}
        </span>
        <span class="alarm-badge insufficient" v-if="alarmSummary.by_state.INSUFFICIENT_DATA > 0">
          🟡 {{ alarmSummary.by_state.INSUFFICIENT_DATA }} {{ t('alarm.insufficientData') }}
        </span>
      </div>
      <el-button size="small" @click="showAlarmPanel = !showAlarmPanel">
        {{ showAlarmPanel ? t('common.close') : t('common.view') }}
      </el-button>
    </div>
    
    <VueFlow 
      :nodes="nodes" 
      :edges="edges" 
      :default-viewport="{ zoom: 0.8 }"
      fit-view-on-init
      @node-click="onNodeClick"
    >
      <Background />
      <Controls />
      <MiniMap />
      
      <template #node-custom="{ data }">
        <div 
          :class="['custom-node', `node-${data.nodeType}`, { 'node-selected': selectedNodeId === data.resourceId, 'node-alarming': isNodeAlarming(data.resourceId) }]"
          @mouseenter="onNodeHover(data.resourceId)"
          @mouseleave="onNodeLeave"
        >
          <div class="alarm-indicator" v-if="isNodeAlarming(data.resourceId)">🔴</div>
          <div class="node-icon">{{ nodeIcons[data.nodeType] || '📦' }}</div>
          <div class="node-label">{{ data.label }}</div>
          <div class="node-sublabel" v-if="data.sublabel">{{ data.sublabel }}</div>
        </div>
      </template>
    </VueFlow>
    
    <!-- 告警面板 -->
    <transition name="slide">
      <div v-if="showAlarmPanel && alarmSummary" class="alarm-panel">
        <div class="panel-header">
          <span>🔔 {{ t('alarm.list') }}</span>
          <button class="panel-close" @click="showAlarmPanel = false">✕</button>
        </div>
        <div class="alarm-list">
          <div v-if="alarmSummary.alarming.length === 0" class="no-alarms">
            ✅ {{ t('alarm.noAlarms') }}
          </div>
          <div v-for="alarm in alarmSummary.alarming" :key="alarm.name" class="alarm-item">
            <div class="alarm-name">🔴 {{ alarm.name }}</div>
            <div class="alarm-namespace">{{ alarm.namespace }}</div>
            <div class="alarm-reason">{{ alarm.reason }}</div>
          </div>
        </div>
      </div>
    </transition>
    
    <!-- 详情面板 -->
    <transition name="slide">
      <div v-if="selectedNode" class="detail-panel">
        <div class="panel-header">
          <span class="panel-icon">{{ nodeIcons[selectedNode.type] }}</span>
          <span class="panel-title">{{ typeLabels[selectedNode.type] }}</span>
          <button class="panel-close" @click="selectedNode = null">✕</button>
        </div>
        <div class="panel-body">
          <div class="detail-item">
            <label>{{ t('common.name') }}</label>
            <span>{{ selectedNode.name || '-' }}</span>
          </div>
          <div class="detail-item">
            <label>ID</label>
            <span class="mono">{{ selectedNode.id }}</span>
          </div>
          <div class="detail-item" v-for="(value, key) in selectedNode.properties" :key="key">
            <label>{{ propertyLabels[key] || key }}</label>
            <span :class="{ mono: isMonoValue(key) }">{{ formatValue(value) }}</span>
          </div>
        </div>
        
        <!-- 资源告警 -->
        <div v-if="selectedNodeAlarms.length > 0" class="panel-alarms">
          <div class="related-title">🔔 {{ t('alarm.list') }}</div>
          <div v-for="alarm in selectedNodeAlarms" :key="alarm.name" class="resource-alarm">
            <span :class="['alarm-state', alarm.state.toLowerCase()]">{{ stateIcons[alarm.state] }}</span>
            <span class="alarm-name">{{ alarm.name }}</span>
          </div>
        </div>
        
        <!-- 深入调查按钮 -->
        <div class="panel-actions">
          <el-button type="primary" size="small" @click="startInvestigation">
            <el-icon><Search /></el-icon> {{ t('topology.investigate') }}
          </el-button>
        </div>
        
        <div class="panel-footer">
          <div class="related-title">{{ t('topology.relatedResources') }}</div>
          <div class="related-list">
            <div 
              v-for="rel in relatedNodes" 
              :key="rel.id" 
              class="related-item"
              @click="selectNodeById(rel.id)"
            >
              <span class="rel-icon">{{ nodeIcons[rel.type] }}</span>
              <span class="rel-name">{{ rel.name || rel.id }}</span>
              <span class="rel-relation">{{ rel.relation }}</span>
            </div>
            <div v-if="!relatedNodes.length" class="no-related">{{ t('topology.noRelated') }}</div>
          </div>
        </div>
      </div>
    </transition>
    
    <!-- 图例 -->
    <div class="legend">
      <div class="legend-title">{{ t('topology.legend') }}</div>
      <div class="legend-items">
        <div v-for="(icon, type) in usedNodeTypes" :key="type" class="legend-item">
          <span class="legend-icon">{{ icon }}</span>
          <span class="legend-label">{{ typeLabels[type] }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { VueFlow } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { MiniMap } from '@vue-flow/minimap'
import { getAlarmSummary, getResourcesAlarms } from '../api/alarm'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/minimap/dist/style.css'

const { t, locale } = useI18n()

const props = defineProps({
  topology: { type: Object, required: true },
  region: { type: String, default: 'cn-north-1' }
})

const emit = defineEmits(['start-investigation'])

const selectedNode = ref(null)
const selectedNodeId = ref(null)
const hoveredNodeId = ref(null)
const alarmSummary = ref(null)
const alarmsByResource = ref({})
const showAlarmPanel = ref(false)

const stateIcons = {
  ALARM: '🔴',
  OK: '🟢',
  INSUFFICIENT_DATA: '🟡'
}

const nodeIcons = {
  vpc: '🌐', subnet: '📁', igw: '🌍', nat: '🔄', ec2: '💻',
  route_table: '🗺️', security_group: '🔒', vpc_endpoint: '🔌',
  vpc_peering: '🔗', alb: '⚖️', nlb: '⚡', clb: '📊',
  tgw_attachment: '🚇', nacl: '🛡️',
  // P0: 数据库
  rds: '🗄️', aurora: '🌟', redis: '🔴', memcached: '💾',
  // P1: 计算
  ecs: '🐳', eks: '☸️', lambda: '⚡'
}

const typeLabelsZh = {
  vpc: 'VPC', subnet: '子网', igw: 'Internet Gateway', nat: 'NAT Gateway',
  ec2: 'EC2 实例', route_table: '路由表', security_group: '安全组',
  vpc_endpoint: 'VPC Endpoint', vpc_peering: 'VPC Peering',
  alb: 'ALB', nlb: 'NLB', clb: 'CLB', tgw_attachment: 'Transit Gateway', nacl: 'Network ACL',
  rds: 'RDS', aurora: 'Aurora', redis: 'ElastiCache Redis', memcached: 'ElastiCache Memcached',
  ecs: 'ECS 服务', eks: 'EKS 集群', lambda: 'Lambda 函数'
}

const typeLabelsEn = {
  vpc: 'VPC', subnet: 'Subnet', igw: 'Internet Gateway', nat: 'NAT Gateway',
  ec2: 'EC2 Instance', route_table: 'Route Table', security_group: 'Security Group',
  vpc_endpoint: 'VPC Endpoint', vpc_peering: 'VPC Peering',
  alb: 'ALB', nlb: 'NLB', clb: 'CLB', tgw_attachment: 'Transit Gateway', nacl: 'Network ACL',
  rds: 'RDS', aurora: 'Aurora', redis: 'ElastiCache Redis', memcached: 'ElastiCache Memcached',
  ecs: 'ECS Service', eks: 'EKS Cluster', lambda: 'Lambda Function'
}

const typeLabels = computed(() => locale.value === 'zh' ? typeLabelsZh : typeLabelsEn)

const propertyLabelsZh = {
  cidr: 'CIDR', az: '可用区', state: '状态', public: '公有子网',
  instance_type: '实例类型', private_ip: '私有 IP', public_ip: '公有 IP',
  is_main: '主路由表', route_count: '路由数', inbound_rules: '入站规则',
  outbound_rules: '出站规则', service: '服务', type: '类型',
  peer_vpc_id: '对等 VPC', peer_cidr: '对等 CIDR', dns_name: 'DNS 名称',
  scheme: '模式', tgw_id: 'Transit Gateway ID', is_default: '默认',
  engine: '引擎', engine_version: '引擎版本', instance_class: '实例类型',
  endpoint: '端点', port: '端口', multi_az: '多可用区', storage_type: '存储类型',
  allocated_storage: '存储大小(GB)', node_type: '节点类型', num_nodes: '节点数',
  cluster: '集群', desired_count: '期望数量', running_count: '运行数量',
  launch_type: '启动类型', task_definition: '任务定义', version: '版本',
  platform_version: '平台版本', endpoint_public: '公网访问', endpoint_private: '私网访问',
  runtime: '运行时', memory: '内存(MB)', timeout: '超时(秒)', handler: '处理程序',
  code_size: '代码大小', last_modified: '最后修改'
}

const propertyLabelsEn = {
  cidr: 'CIDR', az: 'Availability Zone', state: 'State', public: 'Public Subnet',
  instance_type: 'Instance Type', private_ip: 'Private IP', public_ip: 'Public IP',
  is_main: 'Main Route Table', route_count: 'Route Count', inbound_rules: 'Inbound Rules',
  outbound_rules: 'Outbound Rules', service: 'Service', type: 'Type',
  peer_vpc_id: 'Peer VPC', peer_cidr: 'Peer CIDR', dns_name: 'DNS Name',
  scheme: 'Scheme', tgw_id: 'Transit Gateway ID', is_default: 'Default',
  engine: 'Engine', engine_version: 'Engine Version', instance_class: 'Instance Class',
  endpoint: 'Endpoint', port: 'Port', multi_az: 'Multi-AZ', storage_type: 'Storage Type',
  allocated_storage: 'Storage (GB)', node_type: 'Node Type', num_nodes: 'Node Count',
  cluster: 'Cluster', desired_count: 'Desired Count', running_count: 'Running Count',
  launch_type: 'Launch Type', task_definition: 'Task Definition', version: 'Version',
  platform_version: 'Platform Version', endpoint_public: 'Public Access', endpoint_private: 'Private Access',
  runtime: 'Runtime', memory: 'Memory (MB)', timeout: 'Timeout (s)', handler: 'Handler',
  code_size: 'Code Size', last_modified: 'Last Modified'
}

const propertyLabels = computed(() => locale.value === 'zh' ? propertyLabelsZh : propertyLabelsEn)

const nodesMap = computed(() => {
  const map = {}
  for (const n of props.topology.nodes) map[n.id] = n
  return map
})

// 按可用区分组的子网
const subnetsByAz = computed(() => {
  const groups = {}
  for (const node of props.topology.nodes) {
    if (node.type === 'subnet') {
      const az = node.properties?.az || 'unknown'
      if (!groups[az]) groups[az] = []
      groups[az].push(node)
    }
  }
  return groups
})

// 当前使用的节点类型（用于图例）
const usedNodeTypes = computed(() => {
  const types = {}
  for (const node of props.topology.nodes) {
    if (!types[node.type]) types[node.type] = nodeIcons[node.type]
  }
  return types
})

// 关联节点
const relatedNodes = computed(() => {
  if (!selectedNode.value) return []
  const related = []
  for (const edge of props.topology.edges) {
    if (edge.source === selectedNode.value.id) {
      const target = nodesMap.value[edge.target]
      if (target) related.push({ ...target, relation: edge.relation })
    } else if (edge.target === selectedNode.value.id) {
      const source = nodesMap.value[edge.source]
      if (source) related.push({ ...source, relation: edge.relation })
    }
  }
  return related
})

// 选中节点的告警
const selectedNodeAlarms = computed(() => {
  if (!selectedNode.value) return []
  return alarmsByResource.value[selectedNode.value.id] || []
})

// 检查节点是否有告警
function isNodeAlarming(resourceId) {
  const alarms = alarmsByResource.value[resourceId] || []
  return alarms.some(a => a.state === 'ALARM')
}

// 加载告警数据
async function loadAlarms() {
  try {
    // 加载告警摘要
    alarmSummary.value = await getAlarmSummary(props.region)
    
    // 获取所有资源 ID
    const resourceIds = props.topology.nodes.map(n => n.id)
    if (resourceIds.length > 0) {
      alarmsByResource.value = await getResourcesAlarms(resourceIds, props.region)
    }
  } catch (e) {
    console.error('加载告警失败', e)
  }
}

// 监听拓扑变化，重新加载告警
watch(() => props.topology, () => {
  loadAlarms()
}, { immediate: true })

// 节点布局计算
const nodes = computed(() => {
  const result = []
  const azList = Object.keys(subnetsByAz.value).sort()
  const azWidth = 280
  const startX = 50
  
  // VPC 节点在最上方
  const vpcNode = props.topology.nodes.find(n => n.type === 'vpc')
  if (vpcNode) {
    result.push({
      id: vpcNode.id, type: 'custom',
      position: { x: startX + (azList.length * azWidth) / 2 - 60, y: 20 },
      data: { label: vpcNode.name || 'VPC', nodeType: 'vpc', resourceId: vpcNode.id, sublabel: vpcNode.properties?.cidr }
    })
  }
  
  // IGW 在 VPC 上方
  const igws = props.topology.nodes.filter(n => n.type === 'igw')
  igws.forEach((igw, i) => {
    result.push({
      id: igw.id, type: 'custom',
      position: { x: startX + i * 150, y: 100 },
      data: { label: igw.name || 'IGW', nodeType: 'igw', resourceId: igw.id }
    })
  })
  
  // TGW 和 Peering 在右侧
  const tgws = props.topology.nodes.filter(n => n.type === 'tgw_attachment')
  const peerings = props.topology.nodes.filter(n => n.type === 'vpc_peering')
  let rightY = 100
  ;[...tgws, ...peerings].forEach((node) => {
    result.push({
      id: node.id, type: 'custom',
      position: { x: startX + azList.length * azWidth + 50, y: rightY },
      data: { label: node.name || node.type, nodeType: node.type, resourceId: node.id, sublabel: node.properties?.peer_vpc_id }
    })
    rightY += 80
  })
  
  // Load Balancers
  const lbs = props.topology.nodes.filter(n => ['alb', 'nlb', 'clb'].includes(n.type))
  lbs.forEach((lb, i) => {
    result.push({
      id: lb.id, type: 'custom',
      position: { x: startX + 200 + i * 150, y: 100 },
      data: { label: lb.name || lb.type.toUpperCase(), nodeType: lb.type, resourceId: lb.id, sublabel: lb.properties?.scheme }
    })
  })
  
  // 按可用区布局子网和其中的资源
  azList.forEach((az, azIndex) => {
    const azX = startX + azIndex * azWidth
    const subnets = subnetsByAz.value[az] || []
    
    subnets.forEach((subnet, subnetIndex) => {
      const subnetY = 200 + subnetIndex * 200
      const isPublic = subnet.properties?.public
      
      // 子网节点
      result.push({
        id: subnet.id, type: 'custom',
        position: { x: azX, y: subnetY },
        data: { 
          label: subnet.name || subnet.id, 
          nodeType: 'subnet', 
          resourceId: subnet.id,
          sublabel: `${subnet.properties?.cidr} ${isPublic ? '(公有)' : '(私有)'}`
        }
      })
      
      // 子网内的资源
      let resourceY = subnetY + 80
      const inSubnetResources = getResourcesInSubnet(subnet.id)
      inSubnetResources.forEach((res) => {
        result.push({
          id: res.id, type: 'custom',
          position: { x: azX + 20, y: resourceY },
          data: { label: res.name || res.id, nodeType: res.type, resourceId: res.id, sublabel: res.properties?.private_ip }
        })
        resourceY += 70
      })
    })
  })
  
  // 其他资源（路由表、安全组、NACL）放在底部
  const otherTypes = ['route_table', 'security_group', 'nacl', 'vpc_endpoint']
  let bottomY = 600
  let bottomX = startX
  
  for (const type of otherTypes) {
    const items = props.topology.nodes.filter(n => n.type === type)
    items.forEach((item) => {
      result.push({
        id: item.id, type: 'custom',
        position: { x: bottomX, y: bottomY },
        data: { label: item.name || item.id, nodeType: item.type, resourceId: item.id }
      })
      bottomX += 160
      if (bottomX > startX + azList.length * azWidth) {
        bottomX = startX
        bottomY += 80
      }
    })
  }
  
  return result
})

function getResourcesInSubnet(subnetId) {
  const resources = []
  for (const edge of props.topology.edges) {
    if (edge.target === subnetId && edge.relation === 'in_subnet') {
      const node = nodesMap.value[edge.source]
      // 包含所有可以在子网内显示的资源类型
      if (node && ['ec2', 'nat', 'rds', 'aurora', 'redis', 'memcached', 'ecs', 'eks', 'lambda'].includes(node.type)) {
        resources.push(node)
      }
    }
  }
  return resources
}

// 边
const edges = computed(() => {
  return props.topology.edges.map((edge, idx) => {
    const isHighlighted = selectedNodeId.value && 
      (edge.source === selectedNodeId.value || edge.target === selectedNodeId.value)
    return {
      id: `e-${idx}`,
      source: edge.source,
      target: edge.target,
      animated: isHighlighted,
      style: { 
        stroke: isHighlighted ? '#409eff' : '#b1b1b7',
        strokeWidth: isHighlighted ? 2 : 1
      }
    }
  })
})

function onNodeClick(event) {
  const nodeId = event.node.data.resourceId
  selectedNodeId.value = nodeId
  selectedNode.value = nodesMap.value[nodeId]
}

function selectNodeById(id) {
  selectedNodeId.value = id
  selectedNode.value = nodesMap.value[id]
}

function onNodeHover(id) {
  hoveredNodeId.value = id
}

function onNodeLeave() {
  hoveredNodeId.value = null
}

function isMonoValue(key) {
  return ['private_ip', 'public_ip', 'cidr', 'peer_cidr', 'dns_name'].includes(key)
}

function formatValue(value) {
  if (typeof value === 'boolean') return value ? t('common.yes') : t('common.no')
  if (value === null || value === undefined) return '-'
  return String(value)
}

function startInvestigation() {
  if (!selectedNode.value) return
  
  const node = selectedNode.value
  const alarms = selectedNodeAlarms.value
  
  // 构建资源上下文
  let context = `请帮我调查以下 AWS 资源：

资源类型: ${typeLabels[node.type] || node.type}
资源 ID: ${node.id}
资源名称: ${node.name || '无'}
区域: ${props.region}
`

  // 添加属性信息
  if (node.properties && Object.keys(node.properties).length > 0) {
    context += '\n资源属性:\n'
    for (const [key, value] of Object.entries(node.properties)) {
      const label = propertyLabels[key] || key
      context += `  - ${label}: ${formatValue(value)}\n`
    }
  }
  
  // 添加告警信息
  if (alarms.length > 0) {
    context += '\n相关告警:\n'
    for (const alarm of alarms) {
      context += `  - ${stateIcons[alarm.state]} ${alarm.name} (${alarm.state})\n`
    }
  }
  
  context += '\n请检查这个资源的状态，分析是否存在问题，并提供建议。'
  
  emit('start-investigation', {
    region: props.region,
    message: context
  })
}
</script>

<style scoped>
.topology-container {
  position: relative;
  height: 100%;
  width: 100%;
}

.custom-node {
  padding: 8px 12px;
  border-radius: 8px;
  background: white;
  border: 2px solid #ddd;
  min-width: 100px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s ease;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.custom-node:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}

.node-selected {
  box-shadow: 0 0 0 3px #409eff;
}

.node-alarming {
  animation: alarm-pulse 1.5s infinite;
  border-color: #f56c6c !important;
}

@keyframes alarm-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(245, 108, 108, 0.4); }
  50% { box-shadow: 0 0 0 8px rgba(245, 108, 108, 0); }
}

.alarm-indicator {
  position: absolute;
  top: -8px;
  right: -8px;
  font-size: 14px;
}

.node-vpc { border-color: #409eff; background: #ecf5ff; }
.node-subnet { border-color: #67c23a; background: #f0f9eb; }
.node-igw { border-color: #e6a23c; background: #fdf6ec; }
.node-nat { border-color: #f56c6c; background: #fef0f0; }
.node-ec2 { border-color: #909399; background: #f4f4f5; }
.node-route_table { border-color: #b37feb; background: #f9f0ff; }
.node-security_group { border-color: #36cfc9; background: #e6fffb; }
.node-vpc_endpoint { border-color: #ff85c0; background: #fff0f6; }
.node-vpc_peering { border-color: #ffc53d; background: #fffbe6; }
.node-alb { border-color: #73d13d; background: #f6ffed; }
.node-nlb { border-color: #40a9ff; background: #e6f7ff; }
.node-clb { border-color: #9254de; background: #f9f0ff; }
.node-tgw_attachment { border-color: #ff7a45; background: #fff2e8; }
.node-nacl { border-color: #597ef7; background: #f0f5ff; }
/* P0: 数据库 */
.node-rds { border-color: #1890ff; background: #e6f7ff; }
.node-aurora { border-color: #722ed1; background: #f9f0ff; }
.node-redis { border-color: #f5222d; background: #fff1f0; }
.node-memcached { border-color: #52c41a; background: #f6ffed; }
/* P1: 计算 */
.node-ecs { border-color: #13c2c2; background: #e6fffb; }
.node-eks { border-color: #2f54eb; background: #f0f5ff; }
.node-lambda { border-color: #fa8c16; background: #fff7e6; }

.node-icon { font-size: 20px; }
.node-label { font-weight: 600; font-size: 11px; margin-top: 2px; }
.node-sublabel { font-size: 9px; color: #666; margin-top: 2px; }

/* 详情面板 */
.detail-panel {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 300px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  z-index: 100;
  overflow: hidden;
}

.panel-header {
  display: flex;
  align-items: center;
  padding: 12px 15px;
  background: #f5f7fa;
  border-bottom: 1px solid #eee;
}

.panel-icon { font-size: 20px; margin-right: 8px; }
.panel-title { font-weight: 600; flex: 1; }
.panel-close {
  background: none;
  border: none;
  font-size: 16px;
  cursor: pointer;
  color: #999;
}
.panel-close:hover { color: #333; }

.panel-body {
  padding: 15px;
  max-height: 250px;
  overflow-y: auto;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  padding: 6px 0;
  border-bottom: 1px solid #f0f0f0;
}

.detail-item label {
  color: #666;
  font-size: 12px;
}

.detail-item span {
  font-size: 12px;
  color: #333;
  text-align: right;
  max-width: 180px;
  word-break: break-all;
}

.mono { font-family: monospace; font-size: 11px; }

.panel-footer {
  padding: 12px 15px;
  background: #fafafa;
  border-top: 1px solid #eee;
}

.related-title {
  font-size: 12px;
  font-weight: 600;
  color: #666;
  margin-bottom: 8px;
}

.related-list {
  max-height: 150px;
  overflow-y: auto;
}

.related-item {
  display: flex;
  align-items: center;
  padding: 6px 8px;
  margin-bottom: 4px;
  background: white;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.2s;
}

.related-item:hover { background: #e6f7ff; }

.rel-icon { margin-right: 6px; }
.rel-name { flex: 1; font-size: 11px; }
.rel-relation { font-size: 10px; color: #999; }

.no-related { font-size: 12px; color: #999; text-align: center; padding: 10px; }

/* 告警栏 */
.alarm-bar {
  position: absolute;
  top: 10px;
  left: 50%;
  transform: translateX(-50%);
  background: white;
  border-radius: 8px;
  padding: 8px 15px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  z-index: 100;
  display: flex;
  align-items: center;
  gap: 15px;
}

.alarm-summary {
  display: flex;
  gap: 10px;
}

.alarm-badge {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 4px;
}

.alarm-badge.alarm { background: #fef0f0; color: #f56c6c; }
.alarm-badge.ok { background: #f0f9eb; color: #67c23a; }
.alarm-badge.insufficient { background: #fdf6ec; color: #e6a23c; }

/* 告警面板 */
.alarm-panel {
  position: absolute;
  top: 60px;
  left: 50%;
  transform: translateX(-50%);
  width: 400px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.15);
  z-index: 100;
  overflow: hidden;
}

.alarm-list {
  max-height: 300px;
  overflow-y: auto;
  padding: 10px;
}

.no-alarms {
  text-align: center;
  padding: 20px;
  color: #67c23a;
}

.alarm-item {
  padding: 10px;
  border-bottom: 1px solid #f0f0f0;
}

.alarm-item:last-child { border-bottom: none; }

.alarm-name {
  font-weight: 600;
  font-size: 13px;
}

.alarm-namespace {
  font-size: 11px;
  color: #909399;
  margin-top: 2px;
}

.alarm-reason {
  font-size: 11px;
  color: #666;
  margin-top: 4px;
}

/* 资源告警 */
.panel-alarms {
  padding: 12px 15px;
  background: #fef0f0;
  border-top: 1px solid #fbc4c4;
}

.resource-alarm {
  display: flex;
  align-items: center;
  padding: 4px 0;
  font-size: 12px;
}

.alarm-state { margin-right: 8px; }
.alarm-state.ok { color: #67c23a; }
.alarm-state.alarm { color: #f56c6c; }
.alarm-state.insufficient_data { color: #e6a23c; }

/* 操作按钮 */
.panel-actions {
  padding: 12px 15px;
  border-top: 1px solid #eee;
  text-align: center;
}

/* 图例 */
.legend {
  position: absolute;
  bottom: 10px;
  left: 10px;
  background: white;
  border-radius: 8px;
  padding: 10px 15px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  z-index: 100;
}

.legend-title {
  font-size: 11px;
  font-weight: 600;
  color: #666;
  margin-bottom: 8px;
}

.legend-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  max-width: 400px;
}

.legend-item {
  display: flex;
  align-items: center;
  font-size: 10px;
}

.legend-icon { margin-right: 4px; }
.legend-label { color: #666; }

/* 动画 */
.slide-enter-active, .slide-leave-active {
  transition: transform 0.3s ease, opacity 0.3s ease;
}

.slide-enter-from, .slide-leave-to {
  transform: translateX(20px);
  opacity: 0;
}
</style>
