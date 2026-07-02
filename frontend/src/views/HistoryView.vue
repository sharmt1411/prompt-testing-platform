<template>
  <div>
    <div class="page-header">
      <h1 class="page-title">🕐 历史记录</h1>
    </div>
    <div class="page-body">
      <div v-if="conversations.length === 0" class="empty-state">
        <div class="empty-icon">🕐</div>
        <div class="empty-title">暂无历史记录</div>
        <div class="empty-desc">在对话测试中保存的对话将显示在这里</div>
      </div>
      <div v-else style="display: flex; flex-direction: column; gap: 12px;">
        <div
          v-for="conv in conversations"
          :key="conv.id"
          class="card"
          style="cursor: pointer;"
          @click="viewConversation(conv)"
        >
          <div class="card-body" style="display: flex; align-items: center; justify-content: space-between; padding: 16px 20px;">
            <div>
              <div style="font-weight: 600; margin-bottom: 4px;">{{ conv.name }}</div>
              <div style="font-size: 12px; color: var(--text-muted);">
                {{ conv.message_count }} 条消息 · {{ formatDate(conv.created_at) }}
              </div>
            </div>
            <div style="display: flex; gap: 8px;">
              <button class="btn btn-danger btn-sm" @click.stop="deleteConv(conv.id)">删除</button>
            </div>
          </div>
        </div>
      </div>

      <!-- 对话详情 Modal -->
      <div class="modal-overlay" v-if="viewingConv" @click.self="viewingConv = null">
        <div class="modal" style="max-width: 700px; max-height: 80vh;">
          <div class="modal-header">
            <span class="modal-title">{{ viewingConv.name }}</span>
            <button class="btn-icon" @click="viewingConv = null">✕</button>
          </div>
          <div class="modal-body" style="max-height: 60vh; overflow-y: auto;">
            <div
              v-for="msg in viewingConv.messages"
              :key="msg.id"
              class="chat-message"
              :class="msg.role"
              style="margin-bottom: 10px;"
            >
              <div class="msg-role"><span>{{ msg.role.toUpperCase() }}</span></div>
              <div class="msg-content">{{ msg.content }}</div>
              <div class="msg-stats" v-if="msg.stats">
                <span class="stat-item">⏱️ {{ msg.stats.first_token_time }}s</span>
                <span class="stat-item">⏳ {{ msg.stats.total_time }}s</span>
                <span class="stat-item">📊 TPM: {{ msg.stats.tokens_per_minute }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, inject } from 'vue'
import { api } from '../utils/api.js'

const showToast = inject('showToast')
const conversations = ref([])
const viewingConv = ref(null)

function formatDate(iso) {
  return new Date(iso).toLocaleString('zh-CN')
}

async function viewConversation(conv) {
  try {
    viewingConv.value = await api.getConversation(conv.id)
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function deleteConv(id) {
  if (!confirm('确定删除此对话记录？')) return
  try {
    await api.deleteConversation(id)
    conversations.value = conversations.value.filter(c => c.id !== id)
    showToast('已删除')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

onMounted(async () => {
  try {
    conversations.value = await api.getConversations()
  } catch (e) {
    console.error(e)
  }
})
</script>
