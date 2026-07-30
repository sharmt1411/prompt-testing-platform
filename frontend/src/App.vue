<template>
  <div class="app-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ collapsed: isSidebarCollapsed }" v-if="!isLoginRoute">
      <div class="sidebar-header" style="display: flex; align-items: center; justify-content: center;">
        <div class="sidebar-logo">
          <div class="logo-icon">⚡</div>
          <span v-show="!isSidebarCollapsed">Prompt Lab</span>
        </div>
      </div>
      <nav class="sidebar-nav">
        <router-link
          v-for="item in visibleNavItems"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          active-class="active"
        >
          <span class="nav-icon">{{ item.icon }}</span>
          <span v-show="!isSidebarCollapsed">{{ item.label }}</span>
        </router-link>
      </nav>
      <div style="padding: 12px 8px; border-top: 1px solid var(--border-color); display: flex; flex-direction: column; gap: 8px;">
        <div v-if="currentUser && currentUser.username" style="display: flex; align-items: center; justify-content: space-between; padding: 8px; border-radius: var(--radius-sm); background: var(--bg-secondary); margin-bottom: 4px;">
          <div style="display: flex; align-items: center; gap: 8px; overflow: hidden;">
            <div style="width: 24px; height: 24px; border-radius: 50%; background: var(--primary-color); color: white; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: bold; flex-shrink: 0;">
              {{ currentUser.username.charAt(0).toUpperCase() }}
            </div>
            <span v-show="!isSidebarCollapsed" style="font-size: 13px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{{ currentUser.username }}</span>
          </div>
          <div v-show="!isSidebarCollapsed" style="display: flex; gap: 4px;">
            <button @click="showPasswordModal = true" class="btn-icon" style="color: var(--text-color); font-size: 14px;" title="修改密码">🔑</button>
            <button @click="handleLogout" class="btn-icon" style="color: var(--danger); font-size: 14px;" title="退出登录">🚪</button>
          </div>
        </div>
        <div 
          @click="toggleTheme" 
          style="display: flex; align-items: center; justify-content: center; gap: 6px; padding: 8px; border-radius: var(--radius-sm); cursor: pointer; font-size: 12px; color: var(--text-secondary); transition: all 150ms; background: var(--bg-tertiary);" 
          class="theme-toggle-btn"
        >
          <span>{{ isDark ? '☀️' : '🌙' }}</span><span v-show="!isSidebarCollapsed">{{ isDark ? '切换亮色' : '切换暗色' }}</span>
        </div>
        <div 
          @click="isSidebarCollapsed = !isSidebarCollapsed" 
          style="display: flex; align-items: center; justify-content: center; gap: 6px; padding: 8px; border-radius: var(--radius-sm); cursor: pointer; font-size: 12px; color: var(--text-secondary); transition: all 150ms; background: var(--bg-tertiary);" 
          class="sidebar-toggle-btn"
        >
          <span>{{ isSidebarCollapsed ? '▶' : '◀' }}</span><span v-show="!isSidebarCollapsed">折叠菜单</span>
        </div>
        <div v-show="!isSidebarCollapsed" style="font-size: 11px; color: var(--text-muted); text-align: center;">
          Prompt Lab v0.1
        </div>
      </div>
    </aside>

    <!-- 主内容区 -->
    <main class="main-content" :style="isLoginRoute ? 'margin-left: 0;' : ''">
      <router-view v-slot="{ Component }">
        <keep-alive include="ChatView">
          <component :is="Component" />
        </keep-alive>
      </router-view>
      <!-- 修改密码 Modal -->
      <div class="modal-overlay" v-if="showPasswordModal" @click.self="closePasswordModal">
        <div class="modal">
          <div class="modal-header">
            <span class="modal-title">修改密码</span>
            <button class="btn-icon" @click="closePasswordModal">✕</button>
          </div>
          <form @submit.prevent="submitPasswordChange">
            <div class="modal-body">
              <div class="form-group">
                <label class="form-label">旧密码</label>
                <input class="form-input" type="password" v-model="pwdForm.old_password" required />
              </div>
              <div class="form-group">
                <label class="form-label">新密码</label>
                <input class="form-input" type="password" v-model="pwdForm.new_password" required />
              </div>
              <div class="form-group">
                <label class="form-label">确认新密码</label>
                <input class="form-input" type="password" v-model="pwdForm.confirm_password" required />
              </div>
            </div>
            <div class="modal-footer">
              <button type="button" class="btn btn-secondary" @click="closePasswordModal">取消</button>
              <button type="submit" class="btn btn-primary" :disabled="pwdLoading">确认修改</button>
            </div>
          </form>
        </div>
      </div>
    </main>

    <!-- Toast 通知 -->
    <div class="toast-container">
      <div
        v-for="(toast, i) in toasts"
        :key="i"
        class="toast"
        :class="`toast-${toast.type}`"
      >
        {{ toast.message }}
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, provide, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { jwtDecode } from 'jwt-decode'
import { api } from './utils/api.js'

const isSidebarCollapsed = ref(false)
const route = useRoute()
const router = useRouter()

const isLoginRoute = computed(() => route.path === '/login')

const currentUser = ref(null)

const navItems = [
  { path: '/', icon: '💬', label: '对话测试' },
  { path: '/eval', icon: '📊', label: '评测对比' },
  { path: '/datasets', icon: '📂', label: '数据集' },
  { path: '/history', icon: '🕐', label: '历史记录' },
  { path: '/settings', icon: '⚙️', label: '设置' },
  { path: '/users', icon: '👥', label: '用户管理', adminOnly: true },
]

const visibleNavItems = computed(() => {
  return navItems.filter(item => !item.adminOnly || (currentUser.value && currentUser.value.role === 'admin'))
})

function checkAuth() {
  const token = localStorage.getItem('token')
  if (token) {
    try {
      const decoded = jwtDecode(token)
      if (!decoded.username) {
        throw new Error('Invalid token structure')
      }
      currentUser.value = decoded
    } catch (e) {
      localStorage.removeItem('token')
      currentUser.value = null
      if (route.path !== '/login') {
        router.push('/login')
      }
    }
  } else {
    currentUser.value = null
  }
}

watch(() => route.path, () => {
  checkAuth()
})

function handleLogout() {
  localStorage.removeItem('token')
  currentUser.value = null
  router.push('/login')
}

// 修改密码相关
const showPasswordModal = ref(false)
const pwdLoading = ref(false)
const pwdForm = reactive({ old_password: '', new_password: '', confirm_password: '' })

function closePasswordModal() {
  showPasswordModal.value = false
  Object.assign(pwdForm, { old_password: '', new_password: '', confirm_password: '' })
}

async function submitPasswordChange() {
  if (pwdForm.new_password !== pwdForm.confirm_password) {
    showToast('两次输入的新密码不一致', 'error')
    return
  }
  pwdLoading.value = true
  try {
    await api.changePassword({
      old_password: pwdForm.old_password,
      new_password: pwdForm.new_password
    })
    showToast('密码修改成功，请重新登录')
    closePasswordModal()
    handleLogout()
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    pwdLoading.value = false
  }
}

// 主题切换
const isDark = ref(false)

function initTheme() {
  const saved = localStorage.getItem('prompt-lab-theme')
  if (saved === 'dark') {
    isDark.value = true
    document.documentElement.setAttribute('data-theme', 'dark')
  } else {
    isDark.value = false
    document.documentElement.removeAttribute('data-theme')
  }
}

function toggleTheme() {
  isDark.value = !isDark.value
  if (isDark.value) {
    document.documentElement.setAttribute('data-theme', 'dark')
    localStorage.setItem('prompt-lab-theme', 'dark')
  } else {
    document.documentElement.removeAttribute('data-theme')
    localStorage.setItem('prompt-lab-theme', 'light')
  }
}

onMounted(() => {
  initTheme()
  checkAuth()
})

// Toast 通知系统
const toasts = ref([])

function showToast(message, type = 'success', duration = 0) {
  const toast = { message, type }
  toasts.value.push(toast)
  const autoCloseDuration = duration || (type === 'error' ? 8000 : 3000)
  setTimeout(() => {
    const idx = toasts.value.indexOf(toast)
    if (idx > -1) toasts.value.splice(idx, 1)
  }, autoCloseDuration)
}

provide('showToast', showToast)
</script>
