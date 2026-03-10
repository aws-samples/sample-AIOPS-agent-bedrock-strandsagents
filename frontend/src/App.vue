<template>
  <div class="app-container">
    <!-- 登录页面 -->
    <Login v-if="!isLoggedIn" @login-success="onLoginSuccess" />
    
    <!-- 主界面 -->
    <el-container v-else>
      <el-header class="header">
        <h1>AI OPS Agent {{ t('common.name') === 'Name' ? 'Assistant' : '助手' }}</h1>
        <div class="user-info">
          <!-- 语言切换 -->
          <el-dropdown @command="changeLocale" style="margin-right: 20px;">
            <span class="lang-switch">
              🌐 {{ locale === 'zh' ? '中文' : 'English' }}
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="zh" :disabled="locale === 'zh'">🇨🇳 中文</el-dropdown-item>
                <el-dropdown-item command="en" :disabled="locale === 'en'">🇺🇸 English</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <span>{{ currentUser }}</span>
          <el-button type="text" @click="handleLogout" style="color: white; margin-left: 15px;">
            {{ t('login.logout') }}
          </el-button>
        </div>
      </el-header>
      
      <el-main>
        <el-tabs v-model="activeTab" type="border-card">
          <!-- 运维驾驶舱 -->
          <el-tab-pane :label="t('nav.dashboard')" name="dashboard">
            <OpsDashboard 
              :region="selectedRegion"
              @navigate="handleDashboardNavigate"
              @issue-click="handleIssueClick"
            />
          </el-tab-pane>
          
          <!-- 实时拓扑 -->
          <el-tab-pane :label="t('nav.topology')" name="live">
            <el-row :gutter="20">
              <el-col :span="18">
                <el-card class="selector-card">
                  <el-row :gutter="20" align="middle">
                    <el-col :span="6">
                      <el-select v-model="selectedRegion" :placeholder="t('common.region')" @change="onRegionChange">
                        <el-option v-for="region in regions" :key="region.id" :label="locale === 'zh' ? region.name_zh : region.name_en" :value="region.id" />
                      </el-select>
                    </el-col>
                    <el-col :span="8">
                      <el-select v-model="selectedVpc" :placeholder="t('topology.selectVpc')" :disabled="!vpcs.length || vpcLoading" :loading="vpcLoading" @change="onVpcChange">
                        <el-option v-for="vpc in vpcs" :key="vpc.id" :label="`${vpc.name || vpc.id} (${vpc.cidr})`" :value="vpc.id" />
                      </el-select>
                    </el-col>
                    <el-col :span="4">
                      <el-button type="primary" :loading="loading" :disabled="!selectedVpc" @click="loadTopology">
                        <el-icon><Refresh /></el-icon> {{ t('common.loading').replace('...', '') }}
                      </el-button>
                    </el-col>
                    <el-col :span="6">
                      <el-radio-group v-model="viewMode">
                        <el-radio-button value="diagram">{{ locale === 'zh' ? '架构图' : 'Diagram' }}</el-radio-button>
                        <el-radio-button value="flow">{{ locale === 'zh' ? '交互图' : 'Flow' }}</el-radio-button>
                      </el-radio-group>
                    </el-col>
                  </el-row>
                </el-card>

                <el-card v-if="topology || diagramUrl" class="topology-card">
                  <template #header>
                    <div class="card-header">
                      <span>{{ t('topology.title') }}</span>
                      <el-button :disabled="!topology" @click="showExportDialog = true">
                        <el-icon><Download /></el-icon> {{ t('common.export') }}
                      </el-button>
                    </div>
                  </template>
                  <div v-if="viewMode === 'diagram'" class="diagram-view">
                    <img v-if="diagramUrl" :src="diagramUrl" alt="VPC Topology" class="diagram-image" />
                    <el-empty v-else :description="t('topology.selectVpc')" />
                  </div>
                  <div v-else class="flow-view">
                    <TopologyFlow 
                      v-if="topology" 
                      :topology="topology" 
                      :region="selectedRegion"
                      @start-investigation="handleStartInvestigation"
                    />
                    <el-empty v-else :description="t('topology.selectVpc')" />
                  </div>
                </el-card>

                <el-card v-if="topology" class="stats-card">
                  <template #header>{{ locale === 'zh' ? '资源统计' : 'Resource Stats' }}</template>
                  <el-row :gutter="20">
                    <el-col :span="4" v-for="(count, type) in resourceStats" :key="type">
                      <el-statistic :title="getTypeLabel(type)" :value="count" />
                    </el-col>
                  </el-row>
                </el-card>
              </el-col>
              
              <el-col :span="6">
                <AlarmPanel :region="selectedRegion" />
              </el-col>
            </el-row>
          </el-tab-pane>
          
          <!-- 工作空间 -->
          <el-tab-pane :label="t('nav.workspace')" name="workspace">
            <WorkspaceManager @view-snapshot="viewSnapshotTopology" />
          </el-tab-pane>
          
          <!-- 告警管理 -->
          <el-tab-pane :label="t('nav.alarms')" name="alarms">
            <AlarmManager @start-investigation="handleStartInvestigation" />
          </el-tab-pane>
          
          <!-- 案例管理 -->
          <el-tab-pane :label="t('nav.cases')" name="cases">
            <CaseManager />
          </el-tab-pane>
          
          <!-- 事件调查 -->
          <el-tab-pane :label="t('nav.investigation')" name="investigation">
            <InvestigationPanel :initial-context="investigationContext" />
          </el-tab-pane>
          
          <!-- 健康通知 -->
          <el-tab-pane :label="t('nav.health')" name="health">
            <HealthPanel />
          </el-tab-pane>
          
          <!-- 账单分析 -->
          <el-tab-pane :label="t('nav.billing')" name="billing">
            <BillingAnalyzer />
          </el-tab-pane>
          
          <!-- 系统配置 -->
          <el-tab-pane :label="t('nav.config')" name="config">
            <SystemConfig />
          </el-tab-pane>
        </el-tabs>
      </el-main>
    </el-container>
    
    <!-- 导出对话框 -->
    <ExportDialog 
      :show="showExportDialog"
      mode="live"
      :vpc-id="selectedVpc"
      :region="selectedRegion"
      @close="showExportDialog = false"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { getRegions, getVpcs, getTopology, getDiagramUrl } from './api/topology'
import { verifyToken, getCurrentUser, logout } from './auth/auth'
import Login from './components/Login.vue'
import TopologyFlow from './components/TopologyFlow.vue'
import WorkspaceManager from './components/WorkspaceManager.vue'
import ExportDialog from './components/ExportDialog.vue'
import AlarmPanel from './components/AlarmPanel.vue'
import AlarmManager from './components/AlarmManager.vue'
import CaseManager from './components/CaseManager.vue'
import InvestigationPanel from './components/InvestigationPanel.vue'
import BillingAnalyzer from './components/BillingAnalyzer.vue'
import HealthPanel from './components/HealthPanel.vue'
import SystemConfig from './components/SystemConfig.vue'
import OpsDashboard from './components/OpsDashboard.vue'

const { t, locale } = useI18n()

const isLoggedIn = ref(false)
const currentUser = ref('')
const activeTab = ref('dashboard')
const regions = ref([])
const vpcs = ref([])
const selectedRegion = ref('us-east-1')
const selectedVpc = ref('')
const topology = ref(null)
const diagramUrl = ref('')
const loading = ref(false)
const vpcLoading = ref(false)
const viewMode = ref('diagram')
const showExportDialog = ref(false)
const investigationContext = ref(null)

const typeLabelsZh = {
  vpc: 'VPC', subnet: '子网', igw: 'Internet Gateway', nat: 'NAT Gateway',
  ec2: 'EC2 实例', route_table: '路由表', security_group: '安全组',
  vpc_endpoint: 'VPC Endpoint', vpc_peering: 'VPC Peering',
  alb: 'ALB', nlb: 'NLB', clb: 'CLB', tgw_attachment: 'Transit Gateway', nacl: 'Network ACL',
  rds: 'RDS', aurora: 'Aurora', redis: 'Redis', memcached: 'Memcached',
  ecs: 'ECS', eks: 'EKS', lambda: 'Lambda'
}

const typeLabelsEn = {
  vpc: 'VPC', subnet: 'Subnet', igw: 'Internet Gateway', nat: 'NAT Gateway',
  ec2: 'EC2 Instance', route_table: 'Route Table', security_group: 'Security Group',
  vpc_endpoint: 'VPC Endpoint', vpc_peering: 'VPC Peering',
  alb: 'ALB', nlb: 'NLB', clb: 'CLB', tgw_attachment: 'Transit Gateway', nacl: 'Network ACL',
  rds: 'RDS', aurora: 'Aurora', redis: 'Redis', memcached: 'Memcached',
  ecs: 'ECS', eks: 'EKS', lambda: 'Lambda'
}

function getTypeLabel(type) {
  const labels = locale.value === 'zh' ? typeLabelsZh : typeLabelsEn
  return labels[type] || type
}

function changeLocale(lang) {
  locale.value = lang
  localStorage.setItem('locale', lang)
  ElMessage.success(lang === 'zh' ? '已切换到中文' : 'Switched to English')
}

const resourceStats = computed(() => {
  if (!topology.value) return {}
  const stats = {}
  for (const node of topology.value.nodes) {
    stats[node.type] = (stats[node.type] || 0) + 1
  }
  return stats
})

async function checkAuth() {
  const authenticated = await verifyToken()
  if (authenticated) {
    isLoggedIn.value = true
    currentUser.value = getCurrentUser() || '用户'
    initApp()
  }
}

function onLoginSuccess(username) {
  isLoggedIn.value = true
  currentUser.value = username
  initApp()
}

async function handleLogout() {
  await logout()
  isLoggedIn.value = false
  currentUser.value = ''
  ElMessage.success('已退出登录')
}

function initApp() {
  loadRegions()
  onRegionChange()
}

async function loadRegions() {
  try { regions.value = await getRegions() } catch (e) { console.error(e) }
}

async function onRegionChange() {
  selectedVpc.value = ''
  topology.value = null
  diagramUrl.value = ''
  vpcs.value = []
  vpcLoading.value = true
  try {
    vpcs.value = await getVpcs(selectedRegion.value)
  } catch (e) {
    console.error('Failed to load VPCs:', e)
    ElMessage.error(locale.value === 'zh' ? '加载 VPC 列表失败' : 'Failed to load VPC list')
  } finally {
    vpcLoading.value = false
  }
}

function onVpcChange() {
  topology.value = null
  diagramUrl.value = ''
}

async function loadTopology() {
  if (!selectedVpc.value) return
  loading.value = true
  try {
    topology.value = await getTopology(selectedVpc.value, selectedRegion.value)
    diagramUrl.value = getDiagramUrl(selectedVpc.value, selectedRegion.value) + '&t=' + Date.now()
  } catch (e) { console.error(e) }
  finally { loading.value = false }
}

function viewSnapshotTopology(snapshot) {
  topology.value = snapshot.topology
  diagramUrl.value = ''
  viewMode.value = 'flow'
  activeTab.value = 'live'
}

function handleStartInvestigation(context) {
  investigationContext.value = { ...context, timestamp: Date.now() }
  activeTab.value = 'investigation'
}

function handleDashboardNavigate(tab, params) {
  // Navigate to the specified tab
  activeTab.value = tab
  // If params contain context for investigation, set it
  if (tab === 'investigation' && params) {
    investigationContext.value = { ...params, timestamp: Date.now() }
  }
}

function handleIssueClick(issue) {
  // Handle issue click - navigate to investigation with issue context
  investigationContext.value = {
    type: issue.type,
    issueId: issue.id,
    title: issue.title,
    description: issue.description,
    resourceId: issue.resource_id,
    timestamp: Date.now()
  }
  activeTab.value = 'investigation'
}

onMounted(() => { checkAuth() })
</script>

<style>
.app-container { min-height: 100vh; background: #f5f7fa; }
.header { background: #409eff; color: white; display: flex; align-items: center; justify-content: space-between; }
.header h1 { margin: 0; font-size: 20px; }
.user-info { display: flex; align-items: center; }
.lang-switch { color: white; cursor: pointer; display: flex; align-items: center; gap: 4px; }
.selector-card { margin-bottom: 20px; }
.topology-card { margin-bottom: 20px; min-height: 500px; }
.card-header { display: flex; justify-content: space-between; align-items: center; }
.diagram-view { text-align: center; padding: 20px; }
.diagram-image { max-width: 100%; height: auto; }
.flow-view { height: 600px; }
.stats-card .el-statistic { text-align: center; }
</style>
