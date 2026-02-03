<template>
  <div class="investigation-panel">
    <el-row :gutter="20">
      <!-- 左侧：区域选择和快捷操作 -->
      <el-col :span="6">
        <el-card class="control-card">
          <template #header>
            <span>🔍 {{ locale === 'zh' ? '调查设置' : 'Settings' }}</span>
          </template>
          
          <el-form label-position="top">
            <el-form-item :label="t('common.region')">
              <el-select v-model="selectedRegion" style="width: 100%">
                <el-option :label="locale === 'zh' ? '美东 (弗吉尼亚)' : 'US East (N. Virginia)'" value="us-east-1" />
                <el-option :label="locale === 'zh' ? '美西 (俄勒冈)' : 'US West (Oregon)'" value="us-west-2" />
                <el-option :label="locale === 'zh' ? '北京' : 'Beijing'" value="cn-north-1" />
                <el-option :label="locale === 'zh' ? '宁夏' : 'Ningxia'" value="cn-northwest-1" />
              </el-select>
            </el-form-item>
          </el-form>
          
          <el-divider>{{ t('investigation.suggestions') }}</el-divider>
          
          <div class="quick-actions">
            <el-button 
              v-for="action in quickActions" 
              :key="action.label"
              @click="askQuestion(action.prompt)"
              size="small"
              style="margin-bottom: 8px; width: 100%"
            >
              {{ action.label }}
            </el-button>
          </div>
        </el-card>
        
        <!-- 创建案例卡片 -->
        <el-card class="case-card">
          <template #header>
            <span>📋 {{ locale === 'zh' ? '创建案例' : 'Create Case' }}</span>
          </template>
          
          <el-form label-position="top" size="small">
            <el-form-item :label="t('case.subject')">
              <el-input v-model="caseSubject" :placeholder="t('case.subject')" />
            </el-form-item>
            <el-form-item :label="t('case.severity')">
              <el-select v-model="caseSeverity" style="width: 100%">
                <el-option :label="locale === 'zh' ? '低' : 'Low'" value="low" />
                <el-option :label="locale === 'zh' ? '普通' : 'Normal'" value="normal" />
                <el-option :label="locale === 'zh' ? '高' : 'High'" value="high" />
                <el-option :label="locale === 'zh' ? '紧急' : 'Urgent'" value="urgent" />
              </el-select>
            </el-form-item>
            <el-button 
              type="primary" 
              @click="createCase" 
              :loading="creatingCase"
              :disabled="!hasHistory || !caseSubject"
              style="width: 100%"
            >
              <el-icon><DocumentAdd /></el-icon> {{ locale === 'zh' ? '一键开启案例' : 'Create Case' }}
            </el-button>
          </el-form>
          
          <el-alert 
            v-if="!hasHistory" 
            type="info" 
            :closable="false"
            style="margin-top: 10px"
          >
            {{ locale === 'zh' ? '请先进行调查对话' : 'Please start investigation first' }}
          </el-alert>
        </el-card>
      </el-col>
      
      <!-- 右侧：对话界面 -->
      <el-col :span="18">
        <el-card class="chat-card">
          <template #header>
            <div class="chat-header">
              <span>💬 {{ t('investigation.title') }}</span>
              <el-button size="small" @click="clearChat">{{ t('investigation.clearHistory') }}</el-button>
            </div>
          </template>
          
          <!-- 对话历史 -->
          <div class="chat-messages" ref="messagesRef">
            <div v-if="messages.length === 0" class="welcome-msg">
              <p>👋 {{ locale === 'zh' ? '你好！我是 AWS 事件调查助手。' : 'Hello! I am AWS Investigation Assistant.' }}</p>
              <p>{{ locale === 'zh' ? '我可以帮你调查 AWS 资源问题，例如：' : 'I can help you investigate AWS resource issues, such as:' }}</p>
              <ul>
                <li>{{ locale === 'zh' ? '查看 EC2 实例状态和性能指标' : 'Check EC2 instance status and metrics' }}</li>
                <li>{{ locale === 'zh' ? '检查安全组配置' : 'Check security group configuration' }}</li>
                <li>{{ locale === 'zh' ? '分析 VPC 网络配置' : 'Analyze VPC network configuration' }}</li>
                <li>{{ locale === 'zh' ? '查看 RDS 数据库状态' : 'View RDS database status' }}</li>
                <li>{{ locale === 'zh' ? '检查 CloudWatch 告警' : 'Check CloudWatch alarms' }}</li>
                <li>{{ locale === 'zh' ? '查看 CloudTrail 事件' : 'View CloudTrail events' }}</li>
              </ul>
              <p>{{ locale === 'zh' ? '请描述你遇到的问题，我会帮你调查。' : 'Please describe your issue and I will help investigate.' }}</p>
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
                <el-icon class="is-loading"><Loading /></el-icon> {{ t('investigation.investigating') }}
              </div>
            </div>
          </div>
          
          <!-- 输入框 -->
          <div class="chat-input">
            <el-input 
              v-model="inputMessage" 
              :placeholder="t('investigation.placeholder')"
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
    
    <!-- 案例创建成功对话框 -->
    <el-dialog v-model="showCaseDialog" :title="locale === 'zh' ? '案例创建成功' : 'Case Created'" width="600px">
      <el-descriptions :column="1" border>
        <el-descriptions-item :label="t('case.subject')">{{ createdCase.subject }}</el-descriptions-item>
        <el-descriptions-item :label="t('case.severity')">{{ createdCase.severity }}</el-descriptions-item>
      </el-descriptions>
      <el-divider>{{ locale === 'zh' ? '调查摘要' : 'Investigation Summary' }}</el-divider>
      <div class="case-summary">
        <pre>{{ createdCase.summary }}</pre>
      </div>
      <template #footer>
        <el-button @click="showCaseDialog = false">{{ t('common.close') }}</el-button>
        <el-button type="primary" @click="copyCaseContent">{{ locale === 'zh' ? '复制内容' : 'Copy Content' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>


<script setup>
import { ref, computed, nextTick, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import { 
  chatWithInvestigation,
  chatWithInvestigationStream,
  clearInvestigationHistory, 
  createCaseFromInvestigation 
} from '../api/investigation'

const { t, locale } = useI18n()

// 配置 marked
marked.setOptions({
  breaks: true,
  gfm: true
})

const props = defineProps({
  initialContext: {
    type: Object,
    default: null
  }
})

// 渲染 Markdown
function renderMarkdown(text) {
  if (!text) return ''
  return marked(text)
}

const selectedRegion = ref('us-east-1')
const messages = ref([])
const inputMessage = ref('')
const chatLoading = ref(false)
const messagesRef = ref(null)
const sessionId = ref(`inv-${Date.now()}`)
const streamingContent = ref('')  // 流式输出内容

// 案例相关
const caseSubject = ref('')
const caseSeverity = ref('normal')
const creatingCase = ref(false)
const showCaseDialog = ref(false)
const createdCase = ref({})

const hasHistory = computed(() => messages.value.length > 0)

const quickActionsZh = [
  { label: '列出 EC2 实例', prompt: '列出所有 EC2 实例的状态' },
  { label: '检查告警状态', prompt: '检查当前有哪些 CloudWatch 告警处于 ALARM 状态' },
  { label: '查看 VPC 配置', prompt: '列出所有 VPC 及其基本信息' },
  { label: '检查安全组', prompt: '列出所有安全组' },
  { label: '查看 RDS 状态', prompt: '列出所有 RDS 实例的状态' },
  { label: '最近操作事件', prompt: '查看最近 24 小时的 CloudTrail 事件' }
]

const quickActionsEn = [
  { label: 'List EC2 Instances', prompt: 'List all EC2 instances status' },
  { label: 'Check Alarms', prompt: 'Check CloudWatch alarms in ALARM state' },
  { label: 'View VPC Config', prompt: 'List all VPCs and their basic info' },
  { label: 'Check Security Groups', prompt: 'List all security groups' },
  { label: 'View RDS Status', prompt: 'List all RDS instances status' },
  { label: 'Recent Events', prompt: 'View CloudTrail events in last 24 hours' }
]

const quickActions = computed(() => locale.value === 'zh' ? quickActionsZh : quickActionsEn)

async function sendMessage() {
  const msg = inputMessage.value.trim()
  if (!msg) return
  
  messages.value.push({ role: 'user', content: msg })
  inputMessage.value = ''
  chatLoading.value = true
  streamingContent.value = ''
  
  // 添加一个空的助手消息用于流式填充
  const assistantMsgIndex = messages.value.length
  messages.value.push({ role: 'assistant', content: '', streaming: true })
  
  await nextTick()
  scrollToBottom()
  
  try {
    await chatWithInvestigationStream(
      msg, 
      sessionId.value, 
      selectedRegion.value,
      locale.value,  // 传递当前语言
      // onChunk - 收到新内容
      (chunk) => {
        streamingContent.value += chunk
        messages.value[assistantMsgIndex].content = streamingContent.value
        scrollToBottom()
      },
      // onDone - 完成
      () => {
        messages.value[assistantMsgIndex].streaming = false
        chatLoading.value = false
        scrollToBottom()
      },
      // onError - 错误
      (error) => {
        messages.value[assistantMsgIndex].content = locale.value === 'zh' ? `调查失败: ${error}` : `Investigation failed: ${error}`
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
    await clearInvestigationHistory(sessionId.value)
    messages.value = []
    sessionId.value = `inv-${Date.now()}`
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

// 监听外部传入的上下文
watch(() => props.initialContext, async (newContext) => {
  if (newContext && newContext.message) {
    // 设置区域
    if (newContext.region) {
      selectedRegion.value = newContext.region
    }
    // 清除之前的对话
    messages.value = []
    sessionId.value = `inv-${Date.now()}`
    // 发送初始消息
    inputMessage.value = newContext.message
    await nextTick()
    sendMessage()
  }
}, { immediate: true })


async function createCase() {
  if (!caseSubject.value) {
    ElMessage.warning('请输入案例主题')
    return
  }
  
  creatingCase.value = true
  try {
    const result = await createCaseFromInvestigation(
      sessionId.value, 
      caseSubject.value, 
      caseSeverity.value
    )
    
    if (result.success) {
      createdCase.value = result.case_data
      showCaseDialog.value = true
      ElMessage.success(locale.value === 'zh' ? '案例创建成功' : 'Case created successfully')
    } else {
      ElMessage.error(locale.value === 'zh' ? '创建案例失败' : 'Failed to create case')
    }
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    creatingCase.value = false
  }
}

function copyCaseContent() {
  const content = createdCase.value.content || createdCase.value.summary
  navigator.clipboard.writeText(content).then(() => {
    ElMessage.success(locale.value === 'zh' ? '已复制到剪贴板' : 'Copied to clipboard')
  }).catch(() => {
    ElMessage.error(locale.value === 'zh' ? '复制失败' : 'Copy failed')
  })
}
</script>

<style scoped>
.investigation-panel { padding: 20px; }

.control-card { margin-bottom: 20px; }
.case-card { margin-top: 20px; }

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
.message .content .user-text {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-size: 14px;
  line-height: 1.6;
}
.message .content .streaming-text {
  white-space: pre-wrap;
  word-wrap: break-word;
  font-size: 14px;
  line-height: 1.6;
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

/* Markdown 样式 */
.markdown-body {
  font-size: 14px;
  line-height: 1.6;
}
.markdown-body h1, .markdown-body h2, .markdown-body h3, 
.markdown-body h4, .markdown-body h5, .markdown-body h6 {
  margin-top: 16px;
  margin-bottom: 8px;
  font-weight: 600;
  line-height: 1.25;
}
.markdown-body h1 { font-size: 1.5em; }
.markdown-body h2 { font-size: 1.3em; }
.markdown-body h3 { font-size: 1.15em; }
.markdown-body p { margin: 8px 0; }
.markdown-body ul, .markdown-body ol {
  padding-left: 20px;
  margin: 8px 0;
}
.markdown-body li { margin: 4px 0; }
.markdown-body code {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: 'Monaco', 'Menlo', monospace;
  font-size: 13px;
}
.markdown-body pre {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 12px;
  border-radius: 6px;
  overflow-x: auto;
  margin: 10px 0;
}
.markdown-body pre code {
  background: transparent;
  padding: 0;
  color: inherit;
}
.markdown-body table {
  border-collapse: collapse;
  width: 100%;
  margin: 10px 0;
}
.markdown-body th, .markdown-body td {
  border: 1px solid #ddd;
  padding: 8px;
  text-align: left;
}
.markdown-body th {
  background: #f5f5f5;
  font-weight: 600;
}
.markdown-body blockquote {
  border-left: 4px solid #409eff;
  padding-left: 12px;
  margin: 10px 0;
  color: #666;
}
.markdown-body hr {
  border: none;
  border-top: 1px solid #e4e7ed;
  margin: 16px 0;
}
.markdown-body strong { font-weight: 600; }
.markdown-body em { font-style: italic; }

.chat-input { margin-bottom: 10px; }

.case-summary {
  max-height: 300px;
  overflow-y: auto;
  background: #f5f7fa;
  padding: 15px;
  border-radius: 8px;
}
.case-summary pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  font-size: 13px;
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
</style>
