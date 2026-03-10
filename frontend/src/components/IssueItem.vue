<template>
  <el-card 
    class="issue-item" 
    :class="[`issue-item--${priorityClass}`, { 'issue-item--compact': compact }]"
    shadow="hover"
    @click="handleClick"
  >
    <div class="issue-content">
      <!-- 类型图标 -->
      <div class="issue-icon" :class="`issue-icon--${issue.type}`">
        <el-icon :size="compact ? 20 : 24">
          <component :is="typeIcon" />
        </el-icon>
      </div>
      
      <!-- 主要信息 -->
      <div class="issue-main">
        <div class="issue-header">
          <span class="issue-title">{{ issue.title }}</span>
          <el-tag 
            :type="priorityTagType" 
            size="small"
            class="priority-tag"
          >
            {{ priorityLabel }}
          </el-tag>
        </div>
        
        <div class="issue-meta">
          <span class="issue-source">
            <el-icon :size="12"><Location /></el-icon>
            {{ issue.source }}
          </span>
          <span class="issue-duration">
            <el-icon :size="12"><Clock /></el-icon>
            {{ formattedDuration }}
          </span>
          <span v-if="issue.resource_id" class="issue-resource">
            <el-icon :size="12"><Box /></el-icon>
            {{ truncatedResourceId }}
          </span>
        </div>
      </div>
      
      <!-- 状态和操作 -->
      <div class="issue-actions">
        <el-dropdown 
          trigger="click" 
          @command="handleStatusChange"
          @click.stop
        >
          <el-tag 
            :type="statusTagType" 
            class="status-tag"
            effect="plain"
          >
            {{ statusLabel }}
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-tag>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item 
                v-for="status in availableStatuses" 
                :key="status.value"
                :command="status.value"
                :disabled="status.value === issue.status"
              >
                <el-icon :size="14">
                  <component :is="status.icon" />
                </el-icon>
                {{ status.label }}
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        
        <el-button 
          v-if="!compact"
          type="primary" 
          link 
          size="small"
          @click.stop="handleViewDetails"
        >
          {{ t('dashboard.issueList.viewDetails') }}
          <el-icon class="el-icon--right"><ArrowRight /></el-icon>
        </el-button>
      </div>
    </div>
    
    <!-- 新问题标识 -->
    <div v-if="isNew" class="new-badge">
      <el-tag type="danger" size="small" effect="dark">
        {{ t('dashboard.issueList.newIssue') }}
      </el-tag>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { 
  Bell,           // alarm
  Warning,        // health_event
  Document,       // case
  Money,          // cost_anomaly
  Location,
  Clock,
  Box,
  ArrowDown,
  ArrowRight,
  CircleCheck,    // resolved
  Loading,        // in_progress
  View,           // acknowledged
  Plus            // new
} from '@element-plus/icons-vue'

const { t } = useI18n()

// Props 定义
const props = defineProps({
  /**
   * 问题数据对象
   */
  issue: {
    type: Object,
    required: true,
    validator: (value) => {
      return value && value.id && value.type && value.title && value.status
    }
  },
  /**
   * 优先级标签文本
   */
  priorityLabel: {
    type: String,
    required: true
  },
  /**
   * 优先级颜色 (red, orange, blue)
   */
  priorityColor: {
    type: String,
    required: true,
    validator: (value) => ['red', 'orange', 'blue'].includes(value)
  },
  /**
   * 是否为紧凑模式（用于关联组内展示）
   */
  compact: {
    type: Boolean,
    default: false
  },
  /**
   * 是否为新问题
   */
  isNew: {
    type: Boolean,
    default: false
  }
})

// Events 定义
const emit = defineEmits(['status-change', 'click'])

// 根据问题类型获取图标
const typeIcon = computed(() => {
  const iconMap = {
    alarm: Bell,
    health_event: Warning,
    case: Document,
    cost_anomaly: Money
  }
  return iconMap[props.issue.type] || Bell
})

// 优先级样式类
const priorityClass = computed(() => {
  return props.priorityColor
})

// 优先级标签类型
const priorityTagType = computed(() => {
  const typeMap = {
    red: 'danger',
    orange: 'warning',
    blue: 'primary'
  }
  return typeMap[props.priorityColor] || 'info'
})

// 状态标签类型
const statusTagType = computed(() => {
  const typeMap = {
    new: 'info',
    acknowledged: 'warning',
    in_progress: 'primary',
    resolved: 'success'
  }
  return typeMap[props.issue.status] || 'info'
})

// 状态标签文本
const statusLabel = computed(() => {
  return t(`dashboard.issueStatus.${props.issue.status}`)
})

// 可用状态选项
const availableStatuses = computed(() => {
  return [
    { value: 'new', label: t('dashboard.issueStatus.new'), icon: Plus },
    { value: 'acknowledged', label: t('dashboard.issueStatus.acknowledged'), icon: View },
    { value: 'in_progress', label: t('dashboard.issueStatus.in_progress'), icon: Loading },
    { value: 'resolved', label: t('dashboard.issueStatus.resolved'), icon: CircleCheck }
  ]
})

// 格式化持续时间
const formattedDuration = computed(() => {
  const minutes = props.issue.duration_minutes
  if (minutes < 60) {
    return `${minutes} ${t('dashboard.issueList.minutes')}`
  } else if (minutes < 1440) {
    const hours = Math.floor(minutes / 60)
    return `${hours} ${t('dashboard.issueList.hours')}`
  } else {
    const days = Math.floor(minutes / 1440)
    return `${days} ${t('dashboard.issueList.days')}`
  }
})

// 截断资源 ID
const truncatedResourceId = computed(() => {
  const resourceId = props.issue.resource_id
  if (!resourceId) return ''
  if (resourceId.length <= 20) return resourceId
  return resourceId.substring(0, 17) + '...'
})

// 处理状态变更
function handleStatusChange(newStatus) {
  if (newStatus !== props.issue.status) {
    emit('status-change', {
      issueId: props.issue.id,
      oldStatus: props.issue.status,
      newStatus: newStatus
    })
  }
}

// 处理点击事件
function handleClick() {
  emit('click', props.issue)
}

// 处理查看详情
function handleViewDetails() {
  emit('click', props.issue)
}
</script>

<style scoped>
.issue-item {
  position: relative;
  cursor: pointer;
  transition: all 0.3s ease;
  margin-bottom: 12px;
  border-radius: 8px;
  overflow: visible;
}

.issue-item:hover {
  transform: translateX(4px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

/* 优先级边框颜色 */
.issue-item--red {
  border-left: 4px solid #f56c6c;
}

.issue-item--orange {
  border-left: 4px solid #e6a23c;
}

.issue-item--blue {
  border-left: 4px solid #409eff;
}

/* 紧凑模式 */
.issue-item--compact {
  margin-bottom: 8px;
}

.issue-item--compact .issue-content {
  padding: 8px 12px;
}

.issue-item--compact .issue-title {
  font-size: 13px;
}

.issue-item--compact .issue-meta {
  font-size: 11px;
}

/* 内容布局 */
.issue-content {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
}

/* 类型图标 */
.issue-icon {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #f5f7fa;
}

.issue-item--compact .issue-icon {
  width: 32px;
  height: 32px;
}

.issue-icon--alarm {
  background-color: #fef0f0;
  color: #f56c6c;
}

.issue-icon--health_event {
  background-color: #fdf6ec;
  color: #e6a23c;
}

.issue-icon--case {
  background-color: #ecf5ff;
  color: #409eff;
}

.issue-icon--cost_anomaly {
  background-color: #f0f9eb;
  color: #67c23a;
}

/* 主要信息区域 */
.issue-main {
  flex: 1;
  min-width: 0;
}

.issue-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.issue-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.priority-tag {
  flex-shrink: 0;
}

/* 元信息 */
.issue-meta {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 12px;
  color: #909399;
}

.issue-meta > span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.issue-source,
.issue-duration,
.issue-resource {
  white-space: nowrap;
}

/* 操作区域 */
.issue-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.status-tag {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 4px;
}

.status-tag:hover {
  opacity: 0.8;
}

/* 新问题标识 */
.new-badge {
  position: absolute;
  top: -8px;
  right: 12px;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .issue-content {
    flex-wrap: wrap;
    gap: 12px;
  }
  
  .issue-main {
    flex: 1 1 calc(100% - 56px);
  }
  
  .issue-actions {
    flex: 1 1 100%;
    justify-content: flex-end;
  }
  
  .issue-meta {
    flex-wrap: wrap;
    gap: 8px;
  }
}
</style>
