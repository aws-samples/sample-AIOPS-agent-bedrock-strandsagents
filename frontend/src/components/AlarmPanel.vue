<template>
  <el-card class="alarm-panel-card">
    <template #header>
      <div class="panel-header">
        <span>🔔 {{ t('alarm.title') }}</span>
        <el-button size="small" :loading="loading" @click="refresh">
          <el-icon><Refresh /></el-icon>
        </el-button>
      </div>
    </template>
    
    <!-- 告警统计 -->
    <div class="alarm-stats">
      <div class="stat-item alarm">
        <div class="stat-value">{{ summary.by_state?.ALARM || 0 }}</div>
        <div class="stat-label">🔴 {{ t('alarm.alarming') }}</div>
      </div>
      <div class="stat-item ok">
        <div class="stat-value">{{ summary.by_state?.OK || 0 }}</div>
        <div class="stat-label">🟢 {{ t('alarm.ok') }}</div>
      </div>
      <div class="stat-item insufficient">
        <div class="stat-value">{{ summary.by_state?.INSUFFICIENT_DATA || 0 }}</div>
        <div class="stat-label">🟡 {{ t('alarm.insufficientData') }}</div>
      </div>
    </div>
    
    <!-- 告警列表 -->
    <div class="alarm-list" v-if="summary.alarming?.length > 0">
      <div class="list-title">{{ t('alarm.list') }}</div>
      <div v-for="alarm in summary.alarming" :key="alarm.name" class="alarm-item">
        <div class="alarm-header">
          <span class="alarm-icon">🔴</span>
          <span class="alarm-name">{{ alarm.name }}</span>
        </div>
        <div class="alarm-meta">
          <el-tag size="small" type="info">{{ alarm.namespace }}</el-tag>
        </div>
        <div class="alarm-reason" v-if="alarm.reason">{{ alarm.reason }}</div>
      </div>
    </div>
    
    <div v-else-if="!loading" class="no-alarms">
      <el-icon :size="40" color="#67c23a"><CircleCheck /></el-icon>
      <p>{{ t('alarm.noAlarms') }}</p>
    </div>
    
    <!-- 按命名空间统计 -->
    <div class="namespace-stats" v-if="Object.keys(summary.by_namespace || {}).length > 0">
      <div class="list-title">{{ t('case.service') }}</div>
      <div class="namespace-list">
        <div v-for="(count, ns) in summary.by_namespace" :key="ns" class="namespace-item">
          <span class="ns-name">{{ ns }}</span>
          <span class="ns-count">{{ count }}</span>
        </div>
      </div>
    </div>
  </el-card>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { getAlarmSummary } from '../api/alarm'

const { t } = useI18n()

const props = defineProps({
  region: { type: String, default: 'cn-north-1' }
})

const loading = ref(false)
const summary = ref({})

async function refresh() {
  loading.value = true
  try {
    summary.value = await getAlarmSummary(props.region)
  } catch (e) {
    console.error('Load alarms failed', e)
  } finally {
    loading.value = false
  }
}

watch(() => props.region, () => {
  refresh()
})

onMounted(() => {
  refresh()
})
</script>

<style scoped>
.alarm-panel-card {
  margin-bottom: 20px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.alarm-stats {
  display: flex;
  justify-content: space-around;
  padding: 15px 0;
  border-bottom: 1px solid #eee;
}

.stat-item {
  text-align: center;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
}

.stat-item.alarm .stat-value { color: #f56c6c; }
.stat-item.ok .stat-value { color: #67c23a; }
.stat-item.insufficient .stat-value { color: #e6a23c; }

.stat-label {
  font-size: 12px;
  color: #666;
  margin-top: 5px;
}

.alarm-list {
  padding: 15px 0;
  max-height: 300px;
  overflow-y: auto;
}

.list-title {
  font-size: 13px;
  font-weight: 600;
  color: #666;
  margin-bottom: 10px;
}

.alarm-item {
  padding: 10px;
  background: #fef0f0;
  border-radius: 6px;
  margin-bottom: 8px;
}

.alarm-header {
  display: flex;
  align-items: center;
}

.alarm-icon {
  margin-right: 8px;
}

.alarm-name {
  font-weight: 600;
  font-size: 13px;
}

.alarm-meta {
  margin-top: 5px;
}

.alarm-reason {
  font-size: 12px;
  color: #666;
  margin-top: 5px;
  line-height: 1.4;
}

.no-alarms {
  text-align: center;
  padding: 30px;
  color: #67c23a;
}

.no-alarms p {
  margin-top: 10px;
  font-size: 14px;
}

.namespace-stats {
  padding-top: 15px;
  border-top: 1px solid #eee;
}

.namespace-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.namespace-item {
  display: flex;
  align-items: center;
  padding: 4px 10px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
}

.ns-name {
  color: #666;
  margin-right: 8px;
}

.ns-count {
  font-weight: 600;
  color: #409eff;
}
</style>
