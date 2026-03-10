<template>
  <div class="ops-dashboard">
    <!-- 页面标题和刷新控制 -->
    <div class="dashboard-header">
      <div class="header-title">
        <h1>{{ t('dashboard.title') }}</h1>
        <span class="subtitle">{{ t('dashboard.overview') }}</span>
      </div>
      
      <RefreshControl
        :loading="loading"
        :last-updated="lastUpdated"
        :auto-refresh="autoRefresh"
        :refresh-interval="refreshInterval"
        @refresh="handleManualRefresh"
        @auto-refresh-change="handleAutoRefreshChange"
        @interval-change="handleIntervalChange"
      />
    </div>
    
    <!-- 全局错误提示 -->
    <el-alert
      v-if="globalError"
      :title="t('dashboard.errors.loadFailed')"
      :description="globalError"
      type="error"
      show-icon
      closable
      class="global-error"
      @close="globalError = null"
    />
    
    <!-- 新问题提示 -->
    <el-alert
      v-if="newIssueIds.length > 0"
      :title="t('dashboard.tips.newIssueAlert')"
      :description="`${newIssueIds.length} ${t('dashboard.correlation.issues')}`"
      type="warning"
      show-icon
      closable
      class="new-issues-alert"
      @close="clearNewIssueIds"
    />
    
    <!-- 摘要卡片区域 -->
    <div class="summary-section">
      <el-row :gutter="16">
        <el-col 
          v-for="card in summaryCards" 
          :key="card.type"
          :xs="24" 
          :sm="12" 
          :md="6"
        >
          <SummaryCard
            :type="card.type"
            :title="card.title"
            :main-value="card.main_value"
            :sub-info="card.sub_info"
            :error="card.error"
            :error-message="card.error_message"
            @click="handleCardClick"
          />
        </el-col>
      </el-row>
    </div>
    
    <!-- 问题列表区域 -->
    <div class="issues-section">
      <IssueList
        :issues="issues"
        :correlations="correlations"
        :loading="issuesLoading"
        :new-issue-ids="newIssueIds"
        @filter-change="handleFilterChange"
        @issue-click="handleIssueClick"
        @status-change="handleStatusChange"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import SummaryCard from './SummaryCard.vue'
import IssueList from './IssueList.vue'
import RefreshControl from './RefreshControl.vue'
import { 
  getDashboardOverview, 
  getCorrelations, 
  updateIssueStatus 
} from '@/api/dashboard'

const { t, locale } = useI18n()

// Props 定义
const props = defineProps({
  /**
   * AWS 区域
   */
  region: {
    type: String,
    default: 'cn-north-1'
  }
})

// Events 定义
const emit = defineEmits(['navigate', 'issue-click'])

// 响应式状态
const loading = ref(false)
const issuesLoading = ref(false)
const globalError = ref(null)
const lastUpdated = ref(null)

// 自动刷新状态
const autoRefresh = ref(false)
const refreshInterval = ref(60)
let refreshTimer = null

// 数据状态
const summaryCards = ref([
  { type: 'alarms', title: t('dashboard.summaryCards.alarms'), main_value: 0, sub_info: '', error: false },
  { type: 'health_events', title: t('dashboard.summaryCards.healthEvents'), main_value: 0, sub_info: '', error: false },
  { type: 'cases', title: t('dashboard.summaryCards.cases'), main_value: 0, sub_info: '', error: false },
  { type: 'billing', title: t('dashboard.summaryCards.costAnomalies'), main_value: 0, sub_info: '', error: false }
])
const issues = ref([])
const correlations = ref([])

// 新问题追踪
const previousIssueIds = ref(new Set())
const newIssueIds = ref([])

// 当前语言
const currentLang = computed(() => locale.value === 'zh-CN' ? 'zh' : 'en')

/**
 * 获取驾驶舱概览数据
 */
async function fetchDashboardData() {
  loading.value = true
  issuesLoading.value = true
  globalError.value = null
  
  try {
    const data = await getDashboardOverview(props.region, currentLang.value)
    
    // 更新摘要卡片
    if (data.summary_cards && Array.isArray(data.summary_cards)) {
      summaryCards.value = data.summary_cards.map(card => ({
        type: card.type,
        title: getSummaryCardTitle(card.type),
        main_value: card.main_value || 0,
        sub_info: card.sub_info || '',
        error: !!card.error,
        error_message: card.error || ''
      }))
    }
    
    // 更新问题列表
    if (data.issues && Array.isArray(data.issues)) {
      // 识别新问题
      identifyNewIssues(data.issues)
      issues.value = data.issues
    }
    
    // 更新关联分析
    if (data.correlations && Array.isArray(data.correlations)) {
      correlations.value = data.correlations
    }
    
    // 更新最后刷新时间
    lastUpdated.value = new Date()
    
  } catch (error) {
    console.error('Failed to fetch dashboard data:', error)
    globalError.value = error.message || t('dashboard.errors.loadFailed')
    
    // 尝试单独获取关联数据
    await fetchCorrelationsOnly()
  } finally {
    loading.value = false
    issuesLoading.value = false
  }
}

/**
 * 单独获取关联分析数据
 */
async function fetchCorrelationsOnly() {
  try {
    const data = await getCorrelations(props.region, currentLang.value)
    if (data.correlations && Array.isArray(data.correlations)) {
      correlations.value = data.correlations
    }
  } catch (error) {
    console.error('Failed to fetch correlations:', error)
    // 关联分析失败时回退到普通列表模式
    correlations.value = []
  }
}

/**
 * 识别新问题
 * @param {Array} currentIssues - 当前问题列表
 */
function identifyNewIssues(currentIssues) {
  if (previousIssueIds.value.size === 0) {
    // 首次加载，记录所有问题 ID
    previousIssueIds.value = new Set(currentIssues.map(issue => issue.id))
    newIssueIds.value = []
    return
  }
  
  // 找出新出现的问题
  const newIds = []
  currentIssues.forEach(issue => {
    if (!previousIssueIds.value.has(issue.id)) {
      newIds.push(issue.id)
    }
  })
  
  // 更新新问题列表
  newIssueIds.value = newIds
  
  // 更新已知问题 ID 集合
  previousIssueIds.value = new Set(currentIssues.map(issue => issue.id))
  
  // 如果有新问题，显示提示
  if (newIds.length > 0) {
    ElMessage({
      message: `${t('dashboard.tips.newIssueAlert')}: ${newIds.length} ${t('dashboard.correlation.issues')}`,
      type: 'warning',
      duration: 5000
    })
  }
}

/**
 * 清除新问题标识
 */
function clearNewIssueIds() {
  newIssueIds.value = []
}

/**
 * 获取摘要卡片标题
 * @param {string} type - 卡片类型
 */
function getSummaryCardTitle(type) {
  const titleMap = {
    alarms: t('dashboard.summaryCards.alarms'),
    health_events: t('dashboard.summaryCards.healthEvents'),
    cases: t('dashboard.summaryCards.cases'),
    billing: t('dashboard.summaryCards.costAnomalies')
  }
  return titleMap[type] || type
}

/**
 * 处理手动刷新
 */
async function handleManualRefresh() {
  await fetchDashboardData()
}

/**
 * 处理自动刷新开关变更
 * @param {boolean} enabled - 是否启用
 */
function handleAutoRefreshChange(enabled) {
  autoRefresh.value = enabled
  
  if (enabled) {
    startAutoRefresh()
    ElMessage({
      message: t('dashboard.tips.autoRefreshEnabled'),
      type: 'success',
      duration: 2000
    })
  } else {
    stopAutoRefresh()
    ElMessage({
      message: t('dashboard.tips.autoRefreshDisabled'),
      type: 'info',
      duration: 2000
    })
  }
}

/**
 * 处理刷新间隔变更
 * @param {number} interval - 刷新间隔（秒）
 */
function handleIntervalChange(interval) {
  refreshInterval.value = interval
  
  // 如果自动刷新已启用，重新启动定时器
  if (autoRefresh.value) {
    stopAutoRefresh()
    startAutoRefresh()
  }
}

/**
 * 启动自动刷新
 */
function startAutoRefresh() {
  stopAutoRefresh() // 先清除已有定时器
  
  refreshTimer = setInterval(() => {
    fetchDashboardData()
  }, refreshInterval.value * 1000)
}

/**
 * 停止自动刷新
 */
function stopAutoRefresh() {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

/**
 * 处理摘要卡片点击
 * @param {string} type - 卡片类型
 */
function handleCardClick(type) {
  // 发出导航事件，由父组件处理导航
  const tabMap = {
    alarms: 'alarms',
    health_events: 'health',
    cases: 'cases',
    billing: 'billing'
  }
  
  const tab = tabMap[type]
  if (tab) {
    emit('navigate', tab)
  }
}

/**
 * 处理筛选变更
 * @param {Object} filters - 筛选条件
 */
function handleFilterChange(filters) {
  // 筛选在 IssueList 组件内部处理
  // 这里可以用于记录筛选状态或其他逻辑
  console.log('Filter changed:', filters)
}

/**
 * 处理问题点击
 * @param {Object} issue - 问题对象
 */
function handleIssueClick(issue) {
  // 发出问题点击事件，由父组件处理
  emit('issue-click', issue)
  
  // 根据问题类型发出导航事件
  const tabMap = {
    alarm: 'alarms',
    health_event: 'health',
    case: 'cases',
    cost_anomaly: 'billing'
  }
  
  const tab = tabMap[issue.type]
  if (tab) {
    emit('navigate', tab, { issueId: issue.id })
  }
}

/**
 * 处理状态变更
 * @param {Object} changeData - 状态变更数据
 */
async function handleStatusChange(changeData) {
  const { issueId, newStatus } = changeData
  
  try {
    await updateIssueStatus(
      issueId, 
      newStatus, 
      'current_user', // TODO: 从用户上下文获取
      null,
      props.region
    )
    
    // 更新本地状态
    const issueIndex = issues.value.findIndex(i => i.id === issueId)
    if (issueIndex !== -1) {
      issues.value[issueIndex].status = newStatus
    }
    
    // 更新关联组中的问题状态
    correlations.value.forEach(group => {
      const groupIssueIndex = group.issues.findIndex(i => i.id === issueId)
      if (groupIssueIndex !== -1) {
        group.issues[groupIssueIndex].status = newStatus
      }
    })
    
    ElMessage({
      message: t('dashboard.stateManagement.statusChangeSuccess'),
      type: 'success',
      duration: 2000
    })
  } catch (error) {
    console.error('Failed to update issue status:', error)
    ElMessage({
      message: t('dashboard.stateManagement.statusChangeFailed'),
      type: 'error',
      duration: 3000
    })
  }
}

// 监听区域变化，重新加载数据
watch(() => props.region, () => {
  fetchDashboardData()
})

// 监听语言变化，重新加载数据
watch(currentLang, () => {
  fetchDashboardData()
})

// 组件挂载时加载数据
onMounted(() => {
  fetchDashboardData()
})

// 组件卸载时清理定时器
onUnmounted(() => {
  stopAutoRefresh()
})
</script>

<style scoped>
.ops-dashboard {
  padding: 20px;
  max-width: 1600px;
  margin: 0 auto;
}

/* 页面头部 */
.dashboard-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
  flex-wrap: wrap;
  gap: 16px;
}

.header-title h1 {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.header-title .subtitle {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
  display: block;
}

/* 全局错误提示 */
.global-error {
  margin-bottom: 16px;
}

/* 新问题提示 */
.new-issues-alert {
  margin-bottom: 16px;
}

/* 摘要卡片区域 */
.summary-section {
  margin-bottom: 24px;
}

.summary-section .el-col {
  margin-bottom: 16px;
}

/* 问题列表区域 */
.issues-section {
  background-color: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.05);
}

/* 响应式调整 */
@media (max-width: 768px) {
  .ops-dashboard {
    padding: 12px;
  }
  
  .dashboard-header {
    flex-direction: column;
    align-items: stretch;
  }
  
  .header-title h1 {
    font-size: 20px;
  }
  
  .issues-section {
    padding: 12px;
  }
}

/* 暗色模式支持 */
@media (prefers-color-scheme: dark) {
  .header-title h1 {
    color: #e5eaf3;
  }
  
  .header-title .subtitle {
    color: #a3a6ad;
  }
  
  .issues-section {
    background-color: #1d1e1f;
  }
}
</style>
