<template>
  <el-card 
    class="summary-card" 
    :class="[`summary-card--${type}`, { 'summary-card--error': error }]"
    shadow="hover"
    @click="handleClick"
  >
    <!-- 错误状态覆盖层 -->
    <div v-if="error" class="error-overlay">
      <el-icon :size="32" color="#f56c6c"><WarningFilled /></el-icon>
      <span class="error-message">{{ errorMessage || t('dashboard.errors.loadFailed') }}</span>
    </div>
    
    <!-- 正常内容 -->
    <template v-else>
      <div class="card-header">
        <el-icon :size="24" :class="`icon--${type}`">
          <component :is="iconComponent" />
        </el-icon>
        <span class="title">{{ title }}</span>
      </div>
      <div class="card-body">
        <div class="main-value">{{ formattedMainValue }}</div>
        <div class="sub-info">{{ subInfo }}</div>
      </div>
    </template>
    
    <!-- 点击提示 -->
    <div class="click-hint">
      <el-icon :size="14"><ArrowRight /></el-icon>
    </div>
  </el-card>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { 
  Bell, 
  Warning, 
  Document, 
  Money,
  WarningFilled,
  ArrowRight
} from '@element-plus/icons-vue'

const { t } = useI18n()

// Props 定义
const props = defineProps({
  /**
   * 卡片类型：alarms, health_events, cases, billing
   */
  type: {
    type: String,
    required: true,
    validator: (value) => ['alarms', 'health_events', 'cases', 'billing'].includes(value)
  },
  /**
   * 卡片标题
   */
  title: {
    type: String,
    required: true
  },
  /**
   * 主要数值（数量或金额）
   */
  mainValue: {
    type: Number,
    required: true
  },
  /**
   * 附加信息
   */
  subInfo: {
    type: String,
    default: ''
  },
  /**
   * 是否处于错误状态
   */
  error: {
    type: Boolean,
    default: false
  },
  /**
   * 错误消息
   */
  errorMessage: {
    type: String,
    default: ''
  }
})

// Events 定义
const emit = defineEmits(['click'])

// 根据类型获取对应图标组件
const iconComponent = computed(() => {
  const iconMap = {
    alarms: Bell,
    health_events: Warning,
    cases: Document,
    billing: Money
  }
  return iconMap[props.type] || Bell
})

// 格式化主要数值
const formattedMainValue = computed(() => {
  if (props.type === 'billing') {
    // 账单金额格式化，添加货币符号
    return `$${props.mainValue.toLocaleString('en-US', { 
      minimumFractionDigits: 2, 
      maximumFractionDigits: 2 
    })}`
  }
  // 其他类型显示整数
  return props.mainValue.toLocaleString()
})

// 处理点击事件
function handleClick() {
  if (!props.error) {
    emit('click', props.type)
  }
}
</script>

<style scoped>
.summary-card {
  position: relative;
  cursor: pointer;
  transition: all 0.3s ease;
  min-height: 120px;
  border-radius: 8px;
  overflow: hidden;
}

.summary-card:hover {
  transform: translateY(-2px);
}

.summary-card:hover .click-hint {
  opacity: 1;
}

/* 类型特定样式 */
.summary-card--alarms {
  border-left: 4px solid #f56c6c;
}

.summary-card--health_events {
  border-left: 4px solid #e6a23c;
}

.summary-card--cases {
  border-left: 4px solid #409eff;
}

.summary-card--billing {
  border-left: 4px solid #67c23a;
}

/* 错误状态 */
.summary-card--error {
  border-left-color: #909399;
  cursor: not-allowed;
}

.summary-card--error:hover {
  transform: none;
}

/* 卡片头部 */
.card-header {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
}

.card-header .title {
  margin-left: 8px;
  font-size: 14px;
  font-weight: 500;
  color: #606266;
}

/* 图标颜色 */
.icon--alarms {
  color: #f56c6c;
}

.icon--health_events {
  color: #e6a23c;
}

.icon--cases {
  color: #409eff;
}

.icon--billing {
  color: #67c23a;
}

/* 卡片主体 */
.card-body {
  padding-left: 32px;
}

.main-value {
  font-size: 32px;
  font-weight: 700;
  color: #303133;
  line-height: 1.2;
}

.sub-info {
  font-size: 12px;
  color: #909399;
  margin-top: 8px;
  line-height: 1.4;
}

/* 错误覆盖层 */
.error-overlay {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 80px;
  padding: 16px;
}

.error-message {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
  text-align: center;
}

/* 点击提示 */
.click-hint {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  opacity: 0;
  transition: opacity 0.3s ease;
  color: #c0c4cc;
}

/* 响应式调整 */
@media (max-width: 768px) {
  .main-value {
    font-size: 24px;
  }
  
  .card-body {
    padding-left: 0;
  }
}
</style>
