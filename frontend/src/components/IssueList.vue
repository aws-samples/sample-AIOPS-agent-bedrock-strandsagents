<template>
  <div class="issue-list">
    <!-- 筛选控件区域 -->
    <div class="filter-section">
      <div class="filter-controls">
        <!-- 问题类型筛选 -->
        <el-select
          v-model="localFilters.type"
          :placeholder="t('dashboard.filter.byType')"
          clearable
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option
            v-for="typeOption in typeOptions"
            :key="typeOption.value"
            :label="typeOption.label"
            :value="typeOption.value"
          >
            <el-icon :size="14" class="option-icon">
              <component :is="typeOption.icon" />
            </el-icon>
            <span>{{ typeOption.label }}</span>
          </el-option>
        </el-select>
        
        <!-- 优先级筛选 -->
        <el-select
          v-model="localFilters.priority"
          :placeholder="t('dashboard.filter.byPriority')"
          clearable
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option
            v-for="priorityOption in priorityOptions"
            :key="priorityOption.value"
            :label="priorityOption.label"
            :value="priorityOption.value"
          >
            <el-tag :type="priorityOption.tagType" size="small">
              {{ priorityOption.label }}
            </el-tag>
          </el-option>
        </el-select>
        
        <!-- 状态筛选 -->
        <el-select
          v-model="localFilters.status"
          :placeholder="t('dashboard.filter.byStatus')"
          clearable
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option
            v-for="statusOption in statusOptions"
            :key="statusOption.value"
            :label="statusOption.label"
            :value="statusOption.value"
          >
            <el-tag :type="statusOption.tagType" size="small" effect="plain">
              {{ statusOption.label }}
            </el-tag>
          </el-option>
        </el-select>
        
        <!-- 清除筛选按钮 -->
        <el-button
          v-if="hasActiveFilters"
          type="info"
          link
          @click="clearFilters"
        >
          <el-icon><Close /></el-icon>
          {{ t('dashboard.filter.clearAll') }}
        </el-button>
      </div>
      
      <!-- 筛选结果统计 -->
      <div v-if="hasActiveFilters" class="filter-stats">
        <span class="stats-text">
          {{ filteredTotalCount }} {{ t('dashboard.correlation.issues') }}
        </span>
      </div>
    </div>
    
    <!-- 加载状态 -->
    <div v-if="loading" class="loading-container">
      <el-skeleton :rows="5" animated />
    </div>
    
    <!-- 内容区域 -->
    <div v-else class="content-section">
      <!-- 无结果提示 -->
      <el-empty
        v-if="filteredCorrelations.length === 0 && filteredStandaloneIssues.length === 0"
        :description="t('dashboard.filter.noResults')"
        class="no-results"
      >
        <el-button type="primary" @click="clearFilters">
          {{ t('dashboard.filter.clearAll') }}
        </el-button>
      </el-empty>
      
      <template v-else>
        <!-- 关联组展示 -->
        <div v-if="filteredCorrelations.length > 0" class="correlations-section">
          <div class="section-header">
            <el-icon :size="16"><Connection /></el-icon>
            <span>{{ t('dashboard.correlation.correlatedIssues') }}</span>
            <el-tag type="warning" size="small">
              {{ filteredCorrelations.length }}
            </el-tag>
          </div>
          
          <CorrelationGroup
            v-for="group in filteredCorrelations"
            :key="group.id"
            :group="group"
            @issue-click="handleIssueClick"
            @status-change="handleStatusChange"
          />
        </div>
        
        <!-- 独立问题展示 -->
        <div v-if="filteredStandaloneIssues.length > 0" class="standalone-section">
          <div class="section-header">
            <el-icon :size="16"><List /></el-icon>
            <span>{{ t('dashboard.issueList.title') }}</span>
            <el-tag type="info" size="small">
              {{ filteredStandaloneIssues.length }}
            </el-tag>
          </div>
          
          <div class="issues-container">
            <IssueItem
              v-for="issue in filteredStandaloneIssues"
              :key="issue.id"
              :issue="issue"
              :priority-label="getPriorityLabel(issue.priority_score)"
              :priority-color="getPriorityColor(issue.priority_score)"
              :is-new="isNewIssue(issue)"
              @click="handleIssueClick"
              @status-change="handleStatusChange"
            />
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import {
  Bell,
  Warning,
  Document,
  Money,
  Connection,
  List,
  Close
} from '@element-plus/icons-vue'
import IssueItem from './IssueItem.vue'
import CorrelationGroup from './CorrelationGroup.vue'

const { t } = useI18n()

// Props 定义
const props = defineProps({
  /**
   * 问题列表
   */
  issues: {
    type: Array,
    default: () => []
  },
  /**
   * 关联组列表
   */
  correlations: {
    type: Array,
    default: () => []
  },
  /**
   * 加载状态
   */
  loading: {
    type: Boolean,
    default: false
  },
  /**
   * 新问题 ID 列表（用于标记新问题）
   */
  newIssueIds: {
    type: Array,
    default: () => []
  }
})

// Events 定义
const emit = defineEmits(['filter-change', 'issue-click', 'status-change'])

// 本地筛选状态
const localFilters = ref({
  type: null,
  priority: null,
  status: null
})

// 问题类型选项
const typeOptions = computed(() => [
  { value: 'alarm', label: t('dashboard.issueTypes.alarm'), icon: Bell },
  { value: 'health_event', label: t('dashboard.issueTypes.health_event'), icon: Warning },
  { value: 'case', label: t('dashboard.issueTypes.case'), icon: Document },
  { value: 'cost_anomaly', label: t('dashboard.issueTypes.cost_anomaly'), icon: Money }
])

// 优先级选项
const priorityOptions = computed(() => [
  { value: 'urgent', label: t('dashboard.priority.urgent'), tagType: 'danger' },
  { value: 'important', label: t('dashboard.priority.important'), tagType: 'warning' },
  { value: 'normal', label: t('dashboard.priority.normal'), tagType: 'primary' }
])

// 状态选项
const statusOptions = computed(() => [
  { value: 'new', label: t('dashboard.issueStatus.new'), tagType: 'info' },
  { value: 'acknowledged', label: t('dashboard.issueStatus.acknowledged'), tagType: 'warning' },
  { value: 'in_progress', label: t('dashboard.issueStatus.in_progress'), tagType: 'primary' },
  { value: 'resolved', label: t('dashboard.issueStatus.resolved'), tagType: 'success' }
])

// 是否有激活的筛选条件
const hasActiveFilters = computed(() => {
  return localFilters.value.type !== null ||
         localFilters.value.priority !== null ||
         localFilters.value.status !== null
})

// 根据优先级分数获取优先级级别
function getPriorityLevel(score) {
  if (score >= 80) return 'urgent'
  if (score >= 50) return 'important'
  return 'normal'
}

// 筛选单个问题
function filterIssue(issue) {
  const { type, priority, status } = localFilters.value
  
  // 类型筛选
  if (type && issue.type !== type) {
    return false
  }
  
  // 优先级筛选
  if (priority) {
    const issueLevel = getPriorityLevel(issue.priority_score)
    if (issueLevel !== priority) {
      return false
    }
  }
  
  // 状态筛选
  if (status && issue.status !== status) {
    return false
  }
  
  return true
}

// 筛选后的关联组
const filteredCorrelations = computed(() => {
  if (!hasActiveFilters.value) {
    return props.correlations
  }
  
  // 筛选关联组内的问题
  return props.correlations
    .map(group => ({
      ...group,
      issues: group.issues.filter(filterIssue)
    }))
    .filter(group => group.issues.length > 0)
})

// 获取关联组中的所有问题 ID
const correlatedIssueIds = computed(() => {
  const ids = new Set()
  props.correlations.forEach(group => {
    group.issues.forEach(issue => {
      ids.add(issue.id)
    })
  })
  return ids
})

// 独立问题（不在任何关联组中的问题）
const standaloneIssues = computed(() => {
  return props.issues.filter(issue => !correlatedIssueIds.value.has(issue.id))
})

// 筛选后的独立问题
const filteredStandaloneIssues = computed(() => {
  return standaloneIssues.value.filter(filterIssue)
})

// 筛选后的总问题数
const filteredTotalCount = computed(() => {
  const correlatedCount = filteredCorrelations.value.reduce(
    (sum, group) => sum + group.issues.length,
    0
  )
  return correlatedCount + filteredStandaloneIssues.value.length
})

// 根据优先级分数获取标签文本
function getPriorityLabel(score) {
  if (score >= 80) {
    return t('dashboard.priority.urgent')
  } else if (score >= 50) {
    return t('dashboard.priority.important')
  } else {
    return t('dashboard.priority.normal')
  }
}

// 根据优先级分数获取颜色
function getPriorityColor(score) {
  if (score >= 80) {
    return 'red'
  } else if (score >= 50) {
    return 'orange'
  } else {
    return 'blue'
  }
}

// 判断是否为新问题
function isNewIssue(issue) {
  return props.newIssueIds.includes(issue.id)
}

// 处理筛选变更
function handleFilterChange() {
  emit('filter-change', { ...localFilters.value })
}

// 清除所有筛选
function clearFilters() {
  localFilters.value = {
    type: null,
    priority: null,
    status: null
  }
  emit('filter-change', { ...localFilters.value })
}

// 处理问题点击
function handleIssueClick(issue) {
  emit('issue-click', issue)
}

// 处理状态变更
function handleStatusChange(changeData) {
  emit('status-change', changeData)
}
</script>

<style scoped>
.issue-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 筛选区域 */
.filter-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 16px;
  background-color: #f5f7fa;
  border-radius: 8px;
}

.filter-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.filter-select {
  width: 160px;
}

.filter-select :deep(.el-select__wrapper) {
  background-color: #fff;
}

.option-icon {
  margin-right: 6px;
  vertical-align: middle;
}

.filter-stats {
  font-size: 13px;
  color: #606266;
}

.stats-text {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 加载状态 */
.loading-container {
  padding: 20px;
}

/* 内容区域 */
.content-section {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 无结果提示 */
.no-results {
  padding: 40px 0;
}

/* 区域标题 */
.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 15px;
  font-weight: 500;
  color: #303133;
}

.section-header .el-icon {
  color: #909399;
}

/* 关联组区域 */
.correlations-section {
  display: flex;
  flex-direction: column;
}

/* 独立问题区域 */
.standalone-section {
  display: flex;
  flex-direction: column;
}

.issues-container {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .filter-controls {
    flex-direction: column;
    align-items: stretch;
  }
  
  .filter-select {
    width: 100%;
  }
  
  .filter-section {
    padding: 12px;
  }
}
</style>
