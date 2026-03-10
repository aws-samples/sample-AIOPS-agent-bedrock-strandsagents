<template>
  <el-collapse v-model="activeNames" class="correlation-group">
    <el-collapse-item :name="group.id">
      <template #title>
        <div class="correlation-header">
          <!-- 关联类型标签 -->
          <el-tag 
            :type="correlationTagType" 
            size="small"
            class="correlation-type-tag"
          >
            {{ correlationTypeLabel }}
          </el-tag>
          
          <!-- 问题数量 -->
          <span class="issue-count">
            <el-icon :size="14"><Connection /></el-icon>
            {{ group.issues.length }} {{ t('dashboard.correlation.issues') }}
          </span>
          
          <!-- 置信度 -->
          <span class="confidence">
            <el-icon :size="14"><DataAnalysis /></el-icon>
            {{ t('dashboard.correlation.confidence') }}: {{ confidencePercent }}%
          </span>
          
          <!-- 关联摘要 -->
          <span class="correlation-summary" :title="group.summary">
            {{ truncatedSummary }}
          </span>
        </div>
      </template>
      
      <div class="correlation-content">
        <!-- AI 分析区域 -->
        <div class="ai-analysis-section">
          <!-- 根因分析 -->
          <div class="analysis-card root-cause">
            <div class="analysis-header">
              <el-icon :size="18" class="analysis-icon"><MagicStick /></el-icon>
              <span class="analysis-title">{{ t('dashboard.correlation.rootCauseAnalysis') }}</span>
            </div>
            <div class="analysis-content">
              <p>{{ group.root_cause_analysis || t('dashboard.correlation.noCorrelation') }}</p>
            </div>
          </div>
          
          <!-- 调查建议 -->
          <div 
            v-if="group.investigation_suggestion" 
            class="analysis-card investigation"
          >
            <div class="analysis-header">
              <el-icon :size="18" class="analysis-icon"><Search /></el-icon>
              <span class="analysis-title">{{ t('dashboard.correlation.investigationSuggestion') }}</span>
            </div>
            <div class="analysis-content">
              <p>{{ group.investigation_suggestion }}</p>
            </div>
          </div>
        </div>
        
        <!-- 问题列表 -->
        <div class="issues-section">
          <div class="issues-header">
            <el-icon :size="16"><List /></el-icon>
            <span>{{ t('dashboard.issueList.title') }}</span>
          </div>
          
          <div class="issues-list">
            <IssueItem
              v-for="issue in group.issues"
              :key="issue.id"
              :issue="issue"
              :priority-label="getPriorityLabel(issue.priority_score)"
              :priority-color="getPriorityColor(issue.priority_score)"
              :compact="true"
              @status-change="handleStatusChange"
              @click="handleIssueClick"
            />
          </div>
        </div>
      </div>
    </el-collapse-item>
  </el-collapse>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { 
  Connection,
  DataAnalysis,
  MagicStick,
  Search,
  List
} from '@element-plus/icons-vue'
import IssueItem from './IssueItem.vue'

const { t } = useI18n()

// Props 定义
const props = defineProps({
  /**
   * 关联组数据对象
   * 包含 issues, correlation_type, confidence, root_cause_analysis, investigation_suggestion
   */
  group: {
    type: Object,
    required: true,
    validator: (value) => {
      return value && 
             value.id && 
             Array.isArray(value.issues) && 
             value.correlation_type !== undefined &&
             value.confidence !== undefined
    }
  }
})

// Events 定义
const emit = defineEmits(['issue-click', 'status-change'])

// 展开状态 - 默认展开
const activeNames = ref([props.group.id])

// 关联类型标签类型
const correlationTagType = computed(() => {
  const typeMap = {
    resource: 'warning',
    time: 'primary',
    dependency: 'danger'
  }
  return typeMap[props.group.correlation_type] || 'info'
})

// 关联类型标签文本
const correlationTypeLabel = computed(() => {
  const type = props.group.correlation_type
  return t(`dashboard.correlation.correlationType.${type}`) || type
})

// 置信度百分比
const confidencePercent = computed(() => {
  return Math.round(props.group.confidence * 100)
})

// 截断的摘要文本
const truncatedSummary = computed(() => {
  const summary = props.group.summary || ''
  if (summary.length <= 50) return summary
  return summary.substring(0, 47) + '...'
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
.correlation-group {
  margin-bottom: 16px;
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #e4e7ed;
  background-color: #fafafa;
}

.correlation-group :deep(.el-collapse-item__header) {
  padding: 12px 16px;
  background-color: #f5f7fa;
  border-bottom: 1px solid #e4e7ed;
  height: auto;
  line-height: 1.5;
}

.correlation-group :deep(.el-collapse-item__content) {
  padding: 0;
}

.correlation-group :deep(.el-collapse-item__wrap) {
  border-bottom: none;
}

/* 头部样式 */
.correlation-header {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  width: 100%;
}

.correlation-type-tag {
  flex-shrink: 0;
}

.issue-count {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #606266;
  flex-shrink: 0;
}

.confidence {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #909399;
  flex-shrink: 0;
}

.correlation-summary {
  flex: 1;
  font-size: 13px;
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}

/* 内容区域 */
.correlation-content {
  padding: 16px;
  background-color: #fff;
}

/* AI 分析区域 */
.ai-analysis-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 16px;
}

.analysis-card {
  background-color: #f9fafc;
  border-radius: 8px;
  padding: 12px 16px;
  border-left: 3px solid #409eff;
}

.analysis-card.root-cause {
  border-left-color: #e6a23c;
  background-color: #fdf6ec;
}

.analysis-card.investigation {
  border-left-color: #67c23a;
  background-color: #f0f9eb;
}

.analysis-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.analysis-icon {
  color: #909399;
}

.analysis-card.root-cause .analysis-icon {
  color: #e6a23c;
}

.analysis-card.investigation .analysis-icon {
  color: #67c23a;
}

.analysis-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.analysis-content {
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}

.analysis-content p {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
}

/* 问题列表区域 */
.issues-section {
  border-top: 1px solid #ebeef5;
  padding-top: 16px;
}

.issues-header {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 12px;
}

.issues-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .correlation-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  
  .correlation-summary {
    width: 100%;
  }
  
  .ai-analysis-section {
    gap: 8px;
  }
  
  .analysis-card {
    padding: 10px 12px;
  }
}
</style>
