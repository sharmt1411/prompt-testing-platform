<template>
  <div style="display: flex; flex-direction: column; height: 100%;">
    <!-- 顶部工具栏 -->
    <div class="page-header" style="gap: 12px; flex-wrap: wrap;">
      <h1 class="page-title">💬 对话测试</h1>
      <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
        <!-- 模型多选 -->
        <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
          <span style="font-size: 12px; color: var(--text-muted);">选择模型：</span>
          <label
            v-for="model in allModels"
            :key="model.id"
            style="display: flex; align-items: center; gap: 5px; cursor: pointer; font-size: 13px; padding: 4px 10px; border-radius: var(--radius-sm); transition: all 150ms;"
            :style="selectedModelIds.includes(model.id)
              ? 'background: var(--primary-glow); color: var(--primary-light);'
              : 'color: var(--text-secondary);'"
          >
            <input
              type="checkbox"
              :value="model.id"
              v-model="selectedModelIds"
              style="display: none;"
            />
            <div
              class="checkbox"
              :class="{ checked: selectedModelIds.includes(model.id) }"
            ></div>
            {{ model.name }}
          </label>
        </div>
        <button class="btn btn-secondary btn-sm" @click="clearAll" title="清空所有对话">🗑️ 清空</button>
        <button class="btn btn-primary btn-sm" @click="saveCurrentChat" title="保存为数据集">💾 保存</button>
      </div>
    </div>

    <!-- 无模型提示 -->
    <div v-if="allModels.length === 0" class="empty-state" style="flex: 1;">
      <div class="empty-icon">🤖</div>
      <div class="empty-title">暂无模型配置</div>
      <div class="empty-desc">请先在设置中添加 API Key 和模型配置</div>
      <router-link to="/settings" class="btn btn-primary" style="margin-top: 16px;">前往设置</router-link>
    </div>

    <!-- 未选择模型提示 -->
    <div v-else-if="selectedModelIds.length === 0" class="empty-state" style="flex: 1;">
      <div class="empty-icon">👆</div>
      <div class="empty-title">请选择模型</div>
      <div class="empty-desc">从上方选择一个或多个模型开始测试</div>
    </div>

    <!-- 对话区域 -->
    <template v-else>
      <div class="chat-columns">
        <div class="chat-column" v-for="modelId in selectedModelIds" :key="modelId">
          <!-- 列头 -->
          <div class="chat-column-header">
            <span class="chat-column-title">{{ getModelName(modelId) }}</span>
            <span class="badge badge-primary" style="font-size: 10px;">{{ getModelDetail(modelId) }}</span>
          </div>

          <!-- 消息列表 -->
          <div class="chat-messages" :ref="el => setMsgRef(modelId, el)">
            <div
              v-for="(msg, idx) in getMessages(modelId)"
              :key="idx"
              class="chat-message"
              :class="msg.role"
            >
              <div class="msg-role">
                <span>{{ roleLabels[msg.role] || msg.role }}</span>
                <div class="msg-actions">
                  <button class="btn-icon btn-sm" @click="editMessage(modelId, idx)" title="编辑" style="width: 24px; height: 24px; font-size: 11px;">✏️</button>
                  <button
                    v-if="msg.role === 'user'"
                    class="btn-icon btn-sm"
                    @click="regenerateFrom(modelId, idx)"
                    title="从此处重新生成"
                    style="width: 24px; height: 24px; font-size: 11px;"
                  >🔄</button>
                </div>
              </div>
              <div
                v-if="editingMsg && editingMsg.modelId === modelId && editingMsg.index === idx"
                style="margin-top: 6px;"
              >
                <textarea
                  class="form-textarea"
                  v-model="editingMsg.content"
                  rows="3"
                  style="min-height: 60px;"
                ></textarea>
                <div style="display: flex; gap: 6px; margin-top: 6px;">
                  <button class="btn btn-primary btn-sm" @click="saveEditMessage">保存</button>
                  <button class="btn btn-secondary btn-sm" @click="editingMsg = null">取消</button>
                </div>
              </div>
              <div v-else class="msg-content">{{ msg.content }}</div>

              <!-- 统计信息 -->
              <div class="msg-stats" v-if="msg.stats">
                <span class="stat-item">⏱️ 首token: {{ msg.stats.first_token_time }}s</span>
                <span class="stat-item">⏳ 总耗时: {{ msg.stats.total_time }}s</span>
                <span class="stat-item">📊 TPM: {{ msg.stats.tokens_per_minute }}</span>
              </div>
            </div>

            <!-- 正在生成的消息 -->
            <div v-if="isStreaming(modelId)" class="chat-message assistant">
              <div class="msg-role"><span>ASSISTANT</span></div>
              <div class="msg-content">
                {{ getStreamingContent(modelId) }}
                <span class="typing-indicator">
                  <span></span><span></span><span></span>
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input-area">
        <!-- System Prompt -->
        <div v-if="showSystemPrompt" style="margin-bottom: 10px;">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px;">
            <label class="form-label" style="margin: 0;">SYSTEM PROMPT</label>
            <button class="btn-icon btn-sm" @click="showSystemPrompt = false" style="width: 20px; height: 20px; font-size: 10px;">✕</button>
          </div>
          <textarea
            class="form-textarea"
            v-model="systemPrompt"
            placeholder="输入系统提示词..."
            rows="3"
          ></textarea>
        </div>
        <div class="chat-input-wrapper">
          <button
            v-if="!showSystemPrompt"
            class="btn-icon"
            @click="showSystemPrompt = true"
            title="设置 System Prompt"
            style="font-size: 14px;"
          >📋</button>
          <textarea
            class="chat-input"
            v-model="userInput"
            @keydown.enter.exact.prevent="sendMessage"
            placeholder="输入消息，Enter 发送..."
            rows="1"
          ></textarea>
          <button
            class="btn btn-primary"
            @click="sendMessage"
            :disabled="!userInput.trim() || anyStreaming"
          >
            {{ anyStreaming ? '生成中...' : '发送' }}
          </button>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick, inject } from 'vue'
import { api, streamChatSSE } from '../utils/api.js'

const showToast = inject('showToast')

const allModels = ref([])
const selectedModelIds = ref([])
const userInput = ref('')
const systemPrompt = ref('')
const showSystemPrompt = ref(false)

const roleLabels = { system: 'SYSTEM', user: 'USER', assistant: 'ASSISTANT' }

// 每个模型的独立对话状态
const chatStates = reactive({}) // { modelId: { messages: [], streaming: false, streamContent: '' } }

function ensureState(modelId) {
  if (!chatStates[modelId]) {
    chatStates[modelId] = { messages: [], streaming: false, streamContent: '' }
  }
  return chatStates[modelId]
}

function getMessages(modelId) { return ensureState(modelId).messages }
function isStreaming(modelId) { return ensureState(modelId).streaming }
function getStreamingContent(modelId) { return ensureState(modelId).streamContent }

const anyStreaming = computed(() => {
  return selectedModelIds.value.some(id => chatStates[id]?.streaming)
})

function getModelName(id) {
  return allModels.value.find(m => m.id === id)?.name || '未知模型'
}

function getModelDetail(id) {
  const m = allModels.value.find(m => m.id === id)
  return m ? m.model_name : ''
}

// 消息滚动
const msgRefs = {}
function setMsgRef(modelId, el) {
  if (el) msgRefs[modelId] = el
}

function scrollToBottom(modelId) {
  nextTick(() => {
    const el = msgRefs[modelId]
    if (el) el.scrollTop = el.scrollHeight
  })
}

// 发送消息
async function sendMessage() {
  const text = userInput.value.trim()
  if (!text || anyStreaming.value) return

  userInput.value = ''

  // 为每个选中的模型发送
  for (const modelId of selectedModelIds.value) {
    const state = ensureState(modelId)

    // 如果是第一条消息且有 system prompt，先添加
    if (state.messages.length === 0 && systemPrompt.value.trim()) {
      state.messages.push({ role: 'system', content: systemPrompt.value.trim() })
    }

    // 添加用户消息
    state.messages.push({ role: 'user', content: text })
    scrollToBottom(modelId)

    // 发起流式请求
    streamResponse(modelId)
  }
}

async function streamResponse(modelId) {
  const state = ensureState(modelId)
  state.streaming = true
  state.streamContent = ''

  const messages = state.messages.map(m => ({ role: m.role, content: m.content }))

  await streamChatSSE('/api/chat/send', { model_id: modelId, messages }, {
    onToken(token) {
      state.streamContent += token
      scrollToBottom(modelId)
    },
    onStats(stats) {
      // 将统计信息附加到最后的 assistant 消息
      state.messages.push({
        role: 'assistant',
        content: state.streamContent,
        stats,
      })
      state.streamContent = ''
      state.streaming = false
      scrollToBottom(modelId)
    },
    onDone() {
      if (state.streaming) {
        // 如果 stats 没来就结束了
        if (state.streamContent) {
          state.messages.push({
            role: 'assistant',
            content: state.streamContent,
          })
        }
        state.streamContent = ''
        state.streaming = false
        scrollToBottom(modelId)
      }
    },
    onError(err) {
      state.streaming = false
      state.streamContent = ''
      showToast(`${getModelName(modelId)}: ${err}`, 'error')
    },
  })
}

// 编辑消息
const editingMsg = ref(null)

function editMessage(modelId, index) {
  const msg = ensureState(modelId).messages[index]
  editingMsg.value = { modelId, index, content: msg.content }
}

function saveEditMessage() {
  if (!editingMsg.value) return
  const { modelId, index, content } = editingMsg.value
  ensureState(modelId).messages[index].content = content
  editingMsg.value = null
}

// 重新生成
async function regenerateFrom(modelId, index) {
  const state = ensureState(modelId)
  // 保留到指定位置的消息（包含当前 user 消息）
  const messagesUpTo = state.messages.slice(0, index + 1)
  state.messages = messagesUpTo
  await streamResponse(modelId)
}

// 清空对话
function clearAll() {
  for (const modelId of selectedModelIds.value) {
    ensureState(modelId).messages = []
    ensureState(modelId).streaming = false
    ensureState(modelId).streamContent = ''
  }
}

// 保存对话
async function saveCurrentChat() {
  try {
    for (const modelId of selectedModelIds.value) {
      const state = ensureState(modelId)
      if (state.messages.length === 0) continue
      await api.saveConversation({
        name: `${getModelName(modelId)} - ${new Date().toLocaleString()}`,
        model_id: modelId,
        messages: state.messages.map(m => ({ role: m.role, content: m.content })),
      })
    }
    showToast('对话已保存')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// 加载模型
onMounted(async () => {
  try {
    allModels.value = await api.getModels()
  } catch (e) {
    console.error(e)
  }
})
</script>
