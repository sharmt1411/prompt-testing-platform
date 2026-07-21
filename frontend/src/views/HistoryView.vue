<template>
  <div style="display: flex; flex-direction: column; height: 100%;">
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
            <div style="display: flex; gap: 8px; align-items: center;">
              <button class="btn btn-primary btn-sm" @click="openSaveToDataset">📥 保存到数据集</button>
              <button class="btn-icon" @click="viewingConv = null">✕</button>
            </div>
          </div>
          <div class="modal-body" style="max-height: 60vh; overflow-y: auto;">
            <div
              v-for="msg in viewingConv.messages"
              :key="msg.id"
              class="chat-message"
              :class="msg.role"
              style="margin-bottom: 10px;"
            >
              <div class="msg-role" style="display: flex; justify-content: space-between; align-items: center;">
                <span>{{ msg.role.toUpperCase() }}</span>
                <button class="btn-icon btn-sm" @click="deleteMsg(msg.id)" title="删除该消息" style="color: var(--danger); font-size: 14px;">🗑️</button>
              </div>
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

      <!-- 保存到数据集 Modal -->
      <div v-if="showSaveDatasetModal" class="modal-overlay" style="z-index: 1000;">
        <div class="modal">
          <h3 style="margin-top: 0;">保存到数据集</h3>
          <div class="form-group">
            <label class="form-label">目标数据集</label>
            <select class="form-input" v-model="saveDatasetForm.datasetId">
              <option value="" disabled>请选择...</option>
              <option v-for="ds in allDatasets" :key="ds.id" :value="ds.id">{{ ds.name }}</option>
            </select>
          </div>
          <div class="modal-actions">
            <button class="btn btn-secondary" @click="showSaveDatasetModal = false">取消</button>
            <button class="btn btn-primary" @click="confirmSaveToDataset">确认保存</button>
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

const allDatasets = ref([])
const showSaveDatasetModal = ref(false)
const saveDatasetForm = ref({
  datasetId: ''
})

async function openSaveToDataset() {
  saveDatasetForm.value = {
    datasetId: ''
  }
  try {
    allDatasets.value = await api.getDatasets()
    showSaveDatasetModal.value = true
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function confirmSaveToDataset() {
  if (!saveDatasetForm.value.datasetId) {
    showToast('请选择数据集', 'error')
    return
  }
  try {
    await api.createDatasetItem(saveDatasetForm.value.datasetId, {
      messages: viewingConv.value.messages.map(m => ({ role: m.role, content: m.content })),
      expected_answer: "",
      variables: {}
    })
    showToast('已成功保存到数据集')
    showSaveDatasetModal.value = false
  } catch (e) {
    showToast(e.message, 'error')
  }
}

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

async function deleteMsg(msgId) {
  if (!confirm('确定删除此条消息？')) return
  try {
    await api.deleteMessage(viewingConv.value.id, msgId)
    // 更新本地状态
    viewingConv.value.messages = viewingConv.value.messages.filter(m => m.id !== msgId)
    // 同步更新列表中的消息数量
    const conv = conversations.value.find(c => c.id === viewingConv.value.id)
    if (conv) {
      conv.message_count -= 1
    }
    showToast('消息已删除')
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
