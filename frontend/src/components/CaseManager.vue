<template>
  <div class="case-manager">
    <!-- 顶部统计和操作 -->
    <el-row :gutter="20" class="summary-row">
      <el-col :span="4">
        <el-statistic :title="t('case.list')" :value="summary.total" />
      </el-col>
      <el-col :span="4">
        <el-statistic :title="statusLabels['opened']" :value="summary.opened" />
      </el-col>
      <el-col :span="4">
        <el-statistic :title="statusLabels['pending-customer-action']" :value="summary.pending_customer">
          <template #suffix>
            <el-tag v-if="summary.pending_customer > 0" type="warning" size="small">!</el-tag>
          </template>
        </el-statistic>
      </el-col>
      <el-col :span="4">
        <el-statistic :title="t('common.warning')" :value="summary.needs_reminder">
          <template #suffix>
            <el-tag v-if="summary.needs_reminder > 0" type="danger" size="small">&gt;24h</el-tag>
          </template>
        </el-statistic>
      </el-col>
      <el-col :span="8" class="actions">
        <el-select v-model="caseRegion" @change="loadCases" style="width: 180px; margin-right: 10px;">
          <el-option-group label="Global">
            <el-option :label="locale === 'zh' ? '全球 (us-east-1)' : 'Global (us-east-1)'" value="us-east-1" />
          </el-option-group>
          <el-option-group :label="locale === 'zh' ? '中国' : 'China'">
            <el-option :label="locale === 'zh' ? '北京' : 'Beijing'" value="cn-north-1" />
            <el-option :label="locale === 'zh' ? '宁夏' : 'Ningxia'" value="cn-northwest-1" />
          </el-option-group>
        </el-select>
        <el-checkbox v-model="includeResolved" @change="loadCases">{{ t('case.includeResolved') }}</el-checkbox>
        <el-button type="primary" :loading="loading" @click="loadCases">
          <el-icon><Refresh /></el-icon> {{ t('common.refresh') }}
        </el-button>
      </el-col>
    </el-row>

    <!-- 案例列表 -->
    <el-table :data="cases" v-loading="loading" stripe style="width: 100%">
      <el-table-column prop="display_id" :label="t('case.caseId')" width="140" />
      <el-table-column prop="subject" :label="t('case.subject')" min-width="200" show-overflow-tooltip />
      <el-table-column prop="severity_code" :label="t('case.severity')" width="100">
        <template #default="{ row }">
          <el-tag :type="getSeverityType(row.severity_code)" size="small">
            {{ row.severity_code }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="status" :label="t('case.status')" width="120">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)" size="small">
            {{ getStatusLabel(row.status) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column :label="t('case.communications')" width="150">
        <template #default="{ row }">
          <div>
            <el-tag :type="row.last_communication_by === 'aws' ? 'success' : 'info'" size="small">
              {{ row.last_communication_by === 'aws' ? 'AWS' : 'Customer' }}
            </el-tag>
            <div class="time-text">{{ formatTime(row.last_communication_time) }}</div>
          </div>
        </template>
      </el-table-column>
      <el-table-column :label="t('common.status')" width="100">
        <template #default="{ row }">
          <el-tag v-if="row.quality_score" :type="getScoreType(row.quality_score)">
            {{ row.quality_score }}
          </el-tag>
          <span v-else class="no-score">-</span>
        </template>
      </el-table-column>
      <el-table-column :label="t('alarm.autoAnalyze')" width="100">
        <template #default="{ row }">
          <el-switch 
            v-model="row.auto_remind_enabled" 
            :disabled="row.status === 'resolved'"
            @change="(val) => toggleAutoRemind(row, val)"
          />
        </template>
      </el-table-column>
      <el-table-column :label="t('alarm.monitor')" width="100">
        <template #default="{ row }">
          <el-switch 
            v-model="row.watch_mode_enabled"
            :disabled="row.last_communication_by !== 'aws'"
            @change="(val) => openWatchDialog(row, val)"
          />
        </template>
      </el-table-column>
      <el-table-column :label="t('common.actions')" width="180" fixed="right">
        <template #default="{ row }">
          <el-button size="small" @click="viewCase(row)">{{ t('common.details') }}</el-button>
          <el-button size="small" type="primary" :loading="row.analyzing" @click="analyzeCase(row)">
            {{ t('alarm.analyze') }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 案例详情对话框 -->
    <el-dialog v-model="showDetail" :title="currentCase?.display_id" width="70%">
      <div v-if="currentCase" class="case-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item :label="t('case.caseId')">{{ currentCase.display_id }}</el-descriptions-item>
          <el-descriptions-item :label="t('case.severity')">
            <el-tag :type="getSeverityType(currentCase.severity_code)">{{ currentCase.severity_code }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item :label="t('case.status')">
            <el-tag :type="getStatusType(currentCase.status)">{{ getStatusLabel(currentCase.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item :label="t('case.service')">{{ currentCase.service_code }}</el-descriptions-item>
          <el-descriptions-item :label="t('case.subject')" :span="2">{{ currentCase.subject }}</el-descriptions-item>
          <el-descriptions-item :label="t('case.createdAt')">{{ formatTime(currentCase.time_created) }}</el-descriptions-item>
          <el-descriptions-item :label="t('case.communications')">{{ formatTime(currentCase.last_communication_time) }}</el-descriptions-item>
        </el-descriptions>

        <!-- 质量评分结果 -->
        <el-card v-if="currentCase.quality_reason" class="quality-card">
          <template #header>
            <div class="quality-header">
              <span>{{ t('alarm.analysisResult') }}</span>
              <el-tag :type="getScoreType(currentCase.quality_score)" size="large">
                {{ currentCase.quality_score }}
              </el-tag>
            </div>
          </template>
          <div class="quality-reason">{{ currentCase.quality_reason }}</div>
        </el-card>

        <!-- 沟通记录 -->
        <el-card class="comm-card">
          <template #header>{{ t('case.communications') }}</template>
          <el-timeline>
            <el-timeline-item 
              v-for="(comm, idx) in currentCase.communications" 
              :key="idx"
              :type="comm.submittedBy?.includes('Amazon') ? 'success' : 'primary'"
              :timestamp="formatTime(comm.timeCreated)"
              placement="top"
            >
              <el-card>
                <template #header>
                  <el-tag :type="comm.submittedBy?.includes('Amazon') ? 'success' : 'info'" size="small">
                    {{ comm.submittedBy?.includes('Amazon') ? 'AWS Support' : 'Customer' }}
                  </el-tag>
                </template>
                <div class="comm-body">{{ comm.body }}</div>
              </el-card>
            </el-timeline-item>
          </el-timeline>
        </el-card>
      </div>
    </el-dialog>

    <!-- 看守模式配置对话框 -->
    <el-dialog v-model="showWatchDialog" :title="t('case.snsConfig')" width="500px">
      <el-form label-width="120px">
        <el-alert type="info" :closable="false" style="margin-bottom: 20px">
          {{ t('alarm.monitor') }} 18:00 - 09:00
        </el-alert>
        <el-form-item :label="t('common.region')">
          <el-select v-model="snsRegion" @change="loadSnsTopics" style="width: 100%">
            <el-option-group label="Global">
              <el-option :label="locale === 'zh' ? '美东 (弗吉尼亚)' : 'US East (N. Virginia)'" value="us-east-1" />
              <el-option :label="locale === 'zh' ? '美西 (俄勒冈)' : 'US West (Oregon)'" value="us-west-2" />
              <el-option :label="locale === 'zh' ? '爱尔兰' : 'Ireland'" value="eu-west-1" />
              <el-option :label="locale === 'zh' ? '东京' : 'Tokyo'" value="ap-northeast-1" />
              <el-option :label="locale === 'zh' ? '新加坡' : 'Singapore'" value="ap-southeast-1" />
            </el-option-group>
            <el-option-group :label="locale === 'zh' ? '中国' : 'China'">
              <el-option :label="locale === 'zh' ? '北京' : 'Beijing'" value="cn-north-1" />
              <el-option :label="locale === 'zh' ? '宁夏' : 'Ningxia'" value="cn-northwest-1" />
            </el-option-group>
          </el-select>
        </el-form-item>
        <el-form-item :label="t('case.selectTopic')">
          <el-select v-model="watchConfig.snsTopicArn" :placeholder="t('case.selectTopic')" style="width: 100%">
            <el-option v-for="topic in snsTopics" :key="topic.arn" :label="topic.name" :value="topic.arn" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showWatchDialog = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" @click="confirmWatchMode">{{ t('common.confirm') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { getCases, setAutoRemind, setWatchMode, analyzeQuality, getSnsTopics } from '../api/case'

const { t, locale } = useI18n()

const cases = ref([])
const summary = ref({ total: 0, opened: 0, pending_customer: 0, resolved: 0, needs_reminder: 0 })
const loading = ref(false)
const includeResolved = ref(false)
const showDetail = ref(false)
const currentCase = ref(null)
const showWatchDialog = ref(false)
const watchConfig = reactive({ caseId: '', snsTopicArn: '' })
const snsTopics = ref([])
const snsRegion = ref('us-east-1')  // SNS 区域选择
const caseRegion = ref('us-east-1')  // Support API 区域选择

const statusLabelsZh = {
  'opened': '进行中',
  'pending-customer-action': '待客户回复',
  'resolved': '已解决',
  'unassigned': '未分配',
  'work-in-progress': '处理中'
}

const statusLabelsEn = {
  'opened': 'In Progress',
  'pending-customer-action': 'Pending Customer',
  'resolved': 'Resolved',
  'unassigned': 'Unassigned',
  'work-in-progress': 'Work in Progress'
}

const statusLabels = computed(() => locale.value === 'zh' ? statusLabelsZh : statusLabelsEn)

function getSeverityType(severity) {
  const map = { 'critical': 'danger', 'urgent': 'warning', 'high': 'warning', 'normal': 'info', 'low': 'success' }
  return map[severity] || 'info'
}

function getStatusType(status) {
  const map = { 'opened': 'primary', 'pending-customer-action': 'warning', 'resolved': 'success' }
  return map[status] || 'info'
}

function getStatusLabel(status) {
  return statusLabels.value[status] || status
}

function getScoreType(score) {
  if (score >= 90) return 'success'
  if (score >= 70) return 'primary'
  if (score >= 50) return 'warning'
  return 'danger'
}

function formatTime(timeStr) {
  if (!timeStr) return '-'
  try {
    return new Date(timeStr).toLocaleString('zh-CN')
  } catch {
    return timeStr
  }
}

async function loadCases() {
  loading.value = true
  try {
    const data = await getCases(includeResolved.value, caseRegion.value)
    cases.value = data.cases || []
    summary.value = data.summary || {}
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    loading.value = false
  }
}

async function loadSnsTopics() {
  try {
    const data = await getSnsTopics(snsRegion.value)
    snsTopics.value = data.topics || []
  } catch (e) {
    console.error('加载 SNS 主题失败:', e)
    snsTopics.value = []
  }
}

function viewCase(row) {
  currentCase.value = row
  showDetail.value = true
}

async function toggleAutoRemind(row, enabled) {
  try {
    await setAutoRemind(row.case_id, enabled, 24, caseRegion.value)
    ElMessage.success(enabled ? '已开启自动催促' : '已关闭自动催促')
  } catch (e) {
    row.auto_remind_enabled = !enabled
    ElMessage.error(e.message)
  }
}

function openWatchDialog(row, enabled) {
  if (!enabled) {
    // 关闭看守模式
    setWatchMode(row.case_id, false, '', caseRegion.value).then(() => {
      ElMessage.success('已关闭看守模式')
    }).catch(e => {
      row.watch_mode_enabled = true
      ElMessage.error(e.message)
    })
    return
  }
  
  // 打开配置对话框
  watchConfig.caseId = row.case_id
  watchConfig.snsTopicArn = row.watch_sns_topic || ''
  showWatchDialog.value = true
  
  // 暂时恢复开关状态，等确认后再更新
  row.watch_mode_enabled = false
}

async function confirmWatchMode() {
  if (!watchConfig.snsTopicArn) {
    ElMessage.warning('请选择 SNS 主题')
    return
  }
  
  try {
    await setWatchMode(watchConfig.caseId, true, watchConfig.snsTopicArn, caseRegion.value)
    
    // 更新列表中的状态
    const row = cases.value.find(c => c.case_id === watchConfig.caseId)
    if (row) {
      row.watch_mode_enabled = true
      row.watch_sns_topic = watchConfig.snsTopicArn
    }
    
    showWatchDialog.value = false
    ElMessage.success('已开启看守模式')
  } catch (e) {
    ElMessage.error(e.message)
  }
}

async function analyzeCase(row) {
  row.analyzing = true
  try {
    const result = await analyzeQuality(row, caseRegion.value)
    if (result.success) {
      row.quality_score = result.score
      row.quality_reason = result.reason
      ElMessage.success(`评分完成: ${result.score}分`)
    } else {
      ElMessage.error(result.reason || '分析失败')
    }
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    row.analyzing = false
  }
}

onMounted(() => {
  loadCases()
  loadSnsTopics()
})
</script>

<style scoped>
.case-manager { padding: 20px; }
.summary-row { margin-bottom: 20px; }
.summary-row .actions { display: flex; align-items: center; justify-content: flex-end; gap: 15px; }
.time-text { font-size: 12px; color: #909399; margin-top: 4px; }
.no-score { color: #c0c4cc; font-size: 12px; }
.case-detail { max-height: 70vh; overflow-y: auto; }
.quality-card { margin-top: 20px; }
.quality-header { display: flex; justify-content: space-between; align-items: center; }
.quality-reason { white-space: pre-wrap; line-height: 1.8; }
.comm-card { margin-top: 20px; }
.comm-body { white-space: pre-wrap; max-height: 300px; overflow-y: auto; }
</style>
