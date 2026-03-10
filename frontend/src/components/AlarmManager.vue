<template>
  <div class="alarm-manager">
    <!-- 顶部控制栏 -->
    <el-card class="control-card">
      <el-row :gutter="20" align="middle">
        <el-col :span="5">
          <el-select v-model="selectedRegion" :placeholder="t('common.region')" @change="onRegionChange">
            <el-option v-for="region in regions" :key="region.id" :label="locale === 'zh' ? region.name_zh : region.name_en" :value="region.id" />
          </el-select>
        </el-col>
        <el-col :span="5">
          <el-select v-model="stateFilter" :placeholder="t('common.status')" clearable @change="loadAlarms">
            <el-option :label="t('common.all')" value="" />
            <el-option :label="'🔴 ' + t('alarm.alarming')" value="ALARM" />
            <el-option :label="'🟢 ' + t('alarm.ok')" value="OK" />
            <el-option :label="'🟡 ' + t('alarm.insufficientData')" value="INSUFFICIENT_DATA" />
          </el-select>
        </el-col>
        <el-col :span="5">
          <el-input v-model="searchText" :placeholder="t('common.search')" clearable>
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-col>
        <el-col :span="4">
          <el-button type="primary" :loading="loading" @click="loadAlarms">
            <el-icon><Refresh /></el-icon> {{ t('common.refresh') }}
          </el-button>
        </el-col>
        <el-col :span="5">
          <div class="auto-analyze-switch">
            <el-switch 
              v-model="autoAnalyzeEnabled" 
              :loading="switchLoading"
              :active-text="t('alarm.autoAnalyze')" 
              @change="toggleAutoAnalyze"
            />
            <el-button 
              v-if="autoAnalyzeEnabled" 
              size="small" 
              type="info" 
              @click="showConfigDialog = true"
            >
              {{ t('config.title') }}
            </el-button>
          </div>
        </el-col>
      </el-row>
    </el-card>
    
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card total">
          <div class="stat-value">{{ summary.total || 0 }}</div>
          <div class="stat-label">{{ t('alarm.summary') }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card alarm">
          <div class="stat-value">{{ summary.ALARM || 0 }}</div>
          <div class="stat-label">🔴 {{ t('alarm.alarming') }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card ok">
          <div class="stat-value">{{ summary.OK || 0 }}</div>
          <div class="stat-label">🟢 {{ t('alarm.ok') }}</div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card insufficient">
          <div class="stat-value">{{ summary.INSUFFICIENT_DATA || 0 }}</div>
          <div class="stat-label">🟡 {{ t('alarm.insufficientData') }}</div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 告警列表 -->
    <el-card class="alarm-table-card">
      <template #header>
        <div class="card-header">
          <span>{{ t('alarm.list') }}</span>
          <span class="update-time" v-if="lastUpdate">{{ t('common.time') }}: {{ lastUpdate }}</span>
        </div>
      </template>
      
      <el-table :data="filteredAlarms" v-loading="loading" stripe>
        <el-table-column :label="t('common.status')" width="80">
          <template #default="{ row }">
            <span :class="['state-badge', row.state.toLowerCase()]">
              {{ stateIcons[row.state] }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="name" :label="t('common.name')" min-width="200">
          <template #default="{ row }">
            <div class="alarm-name">{{ row.name }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="namespace" :label="t('case.service')" width="180">
          <template #default="{ row }">
            <el-tag size="small">{{ row.namespace || 'Composite' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="metric_name" :label="t('common.type')" width="150" />
        <el-table-column :label="t('common.details')" width="120">
          <template #default="{ row }">
            <span v-if="row.threshold">{{ row.comparison }} {{ row.threshold }}</span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column :label="t('common.time')" width="180">
          <template #default="{ row }">
            {{ formatDate(row.updated_at) }}
          </template>
        </el-table-column>
        <el-table-column :label="t('common.actions')" width="150">
          <template #default="{ row }">
            <el-button size="small" @click="showDetail(row)">{{ t('common.details') }}</el-button>
            <el-button size="small" type="warning" @click="analyzeAlarmNow(row)" :loading="row._analyzing">
              {{ t('alarm.analyze') }}
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
    
    <!-- 详情对话框 -->
    <el-dialog v-model="showDetailDialog" :title="t('common.details')" width="600">
      <div v-if="selectedAlarm" class="alarm-detail">
        <div class="detail-row">
          <label>{{ t('common.name') }}</label>
          <span>{{ selectedAlarm.name }}</span>
        </div>
        <div class="detail-row">
          <label>{{ t('common.status') }}</label>
          <span :class="['state-text', selectedAlarm.state.toLowerCase()]">
            {{ stateIcons[selectedAlarm.state] }} {{ stateLabels[selectedAlarm.state] }}
          </span>
        </div>
        <div class="detail-row">
          <label>ARN</label>
          <span class="mono">{{ selectedAlarm.arn }}</span>
        </div>
        <div class="detail-row" v-if="selectedAlarm.namespace">
          <label>Namespace</label>
          <span>{{ selectedAlarm.namespace }}</span>
        </div>
        <div class="detail-row" v-if="selectedAlarm.metric_name">
          <label>Metric</label>
          <span>{{ selectedAlarm.metric_name }}</span>
        </div>
        <div class="detail-row" v-if="selectedAlarm.threshold">
          <label>Threshold</label>
          <span>{{ selectedAlarm.comparison }} {{ selectedAlarm.threshold }}</span>
        </div>
        <div class="detail-row" v-if="selectedAlarm.period">
          <label>Period</label>
          <span>{{ selectedAlarm.period }}s × {{ selectedAlarm.evaluation_periods }}</span>
        </div>
        <div class="detail-row" v-if="Object.keys(selectedAlarm.dimensions || {}).length">
          <label>Dimensions</label>
          <div class="dimensions">
            <el-tag v-for="(v, k) in selectedAlarm.dimensions" :key="k" size="small" style="margin: 2px">
              {{ k }}: {{ v }}
            </el-tag>
          </div>
        </div>
        <div class="detail-row">
          <label>{{ t('common.description') }}</label>
          <span class="reason">{{ selectedAlarm.state_reason || '-' }}</span>
        </div>
      </div>
    </el-dialog>
    
    <!-- 自动分析配置对话框 -->
    <el-dialog v-model="showConfigDialog" :title="t('alarm.autoAnalyze')" width="500">
      <el-form label-width="100px">
        <el-form-item :label="t('alarm.snsNotify')">
          <el-select v-model="snsTopicArn" :placeholder="t('case.selectTopic')" style="width: 100%" :loading="loadingTopics">
            <el-option v-for="topic in snsTopics" :key="topic.arn" :label="topic.name" :value="topic.arn" />
          </el-select>
        </el-form-item>
        <el-form-item :label="t('alarm.monitorStatus')">
          <el-tag :type="monitorStatus.running ? 'success' : 'info'">
            {{ monitorStatus.running ? t('alarm.running') : t('alarm.stopped') }}
          </el-tag>
          <span v-if="monitorStatus.running" class="status-info">
            {{ monitorStatus.analysis_count }}
          </span>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showConfigDialog = false">{{ t('common.close') }}</el-button>
        <el-button type="primary" @click="applyConfig">{{ t('common.save') }}</el-button>
      </template>
    </el-dialog>
    
    <!-- 分析结果对话框 -->
    <el-dialog v-model="showAnalysisDialog" :title="t('alarm.analysisResult')" width="700">
      <div v-if="currentAnalysis" class="analysis-result">
        <div class="analysis-header">
          <span class="alarm-name">{{ currentAnalysis.alarm_name }}</span>
          <el-tag :type="currentAnalysis.success ? 'success' : 'danger'" size="small">
            {{ currentAnalysis.success ? t('common.success') : t('common.failed') }}
          </el-tag>
        </div>
        <div class="analysis-content">
          <pre>{{ currentAnalysis.analysis }}</pre>
        </div>
        <div class="analysis-footer">
          <el-tag v-if="currentAnalysis.sns_sent" type="success" size="small" style="margin-right: 10px">
            SNS ✓
          </el-tag>
          <el-button type="primary" @click="goToInvestigation">
            <el-icon><Search /></el-icon> {{ t('topology.investigate') }}
          </el-button>
        </div>
      </div>
    </el-dialog>
    
    <!-- 分析历史抽屉 -->
    <el-drawer v-model="showHistoryDrawer" :title="t('alarm.analysisResult')" size="500px">
      <div v-if="analysisHistory.length === 0" class="empty-history">
        {{ t('common.noData') }}
      </div>
      <div v-for="item in analysisHistory" :key="item.timestamp" class="history-item">
        <div class="history-header">
          <span class="history-name">{{ item.alarm_name }}</span>
          <span class="history-time">{{ item.timestamp }}</span>
        </div>
        <div class="history-content">{{ item.analysis?.substring(0, 200) }}...</div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { 
  listAlarms, getMonitorStatus, startMonitor, stopMonitor, 
  analyzeAlarm, getAnalysisHistory, listSnsTopics 
} from '../api/alarm'
import { getRegions } from '../api/topology'

const { t, locale } = useI18n()

const regions = ref([])
const selectedRegion = ref('us-east-1')
const stateFilter = ref('')
const searchText = ref('')
const loading = ref(false)
const alarms = ref([])
const summary = ref({})
const lastUpdate = ref('')
const showDetailDialog = ref(false)
const selectedAlarm = ref(null)

// 自动分析相关
const autoAnalyzeEnabled = ref(false)
const switchLoading = ref(false)
const showConfigDialog = ref(false)
const snsTopicArn = ref('')
const snsTopics = ref([])
const loadingTopics = ref(false)
const monitorStatus = ref({})
const showAnalysisDialog = ref(false)
const currentAnalysis = ref(null)
const showHistoryDrawer = ref(false)
const analysisHistory = ref([])

const emit = defineEmits(['start-investigation'])

let refreshTimer = null

const stateIcons = { ALARM: '🔴', OK: '🟢', INSUFFICIENT_DATA: '🟡' }
const stateLabelsZh = { ALARM: '告警中', OK: '正常', INSUFFICIENT_DATA: '数据不足' }
const stateLabelsEn = { ALARM: 'Alarming', OK: 'OK', INSUFFICIENT_DATA: 'Insufficient Data' }
const stateLabels = computed(() => locale.value === 'zh' ? stateLabelsZh : stateLabelsEn)

const filteredAlarms = computed(() => {
  let result = alarms.value
  if (searchText.value) {
    const search = searchText.value.toLowerCase()
    result = result.filter(a => a.name.toLowerCase().includes(search))
  }
  return result
})

async function loadAlarms() {
  loading.value = true
  try {
    const data = await listAlarms(selectedRegion.value, stateFilter.value || null)
    alarms.value = data.alarms
    summary.value = { ...data.summary, total: data.total }
    lastUpdate.value = new Date().toLocaleTimeString('zh-CN')
  } catch (e) {
    console.error('加载告警失败', e)
  } finally {
    loading.value = false
  }
}

async function loadRegions() {
  try {
    regions.value = await getRegions()
  } catch (e) {
    console.error('加载区域列表失败', e)
  }
}

async function onRegionChange() {
  // 重新加载告警和监控状态
  await loadAlarms()
  await loadMonitorStatus()
}

function showDetail(alarm) {
  selectedAlarm.value = alarm
  showDetailDialog.value = true
}

function formatDate(dateStr) {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

// 自动分析功能
async function toggleAutoAnalyze(enabled) {
  switchLoading.value = true
  try {
    if (enabled) {
      // 先加载 SNS 主题
      await loadSnsTopics()
      // 启动监控
      await startMonitor(selectedRegion.value, snsTopicArn.value)
      ElMessage.success('自动分析已启动')
    } else {
      await stopMonitor(selectedRegion.value)
      ElMessage.info('自动分析已停止')
    }
    await loadMonitorStatus()
  } catch (e) {
    ElMessage.error('操作失败: ' + e.message)
    autoAnalyzeEnabled.value = !enabled
  } finally {
    switchLoading.value = false
  }
}

async function loadSnsTopics() {
  loadingTopics.value = true
  try {
    snsTopics.value = await listSnsTopics(selectedRegion.value)
  } catch (e) {
    console.error('加载 SNS 主题失败', e)
  } finally {
    loadingTopics.value = false
  }
}

async function loadMonitorStatus() {
  try {
    monitorStatus.value = await getMonitorStatus(selectedRegion.value)
    autoAnalyzeEnabled.value = monitorStatus.value.running
    if (monitorStatus.value.sns_topic_arn) {
      snsTopicArn.value = monitorStatus.value.sns_topic_arn
    }
  } catch (e) {
    console.error('加载监控状态失败', e)
  }
}

async function applyConfig() {
  if (autoAnalyzeEnabled.value) {
    // 重启监控以应用新配置
    await stopMonitor(selectedRegion.value)
    await startMonitor(selectedRegion.value, snsTopicArn.value)
    ElMessage.success('配置已应用')
  }
  showConfigDialog.value = false
}

async function analyzeAlarmNow(alarm) {
  alarm._analyzing = true
  try {
    const result = await analyzeAlarm(selectedRegion.value, alarm, snsTopicArn.value)
    currentAnalysis.value = result
    showAnalysisDialog.value = true
    
    if (result.success) {
      ElMessage.success('分析完成')
    } else {
      ElMessage.warning('分析失败')
    }
  } catch (e) {
    ElMessage.error('分析失败: ' + e.message)
  } finally {
    alarm._analyzing = false
  }
}

async function loadAnalysisHistory() {
  try {
    analysisHistory.value = await getAnalysisHistory(selectedRegion.value)
    showHistoryDrawer.value = true
  } catch (e) {
    console.error('加载分析历史失败', e)
  }
}

function goToInvestigation() {
  if (!currentAnalysis.value) return
  
  const context = `我需要深入调查以下告警问题：

告警名称: ${currentAnalysis.value.alarm_name}
区域: ${selectedRegion.value}

AI 分析结果:
${currentAnalysis.value.analysis}

请帮我进一步调查这个问题，找出根本原因并提供解决方案。`
  
  showAnalysisDialog.value = false
  emit('start-investigation', {
    region: selectedRegion.value,
    message: context
  })
}

// 自动刷新
function startAutoRefresh() {
  if (refreshTimer) clearInterval(refreshTimer)
  refreshTimer = setInterval(() => {
    if (autoRefresh.value) loadAlarms()
  }, 30000)
}

onMounted(() => {
  loadRegions()
  loadAlarms()
  loadMonitorStatus()
  startAutoRefresh()
})

onUnmounted(() => {
  if (refreshTimer) clearInterval(refreshTimer)
})
</script>

<style scoped>
.alarm-manager {
  padding: 0;
}

.control-card {
  margin-bottom: 20px;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
  padding: 10px;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
}

.stat-card.total .stat-value { color: #409eff; }
.stat-card.alarm .stat-value { color: #f56c6c; }
.stat-card.ok .stat-value { color: #67c23a; }
.stat-card.insufficient .stat-value { color: #e6a23c; }

.stat-label {
  font-size: 13px;
  color: #666;
  margin-top: 5px;
}

.alarm-table-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.update-time {
  font-size: 12px;
  color: #909399;
}

.state-badge {
  font-size: 18px;
}

.alarm-name {
  font-weight: 500;
}

.alarm-detail {
  padding: 10px;
}

.detail-row {
  display: flex;
  padding: 10px 0;
  border-bottom: 1px solid #f0f0f0;
}

.detail-row label {
  width: 100px;
  color: #666;
  flex-shrink: 0;
}

.detail-row span {
  flex: 1;
  word-break: break-all;
}

.mono {
  font-family: monospace;
  font-size: 12px;
}

.state-text.alarm { color: #f56c6c; }
.state-text.ok { color: #67c23a; }
.state-text.insufficient_data { color: #e6a23c; }

.reason {
  font-size: 13px;
  line-height: 1.5;
}

.dimensions {
  display: flex;
  flex-wrap: wrap;
}

/* 自动分析相关样式 */
.auto-analyze-switch {
  display: flex;
  align-items: center;
  gap: 10px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 5px;
}

.status-info {
  margin-left: 10px;
  font-size: 12px;
  color: #909399;
}

.analysis-result {
  padding: 10px;
}

.analysis-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.analysis-header .alarm-name {
  font-weight: 600;
  font-size: 16px;
}

.analysis-content {
  background: #f5f7fa;
  border-radius: 8px;
  padding: 15px;
  max-height: 400px;
  overflow-y: auto;
}

.analysis-content pre {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  margin: 0;
  line-height: 1.6;
}

.analysis-footer {
  margin-top: 15px;
  text-align: right;
}

.empty-history {
  text-align: center;
  padding: 40px;
  color: #909399;
}

.history-item {
  padding: 15px;
  border-bottom: 1px solid #eee;
}

.history-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}

.history-name {
  font-weight: 600;
}

.history-time {
  font-size: 12px;
  color: #909399;
}

.history-content {
  font-size: 13px;
  color: #666;
  line-height: 1.5;
}
</style>
