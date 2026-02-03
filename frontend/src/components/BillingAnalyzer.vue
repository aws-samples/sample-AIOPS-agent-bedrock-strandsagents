<template>
  <div class="billing-analyzer">
    <el-row :gutter="20">
      <!-- 左侧：账单概览 -->
      <el-col :span="14">
        <!-- 摘要卡片 -->
        <el-row :gutter="15" class="summary-cards">
          <el-col :span="6">
            <el-card shadow="hover">
              <el-statistic :title="locale === 'zh' ? '本月成本' : 'This Month'" :value="summary.current_month_cost" suffix="USD">
                <template #prefix>
                  <el-icon :color="summary.trend_percent > 0 ? '#f56c6c' : '#67c23a'">
                    <TrendCharts />
                  </el-icon>
                </template>
              </el-statistic>
              <div class="trend" :class="summary.trend_percent > 0 ? 'up' : 'down'">
                {{ summary.trend_percent > 0 ? '↑' : '↓' }} {{ Math.abs(summary.trend_percent) }}%
              </div>
            </el-card>
          </el-col>
          <el-col :span="6">
            <el-card shadow="hover">
              <el-statistic :title="locale === 'zh' ? '上月成本' : 'Last Month'" :value="summary.last_month_cost" suffix="USD" />
            </el-card>
          </el-col>
          <el-col :span="6">
            <el-card shadow="hover">
              <el-statistic :title="locale === 'zh' ? '预测成本' : 'Forecast'" :value="summary.forecast_cost" suffix="USD" />
            </el-card>
          </el-col>
          <el-col :span="6">
            <el-card shadow="hover">
              <el-button type="primary" @click="loadData" :loading="loading">
                <el-icon><Refresh /></el-icon> {{ t('common.refresh') }}
              </el-button>
            </el-card>
          </el-col>
        </el-row>

        <!-- 服务成本分布 -->
        <el-card class="chart-card">
          <template #header>
            <span>{{ locale === 'zh' ? '服务成本分布（最近30天）' : 'Service Cost Distribution (Last 30 Days)' }}</span>
          </template>
          <el-table :data="summary.top_services" stripe size="small" max-height="200">
            <el-table-column prop="service" :label="locale === 'zh' ? '服务' : 'Service'" />
            <el-table-column prop="cost" :label="locale === 'zh' ? '成本 (USD)' : 'Cost (USD)'" width="120">
              <template #default="{ row }">
                <span class="cost-value">{{ row.cost.toFixed(2) }}</span>
              </template>
            </el-table-column>
            <el-table-column :label="locale === 'zh' ? '占比' : 'Percent'" width="150">
              <template #default="{ row }">
                <el-progress 
                  :percentage="getServicePercent(row.cost)" 
                  :stroke-width="10"
                  :show-text="true"
                />
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- 日成本趋势 -->
        <el-card class="chart-card">
          <template #header>
            <span>{{ locale === 'zh' ? '日成本趋势（最近7天）' : 'Daily Cost Trend (Last 7 Days)' }}</span>
          </template>
          <div class="daily-chart">
            <div v-for="day in summary.daily_costs?.slice(-7)" :key="day.date" class="day-bar">
              <div class="bar" :style="{ height: getDayBarHeight(day.cost) + 'px' }"></div>
              <div class="label">{{ formatDate(day.date) }}</div>
              <div class="value">{{ day.cost.toFixed(1) }}</div>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：AI 对话 -->
      <el-col :span="10">
        <el-card class="chat-card">
          <template #header>
            <div class="chat-header">
              <span>💬 {{ t('billing.title') }}</span>
              <el-button size="small" @click="clearChat">{{ t('investigation.clearHistory') }}</el-button>
            </div>
          </template>
          
          <!-- 对话历史 -->
          <div class="chat-messages" ref="messagesRef">
            <div v-if="messages.length === 0" class="welcome-msg">
              <p>👋 {{ locale === 'zh' ? '你好！我是账单分析助手。' : 'Hello! I am Billing Analysis Assistant.' }}</p>
              <p>{{ locale === 'zh' ? '你可以问我：' : 'You can ask me:' }}</p>
              <ul>
                <li>{{ locale === 'zh' ? '分析一下我的账单' : 'Analyze my billing' }}</li>
                <li>{{ locale === 'zh' ? '哪些服务花费最多？' : 'Which services cost the most?' }}</li>
                <li>{{ locale === 'zh' ? '有什么优化建议？' : 'Any optimization suggestions?' }}</li>
                <li>{{ locale === 'zh' ? '预测下个月的成本' : 'Forecast next month cost' }}</li>
              </ul>
            </div>
            <div v-for="(msg, idx) in messages" :key="idx" 
                 :class="['message', msg.role]">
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
                <el-icon class="is-loading"><Loading /></el-icon> {{ locale === 'zh' ? '正在分析...' : 'Analyzing...' }}
              </div>
            </div>
          </div>

          <!-- 输入框 -->
          <div class="chat-input">
            <el-input 
              v-model="inputMessage" 
              :placeholder="t('billing.chatPlaceholder')"
              @keyup.enter="sendMessage"
              :disabled="chatLoading"
            >
              <template #append>
                <el-button @click="sendMessage" :loading="chatLoading">{{ t('investigation.send') }}</el-button>
              </template>
            </el-input>
          </div>

          <!-- 快捷问题 -->
          <div class="quick-questions">
            <el-tag 
              v-for="q in quickQuestions" 
              :key="q" 
              @click="askQuestion(q)"
              class="quick-tag"
            >
              {{ q }}
            </el-tag>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import { getBillingSummary, chatWithBilling, chatWithBillingStream, clearChatHistory } from '../api/billing'

const { t, locale } = useI18n()

marked.setOptions({ breaks: true, gfm: true })

function renderMarkdown(text) {
  if (!text) return ''
  return marked(text)
}

const loading = ref(false)
const chatLoading = ref(false)
const streamingContent = ref('')
const summary = reactive({
  current_month_cost: 0,
  last_month_cost: 0,
  trend_percent: 0,
  forecast_cost: 0,
  top_services: [],
  daily_costs: []
})
const messages = ref([])
const inputMessage = ref('')
const messagesRef = ref(null)

const quickQuestionsZh = ['分析账单', '优化建议', '成本预测', '哪个服务最贵']
const quickQuestionsEn = ['Analyze billing', 'Optimization tips', 'Cost forecast', 'Most expensive service']
const quickQuestions = computed(() => locale.value === 'zh' ? quickQuestionsZh : quickQuestionsEn)

async function loadData() {
  loading.value = true
  try {
    const data = await getBillingSummary()
    Object.assign(summary, data)
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    loading.value = false
  }
}

function getServicePercent(cost) {
  const total = summary.top_services.reduce((sum, s) => sum + s.cost, 0)
  return total > 0 ? Math.round(cost / total * 100) : 0
}

function getDayBarHeight(cost) {
  const maxCost = Math.max(...(summary.daily_costs?.map(d => d.cost) || [1]))
  return Math.max(20, (cost / maxCost) * 100)
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return `${d.getMonth() + 1}/${d.getDate()}`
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
    await chatWithBillingStream(
      msg,
      'default',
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
        messages.value[assistantMsgIndex].content = locale.value === 'zh' ? `分析失败: ${error}` : `Analysis failed: ${error}`
        messages.value[assistantMsgIndex].streaming = false
        chatLoading.value = false
      }
    )
  } catch (e) {
    messages.value[assistantMsgIndex].content = locale.value === 'zh' ? `错误: ${e.message}` : `Error: ${e.message}`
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
    await clearChatHistory()
    messages.value = []
    ElMessage.success(locale.value === 'zh' ? '对话已清除' : 'Chat cleared')
  } catch (e) {
    ElMessage.error(e.message)
  }
}

function scrollToBottom() {
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.billing-analyzer { padding: 20px; }
.summary-cards { margin-bottom: 20px; }
.summary-cards .el-card { text-align: center; }
.trend { font-size: 14px; margin-top: 5px; }
.trend.up { color: #f56c6c; }
.trend.down { color: #67c23a; }
.chart-card { margin-bottom: 20px; }
.cost-value { font-weight: bold; color: #409eff; }

.daily-chart {
  display: flex;
  justify-content: space-around;
  align-items: flex-end;
  height: 150px;
  padding: 10px;
}
.day-bar {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 50px;
}
.day-bar .bar {
  width: 30px;
  background: linear-gradient(180deg, #409eff, #79bbff);
  border-radius: 4px 4px 0 0;
  min-height: 20px;
}
.day-bar .label { font-size: 12px; color: #909399; margin-top: 5px; }
.day-bar .value { font-size: 11px; color: #606266; }

.chat-card { height: calc(100vh - 200px); display: flex; flex-direction: column; }
.chat-header { display: flex; justify-content: space-between; align-items: center; }
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-bottom: 10px;
  min-height: 300px;
  max-height: 400px;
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
  max-width: 80%;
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
.quick-questions { display: flex; flex-wrap: wrap; gap: 8px; }
.quick-tag { cursor: pointer; }
.quick-tag:hover { background: #409eff; color: white; }
</style>
