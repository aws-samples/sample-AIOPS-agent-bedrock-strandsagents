<template>
  <div class="login-container">
    <el-card class="login-card">
      <template #header>
        <div class="login-header">
          <div class="lang-switch-login">
            <el-dropdown @command="changeLocale">
              <span class="lang-btn">
                🌐 {{ locale === 'zh' ? '中文' : 'EN' }}
              </span>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="zh">🇨🇳 中文</el-dropdown-item>
                  <el-dropdown-item command="en">🇺🇸 English</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
          <h2>{{ t('login.title') === 'Login' ? 'AI OPS Agent Assistant' : 'AI OPS Agent 助手' }}</h2>
          <p>{{ t('login.welcome') }}</p>
        </div>
      </template>

      <el-form @submit.prevent="handleLogin" :label-width="locale === 'zh' ? '80px' : '100px'">
        <el-form-item :label="t('login.username')">
          <el-input 
            v-model="username" 
            :placeholder="t('login.username')"
            :disabled="loading"
            @keyup.enter="handleLogin"
          />
        </el-form-item>
        <el-form-item :label="t('login.password')">
          <el-input 
            v-model="password" 
            type="password" 
            :placeholder="t('login.password')"
            :disabled="loading"
            show-password
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" native-type="submit" :loading="loading" style="width: 100%">
            {{ t('login.submit') }}
          </el-button>
        </el-form-item>
      </el-form>

      <div class="hint">
        {{ locale === 'zh' ? '默认账号: admin / admin123' : 'Default: admin / admin123' }}
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { login } from '../auth/auth'

const { t, locale } = useI18n()
const emit = defineEmits(['login-success'])

const username = ref('')
const password = ref('')
const loading = ref(false)

function changeLocale(lang) {
  locale.value = lang
  localStorage.setItem('locale', lang)
}

async function handleLogin() {
  if (!username.value || !password.value) {
    ElMessage.warning(locale.value === 'zh' ? '请输入用户名和密码' : 'Please enter username and password')
    return
  }

  loading.value = true
  try {
    const result = await login(username.value, password.value)
    ElMessage.success(locale.value === 'zh' ? '登录成功' : 'Login successful')
    emit('login-success', result.username)
  } catch (e) {
    ElMessage.error(e.message || (locale.value === 'zh' ? '登录失败' : 'Login failed'))
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.login-card {
  width: 400px;
}

.login-header {
  text-align: center;
  position: relative;
}

.lang-switch-login {
  position: absolute;
  top: -10px;
  right: -10px;
}

.lang-btn {
  cursor: pointer;
  font-size: 14px;
  color: #409eff;
}

.login-header h2 {
  margin: 0 0 10px 0;
  color: #303133;
}

.login-header p {
  margin: 0;
  color: #909399;
}

.hint {
  text-align: center;
  font-size: 12px;
  color: #909399;
  margin-top: 15px;
}
</style>
