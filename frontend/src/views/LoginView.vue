<template>
  <div class="login-container">
    <div class="login-box card">
      <div class="login-header">
        <h2>👋 欢迎回来</h2>
        <p>登录以继续使用模型测试系统</p>
      </div>
      <form @submit.prevent="handleLogin" class="login-form">
        <div class="form-group">
          <label class="form-label">用户名</label>
          <input 
            type="text" 
            class="form-input" 
            v-model="username" 
            placeholder="输入用户名" 
            required 
          />
        </div>
        <div class="form-group">
          <label class="form-label">密码</label>
          <input 
            type="password" 
            class="form-input" 
            v-model="password" 
            placeholder="输入密码" 
            required 
          />
        </div>
        <button type="submit" class="btn btn-primary login-btn" :disabled="loading">
          <span v-if="loading">登录中...</span>
          <span v-else>登录</span>
        </button>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, inject } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../utils/api.js'

const username = ref('')
const password = ref('')
const loading = ref(false)
const router = useRouter()
const showToast = inject('showToast')

async function handleLogin() {
  if (!username.value || !password.value) return
  loading.value = true
  try {
    const res = await api.login({
      username: username.value,
      password: password.value
    })
    if (res.access_token) {
      localStorage.setItem('token', res.access_token)
      showToast('登录成功')
      router.push('/')
    }
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background-color: var(--bg-secondary);
}

.login-box {
  width: 100%;
  max-width: 360px;
  padding: 32px;
  background: var(--bg-primary);
  border-radius: 16px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.2);
}

.login-header {
  text-align: center;
  margin-bottom: 24px;
}

.login-header h2 {
  margin: 0 0 8px 0;
  font-size: 24px;
  color: var(--text-color);
}

.login-header p {
  margin: 0;
  font-size: 14px;
  color: var(--text-muted);
}

.login-btn {
  width: 100%;
  padding: 10px;
  font-size: 15px;
  margin-top: 12px;
}
</style>
