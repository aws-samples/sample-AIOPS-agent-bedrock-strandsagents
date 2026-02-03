/**
 * Cognito 认证封装
 */
import { CognitoUserPool, CognitoUser, AuthenticationDetails } from 'amazon-cognito-identity-js'

// Cognito 配置 - 从 localStorage 读取或使用默认值
function getConfig() {
  const saved = localStorage.getItem('cognito_config')
  if (saved) {
    return JSON.parse(saved)
  }
  return {
    userPoolId: '',  // 例如: cn-north-1_xxxxxxxx
    clientId: ''     // App Client ID
  }
}

function saveConfig(config) {
  localStorage.setItem('cognito_config', JSON.stringify(config))
}

function getUserPool() {
  const config = getConfig()
  if (!config.userPoolId || !config.clientId) {
    return null
  }
  return new CognitoUserPool({
    UserPoolId: config.userPoolId,
    ClientId: config.clientId
  })
}

/**
 * 登录
 */
export function login(username, password) {
  return new Promise((resolve, reject) => {
    const userPool = getUserPool()
    if (!userPool) {
      reject(new Error('请先配置 Cognito User Pool'))
      return
    }

    const cognitoUser = new CognitoUser({
      Username: username,
      Pool: userPool
    })

    const authDetails = new AuthenticationDetails({
      Username: username,
      Password: password
    })

    cognitoUser.authenticateUser(authDetails, {
      onSuccess: (result) => {
        resolve({
          success: true,
          username: username,
          token: result.getIdToken().getJwtToken()
        })
      },
      onFailure: (err) => {
        reject(err)
      },
      newPasswordRequired: (userAttributes) => {
        // 首次登录需要修改密码
        resolve({
          success: false,
          newPasswordRequired: true,
          cognitoUser: cognitoUser,
          userAttributes: userAttributes
        })
      }
    })
  })
}

/**
 * 完成新密码设置（首次登录）
 */
export function completeNewPassword(cognitoUser, newPassword) {
  return new Promise((resolve, reject) => {
    cognitoUser.completeNewPasswordChallenge(newPassword, {}, {
      onSuccess: (result) => {
        resolve({
          success: true,
          token: result.getIdToken().getJwtToken()
        })
      },
      onFailure: (err) => {
        reject(err)
      }
    })
  })
}

/**
 * 登出
 */
export function logout() {
  const userPool = getUserPool()
  if (userPool) {
    const currentUser = userPool.getCurrentUser()
    if (currentUser) {
      currentUser.signOut()
    }
  }
  localStorage.removeItem('cognito_user')
}

/**
 * 检查是否已登录
 */
export function isAuthenticated() {
  const userPool = getUserPool()
  if (!userPool) {
    return false
  }
  
  const currentUser = userPool.getCurrentUser()
  if (!currentUser) {
    return false
  }

  // 检查 session 是否有效
  return new Promise((resolve) => {
    currentUser.getSession((err, session) => {
      if (err || !session || !session.isValid()) {
        resolve(false)
      } else {
        resolve(true)
      }
    })
  })
}

/**
 * 获取当前用户名
 */
export function getCurrentUsername() {
  const userPool = getUserPool()
  if (!userPool) return null
  
  const currentUser = userPool.getCurrentUser()
  return currentUser ? currentUser.getUsername() : null
}

/**
 * 获取 Cognito 配置
 */
export function getCognitoConfig() {
  return getConfig()
}

/**
 * 保存 Cognito 配置
 */
export function saveCognitoConfig(userPoolId, clientId) {
  saveConfig({ userPoolId, clientId })
}

/**
 * 检查配置是否完整
 */
export function isConfigured() {
  const config = getConfig()
  return !!(config.userPoolId && config.clientId)
}
