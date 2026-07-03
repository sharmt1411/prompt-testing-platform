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
        <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
          <button class="btn btn-sm" @click="showUnifiedConfig = !showUnifiedConfig" title="统一模型设置" :class="useUnifiedConfig ? 'btn-primary' : 'btn-secondary'">
            ⚙️ 统一设置 <span v-if="useUnifiedConfig" style="font-size: 10px;">(已开启)</span>
          </button>
          <button class="btn btn-secondary btn-sm" @click="openLoadDatasetModal" title="从数据集载入已有上下文">📂 载入</button>
          <button class="btn btn-secondary btn-sm" @click="clearAll" title="清空所有对话">🗑️ 清空</button>
          <button class="btn btn-primary btn-sm" @click="saveCurrentChat" title="保存为数据集">💾 保存</button>
        </div>
      </div>
    </div>

    <!-- 统一模型设置面板 -->
    <div v-if="showUnifiedConfig" style="padding: 16px 24px; background: var(--surface-color); border-bottom: 1px solid var(--border-color); display: flex; flex-direction: column; gap: 16px;">
      <div style="display: flex; align-items: center; justify-content: space-between;">
        <div style="font-weight: 600; color: var(--text-color); font-size: 14px;">统一覆盖所有测试模型的推理参数</div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <input type="checkbox" id="useUnified" v-model="useUnifiedConfig" />
          <label for="useUnified" style="margin: 0; cursor: pointer; font-size: 13px; font-weight: bold; color: var(--primary-color);">启用统一设置 (覆盖各模型独立配置)</label>
        </div>
      </div>
      
      <div v-if="useUnifiedConfig" style="display: flex; gap: 32px; flex-wrap: wrap; background: var(--bg-tertiary); padding: 16px; border-radius: var(--radius-md);">
        <div style="flex: 1; min-width: 200px;">
          <div style="display: flex; justify-content: space-between; margin-bottom: 8px; font-size: 13px; color: var(--text-secondary);">
            <span>温度 (Temperature)</span>
            <span style="font-weight: bold; color: var(--text-color);">{{ unifiedConfig.temperature }}</span>
          </div>
          <input type="range" v-model.number="unifiedConfig.temperature" min="0" max="2" step="0.1" style="width: 100%;" />
        </div>
        
        <div style="flex: 1; min-width: 200px;">
          <div style="display: flex; justify-content: space-between; margin-bottom: 8px; font-size: 13px; color: var(--text-secondary);">
            <span>Top-P</span>
            <span style="font-weight: bold; color: var(--text-color);">{{ unifiedConfig.top_p }}</span>
          </div>
          <input type="range" v-model.number="unifiedConfig.top_p" min="0" max="1" step="0.05" style="width: 100%;" />
        </div>
        
        <div style="flex: 1; min-width: 200px; display: flex; align-items: center; padding-top: 20px;">
          <div style="display: flex; align-items: center; justify-content: space-between; width: 100%; font-size: 14px; color: var(--text-secondary);">
            <span>开启思考模式 (Thinking)</span>
            <div class="toggle" :class="{ active: unifiedConfig.thinking }" @click="unifiedConfig.thinking = !unifiedConfig.thinking"></div>
          </div>
        </div>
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
          <div class="chat-column-header" style="justify-content: space-between;">
            <div>
              <span class="chat-column-title">{{ getModelName(modelId) }}</span>
              <span class="badge badge-primary" style="font-size: 10px; margin-left: 6px;">{{ getModelDetail(modelId) }}</span>
            </div>
            <div style="display: flex; gap: 6px;">
              <button class="btn-icon btn-sm" @click="openSaveToDataset(modelId)" title="存为数据集用例" style="font-size: 14px;">📥</button>
              <button class="btn-icon btn-sm" @click="ensureState(modelId).showConfig = !ensureState(modelId).showConfig" title="覆盖模型设置" style="font-size: 14px;">⚙️</button>
            </div>
          </div>

          <!-- 模型覆盖设置面板 -->
          <div v-if="ensureState(modelId).showConfig" style="padding: 12px; border-bottom: 1px solid var(--border-color); background: var(--bg-color); font-size: 12px;">
            <div style="margin-bottom: 10px;">
              <div style="display: flex; justify-content: space-between; margin-bottom: 4px; color: var(--text-secondary);">
                <span>温度 (Temperature)</span>
                <span>{{ ensureState(modelId).config.temperature }}</span>
              </div>
              <input type="range" v-model.number="ensureState(modelId).config.temperature" min="0" max="2" step="0.1" style="width: 100%;" />
            </div>
            <div style="margin-bottom: 10px;">
              <div style="display: flex; justify-content: space-between; margin-bottom: 4px; color: var(--text-secondary);">
                <span>Top-P</span>
                <span>{{ ensureState(modelId).config.top_p }}</span>
              </div>
              <input type="range" v-model.number="ensureState(modelId).config.top_p" min="0" max="1" step="0.05" style="width: 100%;" />
            </div>
            <div style="display: flex; align-items: center; justify-content: space-between; color: var(--text-secondary);">
              <span>思考模式 (Thinking)</span>
              <div class="toggle" :class="{ active: ensureState(modelId).config.thinking }" @click="ensureState(modelId).config.thinking = !ensureState(modelId).config.thinking"></div>
            </div>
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
                <div v-if="msg.role === 'assistant'" style="margin-bottom: 8px;">
                  <div style="font-size: 12px; color: var(--text-secondary); margin-bottom: 4px;">思考过程 (Reasoning Content):</div>
                  <textarea
                    class="form-textarea"
                    v-model="editingMsg.reasoning_content"
                    rows="2"
                    style="min-height: 40px; background: var(--bg-tertiary);"
                  ></textarea>
                </div>
                <div style="font-size: 12px; color: var(--text-secondary); margin-bottom: 4px;">{{ msg.role === 'assistant' ? '正式回复 (Content):' : '消息内容:' }}</div>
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
              <div v-else class="msg-content">
                <div v-if="msg.reasoning_content" style="padding: 10px; background: var(--bg-tertiary); border-left: 3px solid var(--primary-color); color: var(--text-secondary); margin-bottom: 8px; font-size: 13px; white-space: pre-wrap;">{{ msg.reasoning_content }}</div>
                {{ msg.content }}
              </div>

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
                <div v-if="getStreamingReasoningContent(modelId)" style="padding: 10px; background: var(--bg-tertiary); border-left: 3px solid var(--primary-color); color: var(--text-secondary); margin-bottom: 8px; font-size: 13px; white-space: pre-wrap;">{{ getStreamingReasoningContent(modelId) }}<span class="typing-indicator" v-if="!getStreamingContent(modelId)"><span></span><span></span><span></span></span></div>
                <template v-if="getStreamingContent(modelId) || !getStreamingReasoningContent(modelId)">
                  {{ getStreamingContent(modelId) }}
                  <span class="typing-indicator">
                    <span></span><span></span><span></span>
                  </span>
                </template>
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
        <!-- Variables -->
        <div v-if="showVariables" style="margin-bottom: 10px;">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px;">
            <label class="form-label" style="margin: 0;">变量 (VARIABLES) - JSON格式</label>
            <button class="btn-icon btn-sm" @click="showVariables = false" style="width: 20px; height: 20px; font-size: 10px;">✕</button>
          </div>
          <textarea
            class="form-textarea"
            v-model="variablesStr"
            placeholder="输入 JSON 格式变量，例如: {&#34;name&#34;: &#34;世界&#34;}"
            rows="3"
            style="font-family: monospace;"
          ></textarea>
        </div>
        <div class="chat-input-wrapper">
          <div style="display: flex; flex-direction: column; gap: 4px; padding-right: 8px; margin-right: 8px;">
            <button
              v-if="!showSystemPrompt"
              class="btn-icon"
              @click="showSystemPrompt = true"
              title="设置 System Prompt"
              style="font-size: 14px;"
            >📋</button>
            <button
              v-if="!showVariables"
              class="btn-icon"
              @click="showVariables = true"
              title="设置 变量(Variables)"
              style="font-size: 14px;"
            >🔣</button>
          </div>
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

    <!-- 保存历史记录弹窗 -->
    <div v-if="showSaveHistoryModal" class="modal-overlay">
      <div class="modal">
        <h3 style="margin-top: 0;">保存对话记录</h3>
        <div class="form-group">
          <label class="form-label">对话/样本名称</label>
          <input type="text" class="form-input" v-model="saveHistoryForm.name" placeholder="请输入名称" />
        </div>
        <div class="form-group" style="display: flex; align-items: center; gap: 8px;">
          <input type="checkbox" v-model="saveHistoryForm.saveToDataset" id="saveToDataset" />
          <label for="saveToDataset" style="margin: 0; font-size: 13px; cursor: pointer;">
            同时保存到数据集
          </label>
        </div>
        
        <template v-if="saveHistoryForm.saveToDataset">
          <div class="form-group">
            <label class="form-label">目标数据集</label>
            <select class="form-input" v-model="saveHistoryForm.datasetId">
              <option value="" disabled>请选择...</option>
              <option v-for="ds in allDatasets" :key="ds.id" :value="ds.id">{{ ds.name }}</option>
            </select>
          </div>
        </template>
        
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showSaveHistoryModal = false">取消</button>
          <button class="btn btn-primary" @click="confirmSaveHistory">保存</button>
        </div>
      </div>
    </div>

    <!-- 保存为数据集用例弹窗 -->
    <div v-if="showSaveDatasetModal" class="modal-overlay">
      <div class="modal">
        <h3 style="margin-top: 0;">保存为测试用例</h3>
        <div class="form-group">
          <label class="form-label">用例名称</label>
          <input type="text" class="form-input" v-model="saveDatasetForm.name" placeholder="选填，给这个用例起个名字" />
        </div>
        <div class="form-group">
          <label class="form-label">用例描述</label>
          <input type="text" class="form-input" v-model="saveDatasetForm.description" placeholder="选填，用例的描述" />
        </div>
        <div class="form-group">
          <label class="form-label">目标数据集</label>
          <select class="form-input" v-model="saveDatasetForm.datasetId">
            <option value="" disabled>请选择...</option>
            <option v-for="ds in allDatasets" :key="ds.id" :value="ds.id">{{ ds.name }}</option>
          </select>
        </div>
        <div class="form-group" style="display: flex; align-items: center; gap: 8px;">
          <input type="checkbox" v-model="saveDatasetForm.useLastAsExpected" id="useLastAsExpected" />
          <label for="useLastAsExpected" style="margin: 0; font-size: 13px; cursor: pointer;">
            将最后一条助手回复设为预期答案 (Expected Answer)
          </label>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showSaveDatasetModal = false">取消</button>
          <button class="btn btn-primary" @click="confirmSaveToDataset">保存</button>
        </div>
      </div>
    </div>

    <!-- 载入测试用例弹窗 -->
    <div v-if="showLoadDatasetModal" class="modal-overlay">
      <div class="modal">
        <h3 style="margin-top: 0;">从数据集载入用例</h3>
        <div class="form-group">
          <label class="form-label">选择数据集</label>
          <select class="form-input" v-model="loadDatasetForm.datasetId" @change="onLoadDatasetChange">
            <option value="" disabled>请选择数据集...</option>
            <option v-for="ds in allDatasets" :key="ds.id" :value="ds.id">{{ ds.name }}</option>
          </select>
        </div>
        <div class="form-group" v-if="loadDatasetForm.datasetId">
          <label class="form-label">选择用例</label>
          <select class="form-input" v-model="loadDatasetForm.itemId">
            <option value="" disabled>请选择用例...</option>
            <option v-for="(item, idx) in datasetItemsForLoad" :key="item.id" :value="item.id">
              #{{ idx + 1 }} {{ item.name || '未命名用例' }}
            </option>
          </select>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showLoadDatasetModal = false">取消</button>
          <button class="btn btn-primary" @click="confirmLoadDatasetItem">载入</button>
        </div>
      </div>
    </div>

    <!-- 同步对话记录弹窗 -->
    <div v-if="showSyncHistoryModal" class="modal-overlay">
      <div class="modal">
        <h3 style="margin-top: 0;">同步对话记录</h3>
        <div style="margin-bottom: 16px; font-size: 14px;">
          是否将当前已有的对话记录同步给新加入的模型 <b>{{ getModelName(syncHistoryForm.targetModelId) }}</b>？
        </div>
        <div class="form-group">
          <label class="form-label">选择数据源</label>
          <select class="form-input" v-model="syncHistoryForm.sourceModelId">
            <option v-for="source in syncSourceCandidates" :key="source.id" :value="source.id">
              {{ source.name }} ({{ source.msgCount }} 条消息)
            </option>
          </select>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showSyncHistoryModal = false">不同步</button>
          <button class="btn btn-primary" @click="confirmSyncHistory">同步</button>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick, inject, watch, onActivated } from 'vue'
import { api, streamChatSSE } from '../utils/api.js'

defineOptions({ name: 'ChatView' })

const showToast = inject('showToast')

const allModels = ref([])
const selectedModelIds = ref([])
const userInput = ref('')
const systemPrompt = ref('')
const showSystemPrompt = ref(false)
const showVariables = ref(false)
const variablesStr = ref('')

const showUnifiedConfig = ref(false)
const useUnifiedConfig = ref(false)
const unifiedConfig = reactive({
  temperature: 1.0,
  top_p: 1.0,
  thinking: false
})

function parseVariables() {
  const val = variablesStr.value.trim()
  if (!val) return {}
  try {
    return JSON.parse(val)
  } catch (e) {
    showToast('变量 JSON 格式错误', 'error')
    return null
  }
}

function renderTemplate(text, varsObj) {
  if (!text || !varsObj) return text;
  let res = text;
  for (const [k, v] of Object.entries(varsObj)) {
    res = res.replace(new RegExp(`\\{\\{${k}\\}\\}`, 'g'), String(v));
  }
  return res;
}

const roleLabels = { system: 'SYSTEM', user: 'USER', assistant: 'ASSISTANT' }

// 每个模型的独立对话状态
const chatStates = reactive({}) // { modelId: { messages: [], streaming: false, streamContent: '' } }

function ensureState(modelId) {
  if (!chatStates[modelId]) {
    const defaultModel = allModels.value.find(m => m.id === modelId)
    chatStates[modelId] = { 
      messages: [], 
      streaming: false, 
      streamContent: '',
      streamReasoningContent: '',
      showConfig: false,
      config: {
        temperature: defaultModel ? defaultModel.temperature : 1.0,
        top_p: defaultModel ? defaultModel.top_p : 1.0,
        thinking: defaultModel ? defaultModel.thinking : false,
      }
    }
  }
  return chatStates[modelId]
}

function getMessages(modelId) { return ensureState(modelId).messages }
function isStreaming(modelId) { return ensureState(modelId).streaming }
function getStreamingContent(modelId) { return ensureState(modelId).streamContent }
function getStreamingReasoningContent(modelId) { return ensureState(modelId).streamReasoningContent }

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
  const varsObj = parseVariables()
  if (varsObj === null) return // JSON 格式错误，终止发送
  
  state.streaming = true
  state.streamContent = ''
  state.streamReasoningContent = ''

  const messages = state.messages.map(m => ({ 
    role: m.role, 
    content: renderTemplate(m.content, varsObj),
    reasoning_content: m.reasoning_content || undefined
  }))

  const configSource = useUnifiedConfig.value ? unifiedConfig : state.config;

  await streamChatSSE('/api/chat/send', { 
    model_id: modelId, 
    messages,
    temperature: configSource.temperature,
    top_p: configSource.top_p,
    thinking: configSource.thinking
  }, {
    onReasoningToken(token) {
      state.streamReasoningContent += token
      scrollToBottom(modelId)
    },
    onToken(token) {
      state.streamContent += token
      scrollToBottom(modelId)
    },
    onStats(stats) {
      // 将统计信息附加到最后的 assistant 消息
      state.messages.push({
        role: 'assistant',
        content: state.streamContent,
        reasoning_content: state.streamReasoningContent,
        stats,
      })
      state.streamContent = ''
      state.streamReasoningContent = ''
      state.streaming = false
      scrollToBottom(modelId)
    },
    onDone() {
      if (state.streaming) {
        // 如果 stats 没来就结束了
        if (state.streamContent || state.streamReasoningContent) {
          state.messages.push({
            role: 'assistant',
            content: state.streamContent,
            reasoning_content: state.streamReasoningContent,
          })
        }
        state.streamContent = ''
        state.streamReasoningContent = ''
        state.streaming = false
        scrollToBottom(modelId)
      }
    },
    onError(err) {
      state.streaming = false
      state.streamContent = ''
      state.streamReasoningContent = ''
      showToast(`${getModelName(modelId)}: ${err}`, 'error')
    },
  })
}

// 编辑消息
const editingMsg = ref(null)

function editMessage(modelId, index) {
  const msg = ensureState(modelId).messages[index]
  editingMsg.value = { modelId, index, content: msg.content, reasoning_content: msg.reasoning_content || '' }
}

function saveEditMessage() {
  if (!editingMsg.value) return
  const { modelId, index, content, reasoning_content } = editingMsg.value
  const msg = ensureState(modelId).messages[index]
  msg.content = content
  if (msg.role === 'assistant') {
      msg.reasoning_content = reasoning_content
  }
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

// 保存对话相关逻辑
const showSaveHistoryModal = ref(false)
const saveHistoryForm = ref({
  name: '',
  saveToDataset: false,
  datasetId: ''
})

async function saveCurrentChat() {
  if (selectedModelIds.value.length === 0) {
    showToast('请先选择模型', 'error')
    return
  }
  let hasMessages = false
  for (const modelId of selectedModelIds.value) {
    if (ensureState(modelId).messages.length > 0) hasMessages = true
  }
  if (!hasMessages) {
    showToast('当前没有可保存的对话', 'error')
    return
  }
  
  saveHistoryForm.value = {
    name: '测试对话 ' + new Date().toLocaleString('zh-CN'),
    saveToDataset: false,
    datasetId: ''
  }
  try {
    allDatasets.value = await api.getDatasets()
    showSaveHistoryModal.value = true
  } catch(e) {
    showToast(e.message, 'error')
  }
}

async function confirmSaveHistory() {
  try {
    for (const modelId of selectedModelIds.value) {
      const state = ensureState(modelId)
      if (state.messages.length === 0) continue
      
      const convName = selectedModelIds.value.length > 1 
        ? `${saveHistoryForm.value.name} - ${getModelName(modelId)}`
        : saveHistoryForm.value.name
        
      await api.saveConversation({
        name: convName,
        model_id: modelId,
        messages: state.messages.map(m => ({ role: m.role, content: m.content })),
      })
      
      if (saveHistoryForm.value.saveToDataset && saveHistoryForm.value.datasetId) {
        await api.createDatasetItem(saveHistoryForm.value.datasetId, {
          name: convName,
          description: "",
          messages: state.messages.map(m => ({ role: m.role, content: m.content })),
          expected_answer: "",
          variables: parseVariables() || {}
        })
      }
    }
    showToast('保存成功')
    showSaveHistoryModal.value = false
  } catch(e) {
    showToast(e.message, 'error')
  }
}

// 保存为数据集用例逻辑
const allDatasets = ref([])
const showSaveDatasetModal = ref(false)
const saveDatasetForm = ref({ datasetId: '', useLastAsExpected: true, modelId: '', name: '', description: '' })

async function openSaveToDataset(modelId) {
  saveDatasetForm.value.modelId = modelId
  saveDatasetForm.value.datasetId = ''
  saveDatasetForm.value.useLastAsExpected = true
  saveDatasetForm.value.name = ''
  saveDatasetForm.value.description = ''
  try {
    allDatasets.value = await api.getDatasets()
    showSaveDatasetModal.value = true
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function confirmSaveToDataset() {
  if (!saveDatasetForm.value.datasetId) return showToast('请选择数据集', 'error')
  const state = ensureState(saveDatasetForm.value.modelId)
  if (state.messages.length === 0) return showToast('当前对话为空', 'error')

  let msgs = [...state.messages]
  let expected = ''
  
  // 提取纯文本内容，去掉 stats 等附加信息
  msgs = msgs.map(m => ({ role: m.role, content: m.content }))

  if (saveDatasetForm.value.useLastAsExpected && msgs[msgs.length - 1].role === 'assistant') {
    expected = msgs.pop().content
  }

  try {
    await api.createDatasetItem(saveDatasetForm.value.datasetId, {
      name: saveDatasetForm.value.name,
      description: saveDatasetForm.value.description,
      messages: msgs,
      expected_answer: expected,
      variables: {}
    })
    showToast('成功保存到数据集！')
    showSaveDatasetModal.value = false
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// ====== 载入用例逻辑 ======
const showLoadDatasetModal = ref(false)
const loadDatasetForm = ref({ datasetId: '', itemId: '' })
const datasetItemsForLoad = ref([])

async function openLoadDatasetModal() {
  loadDatasetForm.value = { datasetId: '', itemId: '' }
  datasetItemsForLoad.value = []
  try {
    allDatasets.value = await api.getDatasets()
    showLoadDatasetModal.value = true
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function onLoadDatasetChange() {
  loadDatasetForm.value.itemId = ''
  if (!loadDatasetForm.value.datasetId) return
  try {
    const detail = await api.getDataset(loadDatasetForm.value.datasetId)
    datasetItemsForLoad.value = detail.items || []
  } catch (e) {
    showToast(e.message, 'error')
  }
}

function confirmLoadDatasetItem() {
  const item = datasetItemsForLoad.value.find(i => i.id === loadDatasetForm.value.itemId)
  if (!item) return showToast('请选择用例', 'error')
  if (selectedModelIds.value.length === 0) return showToast('请先选择要测试的模型', 'error')

  // 回填 variables
  variablesStr.value = JSON.stringify(item.variables, null, 2)
  showVariables.value = Object.keys(item.variables).length > 0
  
  // 给每一个选中的模型同步 messages
  for (const modelId of selectedModelIds.value) {
    const state = ensureState(modelId)
    // 深拷贝 messages
    state.messages = JSON.parse(JSON.stringify(item.messages))
  }
  
  showLoadDatasetModal.value = false
  showToast('载入成功！')
}

// ====== 同步记录逻辑 ======
const showSyncHistoryModal = ref(false)
const syncHistoryForm = ref({ targetModelId: '', sourceModelId: '' })
const syncSourceCandidates = ref([])

watch(() => [...selectedModelIds.value], (newVal, oldVal) => {
  const added = newVal.find(id => !oldVal.includes(id))
  if (added) {
    // 检查其他旧选中的模型是否有聊天记录
    const activeWithHistory = oldVal
      .map(id => ({ id, name: getModelName(id), msgCount: ensureState(id).messages.length }))
      .filter(m => m.msgCount > 0)
    
    if (activeWithHistory.length > 0) {
      syncSourceCandidates.value = activeWithHistory
      syncHistoryForm.value = { 
        targetModelId: added, 
        sourceModelId: activeWithHistory[0].id 
      }
      showSyncHistoryModal.value = true
    }
  }
})

function confirmSyncHistory() {
  const targetId = syncHistoryForm.value.targetModelId
  const sourceId = syncHistoryForm.value.sourceModelId
  if (!targetId || !sourceId) return
  
  const sourceMsgs = ensureState(sourceId).messages
  ensureState(targetId).messages = JSON.parse(JSON.stringify(sourceMsgs))
  
  showSyncHistoryModal.value = false
  showToast('同步成功！')
}

// 加载模型
async function loadModels() {
  try {
    allModels.value = await api.getModels()
  } catch (e) {
    console.error(e)
  }
}

onMounted(loadModels)
onActivated(loadModels)
</script>
