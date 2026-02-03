<template>
  <div class="system-config">
    <el-row :gutter="20">
      <el-col :span="16">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>🤖 {{ t('config.llm') }}</span>
              <el-button v-if="isAdminUser" type="primary" :loading="saving" @click="saveConfig">
                {{ t('config.saveConfig') }}
              </el-button>
              <el-tag v-else type="info">{{ locale === 'zh' ? '仅管理员可修改' : 'Admin only' }}</el-tag>
            </div>
          </template>
          
          <!-- 提供商选择 -->
          <el-form :label-width="locale === 'zh' ? '120px' : '140px'">
            <el-form-item :label="t('config.provider')">
              <el-radio-group v-model="config.provider" @change="onProviderChange">
                <el-radio-button v-for="p in providers" :key="p.id" :value="p.id">
                  {{ p.name }}
                </el-radio-button>
              </el-radio-group>
            </el-form-item>
            
            <el-divider />
            
            <!-- Bedrock 配置 -->
            <template v-if="config.provider === 'bedrock'">
              <el-alert type="info" :closable="false" style="margin-bottom: 20px">
                <template #title>{{ t('config.providers.bedrock') }}</template>
                {{ locale === 'zh' ? '使用 Global AWS 账号的 AK/SK，固定连接 us-east-1 区域。' : 'Use Global AWS AK/SK, fixed to us-east-1 region.' }}
              </el-alert>
              
              <el-form-item :label="t('config.accessKey')" required>
                <el-input v-model="config.bedrock.access_key" :placeholder="locale === 'zh' ? 'Global AWS Access Key（必填）' : 'Global AWS Access Key (required)'" :disabled="!isAdminUser" />
              </el-form-item>
              <el-form-item :label="t('config.secretKey')" required>
                <el-input v-model="config.bedrock.secret_key" type="password" :placeholder="locale === 'zh' ? 'Global AWS Secret Key（必填）' : 'Global AWS Secret Key (required)'" show-password :disabled="!isAdminUser" />
              </el-form-item>
              <el-form-item :label="t('config.model')">
                <el-select v-model="config.bedrock.model_id" style="width: 100%" :disabled="!isAdminUser">
                  <el-option v-for="m in currentProvider?.models" :key="m" :label="m" :value="m" />
                </el-select>
              </el-form-item>
              <el-form-item :label="t('common.region')">
                <el-tag>us-east-1 ({{ locale === 'zh' ? '固定' : 'Fixed' }})</el-tag>
              </el-form-item>
            </template>
            
            <!-- Ollama 配置 -->
            <template v-if="config.provider === 'ollama'">
              <el-alert type="info" :closable="false" style="margin-bottom: 20px">
                {{ locale === 'zh' ? '连接自部署的 Ollama 服务。确保 Ollama 服务已启动并可访问。' : 'Connect to self-hosted Ollama service. Ensure Ollama is running and accessible.' }}
              </el-alert>
              
              <el-form-item :label="t('config.host')">
                <el-input v-model="config.ollama.host" placeholder="http://localhost:11434" />
              </el-form-item>
              <el-form-item :label="t('config.model')">
                <el-select v-model="config.ollama.model" style="width: 100%" allow-create filterable>
                  <el-option v-for="m in currentProvider?.models" :key="m" :label="m" :value="m" />
                </el-select>
              </el-form-item>
            </template>
            
            <!-- 硅基流动配置 -->
            <template v-if="config.provider === 'siliconflow'">
              <el-alert type="info" :closable="false" style="margin-bottom: 20px">
                {{ locale === 'zh' ? '使用硅基流动 API 服务。需要在' : 'Use SiliconFlow API. Register at' }} <el-link href="https://siliconflow.cn" target="_blank">siliconflow.cn</el-link> {{ locale === 'zh' ? '注册获取 API Key。' : 'to get API Key.' }}
              </el-alert>
              
              <el-form-item :label="t('config.apiKey')">
                <el-input v-model="config.siliconflow.api_key" type="password" :placeholder="locale === 'zh' ? '输入 API Key' : 'Enter API Key'" show-password />
              </el-form-item>
              <el-form-item label="Base URL">
                <el-input v-model="config.siliconflow.base_url" placeholder="https://api.siliconflow.cn/v1" />
              </el-form-item>
              <el-form-item :label="t('config.model')">
                <el-select v-model="config.siliconflow.model" style="width: 100%" allow-create filterable>
                  <el-option v-for="m in currentProvider?.models" :key="m" :label="m" :value="m" />
                </el-select>
              </el-form-item>
            </template>
          </el-form>
        </el-card>
        
        <!-- 用户管理 -->
        <el-card style="margin-top: 20px">
          <template #header>
            <div class="card-header">
              <span>👤 {{ t('config.users') }}</span>
              <el-button v-if="isAdminUser" type="primary" size="small" @click="showAddUser = true">{{ t('config.addUser') }}</el-button>
            </div>
          </template>
          
          <!-- 修改密码 -->
          <el-form :label-width="locale === 'zh' ? '100px' : '130px'" style="margin-bottom: 20px">
            <el-divider content-position="left">{{ locale === 'zh' ? '修改我的密码' : 'Change My Password' }}</el-divider>
            <el-form-item :label="locale === 'zh' ? '旧密码' : 'Old Password'">
              <el-input v-model="passwordForm.oldPassword" type="password" show-password style="width: 300px" />
            </el-form-item>
            <el-form-item :label="locale === 'zh' ? '新密码' : 'New Password'">
              <el-input v-model="passwordForm.newPassword" type="password" show-password style="width: 300px" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="changingPassword" @click="handleChangePassword">
                {{ locale === 'zh' ? '修改密码' : 'Change Password' }}
              </el-button>
            </el-form-item>
          </el-form>
          
          <!-- 用户列表 -->
          <el-divider v-if="isAdminUser" content-position="left">{{ locale === 'zh' ? '用户列表' : 'User List' }}</el-divider>
          <el-table v-if="isAdminUser" :data="users" stripe size="small">
            <el-table-column prop="username" :label="t('config.username')" />
            <el-table-column prop="role" :label="t('config.role')" width="100">
              <template #default="{ row }">
                <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">
                  {{ row.role === 'admin' ? t('config.roles.admin') : t('config.roles.user') }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" :label="locale === 'zh' ? '创建时间' : 'Created At'" width="180">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
            <el-table-column :label="t('common.actions')" width="100">
              <template #default="{ row }">
                <el-button 
                  v-if="row.username !== 'admin'" 
                  type="danger" 
                  size="small" 
                  text
                  @click="handleDeleteUser(row.username)"
                >
                  {{ t('common.delete') }}
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      
      <el-col :span="8">
        <!-- 连接测试 -->
        <el-card>
          <template #header>{{ t('config.testConnection') }}</template>
          <div class="test-section">
            <el-button type="primary" :loading="testing" @click="testConnection">
              {{ t('config.testConnection') }}
            </el-button>
            <div v-if="testResult" :class="['test-result', testResult.success ? 'success' : 'error']">
              <el-icon v-if="testResult.success"><CircleCheck /></el-icon>
              <el-icon v-else><CircleClose /></el-icon>
              <span>{{ testResult.message || testResult.error }}</span>
            </div>
          </div>
        </el-card>
        
        <!-- 提供商说明 -->
        <el-card style="margin-top: 20px">
          <template #header>{{ currentProvider?.name }} {{ locale === 'zh' ? '说明' : 'Info' }}</template>
          <p class="provider-desc">{{ currentProvider?.description }}</p>
          <div class="provider-models">
            <div class="models-title">{{ locale === 'zh' ? '支持的模型：' : 'Supported Models:' }}</div>
            <el-tag v-for="m in currentProvider?.models" :key="m" size="small" style="margin: 2px">
              {{ m.split('/').pop() }}
            </el-tag>
          </div>
        </el-card>
        
        <!-- 当前配置状态 -->
        <el-card style="margin-top: 20px">
          <template #header>{{ locale === 'zh' ? '当前状态' : 'Current Status' }}</template>
          <div class="status-item">
            <span class="status-label">{{ t('config.provider') }}</span>
            <el-tag>{{ currentProvider?.name }}</el-tag>
          </div>
          <div class="status-item">
            <span class="status-label">{{ t('config.model') }}</span>
            <span class="status-value">{{ currentModelName }}</span>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 添加用户对话框 -->
    <el-dialog v-model="showAddUser" :title="t('config.addUser')" width="400px">
      <el-form :label-width="locale === 'zh' ? '80px' : '100px'">
        <el-form-item :label="t('config.username')">
          <el-input v-model="newUser.username" :placeholder="locale === 'zh' ? '请输入用户名' : 'Enter username'" />
        </el-form-item>
        <el-form-item :label="t('config.password')">
          <el-input v-model="newUser.password" type="password" :placeholder="locale === 'zh' ? '至少6位' : 'At least 6 chars'" show-password />
        </el-form-item>
        <el-form-item :label="t('config.role')">
          <el-select v-model="newUser.role">
            <el-option :label="t('config.roles.user')" value="user" />
            <el-option :label="t('config.roles.admin')" value="admin" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddUser = false">{{ t('common.cancel') }}</el-button>
        <el-button type="primary" :loading="addingUser" @click="handleAddUser">{{ t('common.confirm') }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getLLMConfig, updateLLMConfig, testLLMConnection, getLLMProviders } from '../api/config'
import { changePassword, getToken, isAdmin } from '../auth/auth'

const { t, locale } = useI18n()

const API_BASE = 'http://localhost:8000/api/v1/auth'

const providers = ref([])
const config = ref({
  provider: 'bedrock',
  bedrock: {
    access_key: '',
    secret_key: '',
    region: 'us-east-1',
    model_id: 'anthropic.claude-sonnet-4-20250514-v1:0'
  },
  ollama: {
    host: 'http://localhost:11434',
    model: 'llama3'
  },
  siliconflow: {
    api_key: '',
    base_url: 'https://api.siliconflow.cn/v1',
    model: 'Qwen/Qwen2.5-7B-Instruct'
  }
})

const saving = ref(false)
const testing = ref(false)
const testResult = ref(null)

// 用户管理
const users = ref([])
const showAddUser = ref(false)
const addingUser = ref(false)
const newUser = reactive({ username: '', password: '', role: 'user' })
const passwordForm = reactive({ oldPassword: '', newPassword: '' })
const changingPassword = ref(false)

// 是否是管理员
const isAdminUser = computed(() => isAdmin())

const currentProvider = computed(() => {
  return providers.value.find(p => p.id === config.value.provider)
})

const currentModelName = computed(() => {
  const p = config.value.provider
  if (p === 'bedrock') return config.value.bedrock.model_id
  if (p === 'ollama') return config.value.ollama.model
  if (p === 'siliconflow') return config.value.siliconflow.model
  return '-'
})

function formatTime(timeStr) {
  if (!timeStr) return '-'
  try {
    return new Date(timeStr).toLocaleString(locale.value === 'zh' ? 'zh-CN' : 'en-US')
  } catch {
    return timeStr
  }
}

async function loadConfig() {
  try {
    const [llmConfig, providerList] = await Promise.all([
      getLLMConfig(),
      getLLMProviders()
    ])
    providers.value = providerList
    config.value = llmConfig
  } catch (e) {
    console.error('加载配置失败', e)
  }
}

async function loadUsers() {
  try {
    const res = await fetch(`${API_BASE}/users`, {
      headers: { 'Authorization': `Bearer ${getToken()}` }
    })
    const data = await res.json()
    users.value = data.users || []
  } catch (e) {
    console.error('加载用户列表失败', e)
  }
}

function onProviderChange() {
  testResult.value = null
}

async function saveConfig() {
  saving.value = true
  try {
    await updateLLMConfig(config.value)
    ElMessage.success(locale.value === 'zh' ? '配置已保存' : 'Configuration saved')
  } catch (e) {
    ElMessage.error((locale.value === 'zh' ? '保存失败: ' : 'Save failed: ') + e.message)
  } finally {
    saving.value = false
  }
}

async function testConnection() {
  testing.value = true
  testResult.value = null
  try {
    await updateLLMConfig(config.value)
    testResult.value = await testLLMConnection()
  } catch (e) {
    testResult.value = { success: false, error: e.message }
  } finally {
    testing.value = false
  }
}

async function handleChangePassword() {
  if (!passwordForm.oldPassword || !passwordForm.newPassword) {
    ElMessage.warning(locale.value === 'zh' ? '请填写完整' : 'Please fill in all fields')
    return
  }
  if (passwordForm.newPassword.length < 6) {
    ElMessage.warning(locale.value === 'zh' ? '新密码至少6位' : 'Password must be at least 6 characters')
    return
  }
  
  changingPassword.value = true
  try {
    await changePassword(passwordForm.oldPassword, passwordForm.newPassword)
    ElMessage.success(locale.value === 'zh' ? '密码修改成功' : 'Password changed successfully')
    passwordForm.oldPassword = ''
    passwordForm.newPassword = ''
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    changingPassword.value = false
  }
}

async function handleAddUser() {
  if (!newUser.username || !newUser.password) {
    ElMessage.warning(locale.value === 'zh' ? '请填写完整' : 'Please fill in all fields')
    return
  }
  if (newUser.password.length < 6) {
    ElMessage.warning(locale.value === 'zh' ? '密码至少6位' : 'Password must be at least 6 characters')
    return
  }
  
  addingUser.value = true
  try {
    const res = await fetch(`${API_BASE}/users`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${getToken()}`
      },
      body: JSON.stringify(newUser)
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail)
    
    ElMessage.success(locale.value === 'zh' ? '用户添加成功' : 'User added successfully')
    showAddUser.value = false
    newUser.username = ''
    newUser.password = ''
    newUser.role = 'user'
    loadUsers()
  } catch (e) {
    ElMessage.error(e.message)
  } finally {
    addingUser.value = false
  }
}

async function handleDeleteUser(username) {
  try {
    await ElMessageBox.confirm(
      locale.value === 'zh' ? `确定删除用户 ${username}？` : `Delete user ${username}?`, 
      locale.value === 'zh' ? '确认删除' : 'Confirm Delete', 
      { type: 'warning' }
    )
    
    const res = await fetch(`${API_BASE}/users/${username}`, {
      method: 'DELETE',
      headers: { 'Authorization': `Bearer ${getToken()}` }
    })
    const data = await res.json()
    if (!res.ok) throw new Error(data.detail)
    
    ElMessage.success(locale.value === 'zh' ? '用户已删除' : 'User deleted')
    loadUsers()
  } catch (e) {
    if (e !== 'cancel') {
      ElMessage.error(e.message || (locale.value === 'zh' ? '删除失败' : 'Delete failed'))
    }
  }
}

onMounted(() => {
  loadConfig()
  loadUsers()
})
</script>

<style scoped>
.system-config {
  padding: 0;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.test-section {
  text-align: center;
}

.test-result {
  margin-top: 15px;
  padding: 10px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.test-result.success {
  background: #f0f9eb;
  color: #67c23a;
}

.test-result.error {
  background: #fef0f0;
  color: #f56c6c;
}

.provider-desc {
  font-size: 13px;
  color: #666;
  line-height: 1.6;
}

.provider-models {
  margin-top: 15px;
}

.models-title {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.status-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid #f0f0f0;
}

.status-item:last-child {
  border-bottom: none;
}

.status-label {
  color: #666;
  font-size: 13px;
}

.status-value {
  font-size: 12px;
  color: #333;
  font-family: monospace;
}
</style>
