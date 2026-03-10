<template>
  <div class="refresh-control">
    <!-- 手动刷新按钮 -->
    <el-button
      type="primary"
      :icon="Refresh"
      :loading="loading"
      @click="handleRefresh"
      class="refresh-button"
    >
      {{ loading ? t('dashboard.refresh.refreshing') : t('dashboard.refresh.manual') }}
    </el-button>
    
    <!-- 自动刷新开关 -->
    <div class="auto-refresh-section">
      <span class="label">{{ t('dashboard.refresh.auto') }}</span>
      <el-switch
        :model-value="autoRefresh"
        @change="handleAutoRefreshChange"
        :disabled="loading"
        active-color="#409eff"
      />
    </div>
    
    <!-- 刷新间隔选择器 -->
    <div class="interval-section" v-show="autoRefresh">
      <span class="label">{{ t('dashboard.refresh.interval') }}</span>
      <el-select
        :model-value="refreshInterval"
        @change="handleIntervalChange"
        :disabled="loading"
        size="small"
        class="interval-select"
      >
        <el-option
          v-for="option in intervalOptions"
          :key="option.value"
          :label="option.label"
          :value="option.value"
        />
      </el-select>
    </div>
    
    <!-- 最后更新时间 -->
    <div class="last-updated" v-if="lastUpdated">
      <el-icon :size="14"><Clock /></el-icon>
      <span class="label">{{ t('dashboard.refresh.lastUpdated') }}:</span>
      <span class="time">{{ formattedLastUpdated }}</span>
    </div>
    
    <!-- 刷新中指示器 -->
    <div v-if="loading" class="refreshing-indicator">
      <el-icon class="is-loading" :size="16"><Loading /></el-icon>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { Refresh, Clock, Loading } from '@element-plus/icons-vue'

const { t } = useI18n()

// Props 定义
const props = defineProps({
  /**
   * 是否正在加载/刷新中
   */
  loading: {
    type: Boolean,
    default: false
  },
  /**
   * 最后更新时间
   */
  lastUpdated: {
    type: [Date, String],
    default: null
  },
  /**
   * 是否启用自动刷新
   */
  autoRefresh: {
    type: Boolean,
    default: false
  },
  /**
   * 刷新间隔（秒）
   */
  refreshInterval: {
    type: Number,
    default: 60,
    validator: (value) => [30, 60, 120, 300].includes(value)
  }
})

// Events 定义
const emit = defineEmits(['refresh', 'auto-refresh-change', 'interval-change'])

// 刷新间隔选项
const intervalOptions = computed(() => [
  { value: 30, label: `30 ${t('dashboard.refresh.seconds')}` },
  { value: 60, label: `60 ${t('dashboard.refresh.seconds')}` },
  { value: 120, label: `120 ${t('dashboard.refresh.seconds')}` },
  { value: 300, label: `300 ${t('dashboard.refresh.seconds')}` }
])

// 格式化最后更新时间
const formattedLastUpdated = computed(() => {
  if (!props.lastUpdated) return ''
  
  const date = props.lastUpdated instanceof Date 
    ? props.lastUpdated 
    : new Date(props.lastUpdated)
  
  if (isNaN(date.getTime())) return ''
  
  // 格式化为 HH:mm:ss
  return date.toLocaleTimeString('zh-CN', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit'
  })
})

// 处理手动刷新
function handleRefresh() {
  if (!props.loading) {
    emit('refresh')
  }
}

// 处理自动刷新开关变更
function handleAutoRefreshChange(value) {
  emit('auto-refresh-change', value)
}

// 处理刷新间隔变更
function handleIntervalChange(value) {
  emit('interval-change', value)
}
</script>

<style scoped>
.refresh-control {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 12px 16px;
  background-color: #f5f7fa;
  border-radius: 8px;
  flex-wrap: wrap;
}

/* 刷新按钮 */
.refresh-button {
  flex-shrink: 0;
}

/* 自动刷新区域 */
.auto-refresh-section {
  display: flex;
  align-items: center;
  gap: 8px;
}

.auto-refresh-section .label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

/* 间隔选择区域 */
.interval-section {
  display: flex;
  align-items: center;
  gap: 8px;
}

.interval-section .label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

.interval-select {
  width: 120px;
}

/* 最后更新时间 */
.last-updated {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #909399;
  margin-left: auto;
}

.last-updated .label {
  white-space: nowrap;
}

.last-updated .time {
  color: #606266;
  font-weight: 500;
}

/* 刷新中指示器 */
.refreshing-indicator {
  display: flex;
  align-items: center;
  color: #409eff;
}

.is-loading {
  animation: rotating 1s linear infinite;
}

@keyframes rotating {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

/* 响应式调整 */
@media (max-width: 768px) {
  .refresh-control {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
  }
  
  .last-updated {
    margin-left: 0;
    width: 100%;
  }
  
  .refresh-button {
    width: 100%;
  }
  
  .auto-refresh-section,
  .interval-section {
    width: 100%;
    justify-content: space-between;
  }
  
  .interval-select {
    flex: 1;
    max-width: 150px;
  }
}

/* 暗色模式支持 */
@media (prefers-color-scheme: dark) {
  .refresh-control {
    background-color: #1d1e1f;
  }
  
  .auto-refresh-section .label,
  .interval-section .label {
    color: #a3a6ad;
  }
  
  .last-updated {
    color: #73767a;
  }
  
  .last-updated .time {
    color: #a3a6ad;
  }
}
</style>
