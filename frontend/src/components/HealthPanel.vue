<template>
  <div class="health-panel">
    <el-row :gutter="20">
      <!-- 左侧：摘要和快捷操作 -->
      <el-col :span="6">
        <el-card class="summary-card">
          <template #header>
            <span>📊 {{ t('health.summary') }}</span>
            <el-button size="small" @click="refreshSummary" :loading="summaryLoading" style="float: right">
              {{ t('common.refresh') }}
            </el-button>
          </template>
          
          <div v-if="summaryLoading" class="loading-state">
            <el-icon class="is-loading"><Loading /></el-icon> {{ t('common.loading') }}
          </div>
          
          <div v-else>
            <el-statistic :title="t('health.pendingEvents')" :value="summary.total_count" />
            
            <el-divider />
            
            <div class="summary-section" v-if="summary.rds_maintenance.length > 0">
              <h4>🗄️ {{ t('health.rdsMaintenance') }} ({{ summary.rds_maintenance.length }})</h4>
              <div v-for="item in summary.rds_maintenance.slice(0, 3)" :key="item.resource" class="summary-item">
                <el-tag type="warning" size="small">{{ item.resource }}</el-tag>
                <span class="item-desc">{{ item.action }}</span>
              </div>
            </div>
            
            <div class="summary-section" v-if="summary.ec2_events.length > 0">
              <h4>🖥️ {{ t('health.ec2Events') }} ({{ summary.ec2_events.length }})</h4>
              <div v-for="item in summary.ec2_events.slice(0, 3)" :key="item.instance_id" class="summary-item">
                <el-tag type="danger" size="small">{{ item.instance_id }}</el-tag>
                <span class="item-desc">{{ item.code }}</span>
              </div>
            </div>
            
            <div class="summary-section" v-if="summary.health_events.length > 0">
              <h4>⚠️ {{ t('health.serviceEvents') }} ({{ summary.health_events.length }})</h4>
              <div v-for="item in summary.health_events.slice(0, 3)" :key="item.event_type" class="summary-item">
                <el-tag type="info" size="small">{{ item.service }}</el-tag>
                <span class="item-desc">{{ item.event_type }}</span>
              </div>
            </div>
            
            <div class="summary-section" v-if="summary.user_notifications && summary.user_notifications.length > 0">
              <h4>🔔 {{ t('health.consoleNotifications') }} ({{ summary.user_notifications.length }})</h4>
              <div v-for="(item, idx) in summary.user_notifications.slice(0, 3)" :key="idx" class="summary-item">
                <el-tag :type="getNotificationTagType(item)" size="small">{{ item.source }}</el-tag>
                <span class="item-desc item-headline">{{ truncateText(item.headline, 40) }}</span>
              </div>
            </div>
            
            <div v-if="summary.total_count === 0" class="no-events">
              ✅ {{ t('health.noPendingEvents') }}
            </div>
          </div>
        </el-card>
        
        <el-card class="control-card">
          <template #header>
            <span>🔍 {{ t('investigation.suggestions') }}</span>
          </template>
          
          <el-form label-position="top">
            <el-form-item :label="t('common.region')">
              <el-select v-model="selectedRegion" style="width: 100%" @change="refreshSummary">
                <el-option :label="t('health.regions.usEast1')" value="us-east-1" />
                <el-option :label="t('health.regions.usWest2')" value="us-west-2" />
                <el-option :label="t('health.regions.apNortheast1')" value="ap-northeast-1" />
                <el-option :label="t('health.regions.apSoutheast1')" value="ap-southeast-1" />
              </el-select>
            </el-form-item>
          </el-form>
          
          <div class="quick-actions">
            <el-button 
              v-for="action in quickActions" 
              :key="action.key"
              @click="askQuestion(action.prompt)"
              size="small"
              style="margin-bottom: 8px; width: 100%"
            >
              {{ action.label }}
            </el-button>
          </div>
        </el-card>
      </el-col>
      
      <!-- 右侧：对话界面 -->
      <el-col :span="18">
        <el-card class="chat-card">
          <template #header>
            <div class="chat-header">
              <span>💬 {{ t('health.title') }}</span>
              <el-button size="small" @click="clearChat">{{ t('investigation.clearHistory') }}</el-button>
            </div>
          </template>
          
          <!-- 对话历史 -->
          <div class="chat-messages" ref="messagesRef">
            <div v-if="messages.length === 0" class="welcome-msg">
              <p>👋 {{ t('health.welcome.greeting') }}</p>
              <p>{{ t('health.welcome.canHelp') }}</p>
              <ul>
                <li>{{ t('health.welcome.item1') }}</li>
                <li>{{ t('health.welcome.item2') }}</li>
                <li>{{ t('health.welcome.item3') }}</li>
                <li>{{ t('health.welcome.item4') }}</li>
              </ul>
              <p>{{ t('health.welcome.instruction') }}</p>
            </div>
            
            <div v-for="(msg, idx) in messages" :key="idx" :class="['message', msg.role]">
              <div class="avatar">{{ msg.role === 'user' ? '👤' : '🤖' }}</div>
              <div class="content">
                <div v-if="msg.role === 'user'" class="user-text">{{ msg.content }}</div>
                <div v-else-if="msg.streaming" class="streaming-text">{{ msg.content }}<span class="cursor">▌</span></div>
                <div v-else class="markdown-body" v-html="renderMarkdown(msg.content)"></div>
              </div>
            </div>
            
            <div v-if="chatLoading && messages.length === 0" class="message assistant">
              <div class="avatar">🤖</div>
              <div class="content">
                <el-icon class="is-loading"><Loading /></el-icon> {{ t('health.querying') }}
              </div>
            </div>
          </div>
          
          <!-- 输入框 -->
          <div class="chat-input">
            <el-input 
              v-model="inputMessage" 
              :placeholder="t('health.chatPlaceholder')"
              @keyup.enter="sendMessage"
              :disabled="chatLoading"
              type="textarea"
              :rows="2"
            />
            <el-button 
              type="primary" 
              @click="sendMessage" 
              :loading="chatLoading"
              style="margin-top: 10px"
            >
              {{ t('investigation.send') }}
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import { chatWithHealth, chatWithHealthStream, clearHealthHistory, getHealthSummary } from '../api/health'

const { t, locale } = useI18n()

marked.setOptions({ breaks: true, gfm: true })

function renderMarkdown(text) {
  if (!text) return ''
  return marked(text)
}

const selectedRegion = ref('us-east-1')
const messages = ref([])
const inputMessage = ref('')
const chatLoading = ref(false)
const summaryLoading = ref(false)
const messagesRef = ref(null)
const sessionId = ref(`health-${Date.now()}`)
const streamingContent = ref('')

const summary = ref({
  total_count: 0,
  rds_maintenance: [],
  ec2_events: [],
  health_events: [],
  user_notifications: []
})

// Helper functions for user notifications
function getNotificationTagType(item) {
  const headline = (item.headline || '').toLowerCase()
  if (headline.includes('urgent') || headline.includes('action required') || headline.includes('critical')) {
    return 'danger'
  } else if (headline.includes('warning') || headline.includes('important')) {
    return 'warning'
  }
  return 'info'
}

function truncateText(text, maxLength) {
  if (!text) return ''
  return text.length > maxLength ? text.substring(0, maxLength) + '...' : text
}

const quickActionsZh = [
  { key: 'healthSummary', label: '查看健康摘要', prompt: '查看当前 AWS 服务健康状态摘要' },
  { key: 'rdsMaintenance', label: 'RDS 待维护', prompt: '查看 RDS 数据库待处理的维护操作' },
  { key: 'ec2Events', label: 'EC2 计划事件', prompt: '查看 EC2 实例的计划事件，如退役或维护' },
  { key: 'plannedChanges', label: '计划中的变更', prompt: '查看计划中的服务变更和升级' },
  { key: 'ongoingEvents', label: '进行中的事件', prompt: '查看当前进行中的健康事件' },
  { key: 'upcomingEvents', label: '即将发生的事件', prompt: '查看即将发生的健康事件' }
]

const quickActionsEn = [
  { key: 'healthSummary', label: 'Health Summary', prompt: 'Show AWS service health status summary' },
  { key: 'rdsMaintenance', label: 'RDS Maintenance', prompt: 'Show pending RDS maintenance actions' },
  { key: 'ec2Events', label: 'EC2 Events', prompt: 'Show EC2 scheduled events like retirement or maintenance' },
  { key: 'plannedChanges', label: 'Planned Changes', prompt: 'Show planned service changes and upgrades' },
  { key: 'ongoingEvents', label: 'Ongoing Events', prompt: 'Show ongoing health events' },
  { key: 'upcomingEvents', label: 'Upcoming Events', prompt: 'Show upcoming health events' }
]

const quickActions = computed(() => locale.value === 'zh' ? quickActionsZh : quickActionsEn)

onMounted(() => {
  refreshSummary()
})

async function refreshSummary() {
  summaryLoading.value = true
  try {
    summary.value = await getHealthSummary(selectedRegion.value)
  } catch (e) {
    console.error('获取摘要失败:', e)
  } finally {
    summaryLoading.value = false
  }
}

async function sendMessage() {
  const msg = inputMessage.value.trim()
  if (!msg) return
  
  messages.value.push({ role: 'user', content: msg })
  inputMessage.value = ''
  chatLoading.value = true
  streamingContent.value = ''
  
  const assistantMsgIndex = messages.value.length
  messages.value.push({ role: 'assistant', content: '', streaming: true })
  
  await nextTick()
  scrollToBottom()
  
  try {
    await chatWithHealthStream(
      msg, 
      sessionId.value, 
      selectedRegion.value,
      locale.value,
      (chunk) => {
        streamingContent.value += chunk
        messages.value[assistantMsgIndex].content = streamingContent.value
        scrollToBottom()
      },
      () => {
        messages.value[assistantMsgIndex].streaming = false
        chatLoading.value = false
        scrollToBottom()
      },
      (error) => {
        messages.value[assistantMsgIndex].content = `${t('health.queryFailed')}: ${error}`
        messages.value[assistantMsgIndex].streaming = false
        chatLoading.value = false
      }
    )
  } catch (e) {
    messages.value[assistantMsgIndex].content = `${t('health.error')}: ${e.message}`
    messages.value[assistantMsgIndex].streaming = false
    chatLoading.value = false
  }
}

function askQuestion(q) {
  inputMessage.value = q
  sendMessage()
}

async function clearChat() {
  try {
    await clearHealthHistory(sessionId.value)
    messages.value = []
    sessionId.value = `health-${Date.now()}`
    ElMessage.success(t('health.chatCleared'))
  } catch (e) {
    ElMessage.error(e.message)
  }
}

function scrollToBottom() {
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}
</script>

<style scoped>
.health-panel { padding: 20px; }

.summary-card { margin-bottom: 20px; }
.control-card { }

.loading-state {
  text-align: center;
  padding: 20px;
  color: #909399;
}

.summary-section {
  margin-bottom: 15px;
}
.summary-section h4 {
  margin: 10px 0 8px 0;
  font-size: 13px;
  color: #606266;
}
.summary-item {
  margin-bottom: 6px;
  font-size: 12px;
}
.item-desc {
  margin-left: 8px;
  color: #909399;
}
.item-headline {
  display: block;
  margin-top: 4px;
  margin-left: 0;
  color: #606266;
  line-height: 1.4;
}

.no-events {
  text-align: center;
  padding: 20px;
  color: #67c23a;
  font-size: 14px;
}

.quick-actions {
  display: flex;
  flex-direction: column;
}

.chat-card { height: calc(100vh - 200px); display: flex; flex-direction: column; }
.chat-header { display: flex; justify-content: space-between; align-items: center; }

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 10px;
  min-height: 400px;
  max-height: 500px;
}

.welcome-msg {
  color: #909399;
  padding: 20px;
}
.welcome-msg ul { margin-top: 10px; padding-left: 20px; }
.welcome-msg li { margin: 5px 0; }

.message {
  display: flex;
  margin-bottom: 15px;
}
.message.user { flex-direction: row-reverse; }
.message .avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  flex-shrink: 0;
}
.message .content {
  max-width: 85%;
  padding: 10px 15px;
  border-radius: 12px;
  margin: 0 10px;
}
.message .content pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.6;
}
.message.user .content {
  background: #409eff;
  color: white;
  border-bottom-right-radius: 4px;
}
.message.assistant .content {
  background: white;
  border: 1px solid #e4e7ed;
  border-bottom-left-radius: 4px;
}

.user-text, .streaming-text {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-size: 14px;
  line-height: 1.6;
}

.cursor {
  animation: blink 1s infinite;
  color: #409eff;
}

@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}

.markdown-body { font-size: 14px; line-height: 1.6; }
.markdown-body h1, .markdown-body h2, .markdown-body h3 { margin-top: 16px; margin-bottom: 8px; font-weight: 600; }
.markdown-body p { margin: 8px 0; }
.markdown-body ul, .markdown-body ol { padding-left: 20px; margin: 8px 0; }
.markdown-body li { margin: 4px 0; }
.markdown-body code { background: #f5f5f5; padding: 2px 6px; border-radius: 4px; font-family: monospace; font-size: 13px; }
.markdown-body pre { background: #1e1e1e; color: #d4d4d4; padding: 12px; border-radius: 6px; overflow-x: auto; margin: 10px 0; }
.markdown-body pre code { background: transparent; padding: 0; color: inherit; }
.markdown-body table { border-collapse: collapse; width: 100%; margin: 10px 0; }
.markdown-body th, .markdown-body td { border: 1px solid #ddd; padding: 8px; text-align: left; }
.markdown-body th { background: #f5f5f5; font-weight: 600; }

.chat-input { margin-bottom: 10px; }
</style>
