<template>
  <div style="display: flex; flex-direction: column; height: 100%;">
    <div class="page-header">
      <h1 class="page-title">👥 用户管理</h1>
    </div>
    <div class="page-body">
      <div class="card" style="margin-bottom: 24px;">
        <div class="card-header">
          <span style="font-weight: 600;">用户列表</span>
          <button class="btn btn-primary btn-sm" @click="showModal = true">+ 添加用户</button>
        </div>
        <div class="card-body" style="padding: 0;">
          <table class="data-table" v-if="users.length > 0">
            <thead>
              <tr>
                <th>ID</th>
                <th>用户名</th>
                <th>角色</th>
                <th>创建时间</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in users" :key="user.id">
                <td style="font-family: monospace; font-size: 12px; color: var(--text-muted);">{{ user.id.slice(0, 8) }}...</td>
                <td style="font-weight: 500;">{{ user.username }}</td>
                <td>
                  <span :class="user.role === 'admin' ? 'badge badge-primary' : 'badge badge-secondary'">
                    {{ user.role }}
                  </span>
                </td>
                <td style="font-size: 12px; color: var(--text-muted);">{{ new Date(user.created_at).toLocaleString() }}</td>
                <td>
                  <div style="display: flex; gap: 6px;">
                    <button 
                      class="btn btn-danger btn-sm" 
                      @click="deleteUser(user.id)"
                      :disabled="user.role === 'admin'"
                      :title="user.role === 'admin' ? '无法删除管理员' : ''"
                    >
                      删除
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-else class="empty-state" style="padding: 32px;">
            <div class="empty-icon">👥</div>
            <div class="empty-title">暂无用户</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 添加用户 Modal -->
    <div class="modal-overlay" v-if="showModal" @click.self="closeModal">
      <div class="modal">
        <div class="modal-header">
          <span class="modal-title">添加新用户</span>
          <button class="btn-icon" @click="closeModal">✕</button>
        </div>
        <form @submit.prevent="saveUser">
          <div class="modal-body">
            <div class="form-group">
              <label class="form-label">用户名</label>
              <input class="form-input" v-model="form.username" placeholder="输入用户名" required />
            </div>
            <div class="form-group">
              <label class="form-label">密码</label>
              <input class="form-input" v-model="form.password" type="password" placeholder="输入密码" required />
            </div>
            <div class="form-group">
              <label class="form-label">角色</label>
              <select class="form-select" v-model="form.role">
                <option value="user">普通用户</option>
                <option value="admin">管理员</option>
              </select>
            </div>
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary" @click="closeModal">取消</button>
            <button type="submit" class="btn btn-primary" :disabled="loading">
              {{ loading ? '保存中...' : '添加' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, inject } from 'vue'
import { api } from '../utils/api.js'

const users = ref([])
const showModal = ref(false)
const loading = ref(false)
const showToast = inject('showToast')

const form = reactive({
  username: '',
  password: '',
  role: 'user'
})

function closeModal() {
  showModal.value = false
  Object.assign(form, { username: '', password: '', role: 'user' })
}

async function loadUsers() {
  try {
    users.value = await api.getUsers()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function saveUser() {
  if (!form.username || !form.password) return
  loading.value = true
  try {
    await api.createUser({ ...form })
    showToast('用户已添加')
    closeModal()
    await loadUsers()
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

async function deleteUser(id) {
  if (!confirm('确定删除此用户？其关联数据将无法访问。')) return
  try {
    await api.deleteUser(id)
    showToast('用户已删除')
    await loadUsers()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

onMounted(() => {
  loadUsers()
})
</script>
