<template>
  <div class="app-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ collapsed: isSidebarCollapsed }">
      <div class="sidebar-header" style="display: flex; align-items: center; justify-content: center;">
        <div class="sidebar-logo">
          <div class="logo-icon">⚡</div>
          <span v-show="!isSidebarCollapsed">Prompt Lab</span>
        </div>
      </div>
      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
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
    <main class="main-content">
      <router-view v-slot="{ Component }">
        <keep-alive include="ChatView">
          <component :is="Component" />
        </keep-alive>
      </router-view>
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
import { ref, provide, onMounted } from 'vue'

const isSidebarCollapsed = ref(false)

const navItems = [
  { path: '/', icon: '💬', label: '对话测试' },
  { path: '/eval', icon: '📊', label: '评测对比' },
  { path: '/datasets', icon: '📂', label: '数据集' },
  { path: '/history', icon: '🕐', label: '历史记录' },
  { path: '/settings', icon: '⚙️', label: '设置' },
]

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
