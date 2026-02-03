/**
 * 本地用户认证
 */
const API_BASE = 'http://localhost:8000/api/v1/auth'

const TOKEN_KEY = 'auth_token'
const USER_KEY = 'auth_user'
const ROLE_KEY = 'auth_role'

/**
 * 登录
 */
export async function login(username, password) {
  const res = await fetch(`${API_BASE}/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username, password })
  })
  
  const data = await res.json()
  
  if (!res.ok) {
    throw new Error(data.detail || '登录失败')
  }
  
  // 保存 token 和角色
  localStorage.setItem(TOKEN_KEY, data.token)
  localStorage.setItem(USER_KEY, data.username)
  localStorage.setItem(ROLE_KEY, data.role || 'user')
  
  return data
}

/**
 * 登出
 */
export async function logout() {
  const token = getToken()
  if (token) {
    try {
      await fetch(`${API_BASE}/logout`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      })
    } catch (e) {
      console.error('登出请求失败:', e)
    }
  }
  
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
  localStorage.removeItem(ROLE_KEY)
}

/**
 * 验证 token
 */
export async function verifyToken() {
  const token = getToken()
  if (!token) return false
  
  try {
    const res = await fetch(`${API_BASE}/verify`, {
      headers: { 'Authorization': `Bearer ${token}` }
    })
    
    if (res.ok) {
      const data = await res.json()
      localStorage.setItem(USER_KEY, data.username)
      localStorage.setItem(ROLE_KEY, data.role || 'user')
      return true
    }
    
    // Token 无效，清除
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
    localStorage.removeItem(ROLE_KEY)
    return false
  } catch (e) {
    return false
  }
}

/**
 * 获取 token
 */
export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

/**
 * 获取当前用户名
 */
export function getCurrentUser() {
  return localStorage.getItem(USER_KEY)
}

/**
 * 获取当前用户角色
 */
export function getCurrentRole() {
  return localStorage.getItem(ROLE_KEY) || 'user'
}

/**
 * 是否是管理员
 */
export function isAdmin() {
  return getCurrentRole() === 'admin'
}

/**
 * 检查是否已登录
 */
export function isLoggedIn() {
  return !!getToken()
}

/**
 * 修改密码
 */
export async function changePassword(oldPassword, newPassword) {
  const token = getToken()
  const res = await fetch(`${API_BASE}/change-password`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify({ old_password: oldPassword, new_password: newPassword })
  })
  
  const data = await res.json()
  if (!res.ok) {
    throw new Error(data.detail || '修改密码失败')
  }
  
  return data
}
