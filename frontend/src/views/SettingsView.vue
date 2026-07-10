<template>
  <div style="display: flex; flex-direction: column; height: 100%;">
    <div class="page-header">
      <h1 class="page-title">⚙️ 设置</h1>
    </div>
    <div class="page-body">
      <!-- API Key 管理 -->
      <div class="card" style="margin-bottom: 24px;">
        <div class="card-header">
          <span style="font-weight: 600;">🔑 API Key 管理</span>
          <button class="btn btn-primary btn-sm" @click="showKeyModal = true">+ 添加 Key</button>
        </div>
        <div class="card-body" style="padding: 0;">
          <table class="data-table" v-if="keys.length > 0">
            <thead>
              <tr>
                <th>名称</th>
                <th>提供商</th>
                <th>Key</th>
                <th>Base URL</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="key in keys" :key="key.id">
                <td>{{ key.name }}</td>
                <td><span class="badge badge-primary">{{ key.provider }}</span></td>
                <td style="font-family: monospace; font-size: 12px;">{{ key.masked_key }}</td>
                <td style="font-size: 12px; color: var(--text-muted);">{{ key.base_url || '-' }}</td>
                <td>
                  <div style="display: flex; gap: 6px;">
                    <button class="btn btn-secondary btn-sm" @click="editKey(key)">编辑</button>
                    <button class="btn btn-danger btn-sm" @click="deleteKey(key.id)">删除</button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-else class="empty-state" style="padding: 32px;">
            <div class="empty-icon">🔑</div>
            <div class="empty-title">暂无 API Key</div>
            <div class="empty-desc">添加你的 LLM 提供商 API Key 开始使用</div>
          </div>
        </div>
      </div>

      <!-- 模型配置 -->
      <div class="card" style="margin-bottom: 24px;">
        <div class="card-header">
          <span style="font-weight: 600;">🤖 模型配置</span>
          <button class="btn btn-primary btn-sm" @click="showModelModal = true" :disabled="keys.length === 0">+ 添加模型</button>
        </div>
        <div class="card-body" style="padding: 0;">
          <table class="data-table" v-if="models.length > 0">
            <thead>
              <tr>
                <th>名称</th>
                <th>模型</th>
                <th>格式</th>
                <th>温度</th>
                <th>Top-P</th>
                <th>思考</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="model in models" :key="model.id">
                <td style="font-weight: 500;">{{ model.name }}</td>
                <td><span class="badge badge-primary">{{ model.model_name }}</span></td>
                <td>{{ formatMap[model.api_format] || model.api_format }}</td>
                <td>{{ model.temperature }}</td>
                <td>{{ model.top_p }}</td>
                <td>
                  <span :class="model.thinking ? 'badge badge-success' : 'badge'" style="font-size: 11px;">
                    {{ model.thinking ? '开' : '关' }}
                  </span>
                </td>
                <td>
                  <div style="display: flex; gap: 6px;">
                    <button class="btn btn-secondary btn-sm" @click="editModel(model)">编辑</button>
                    <button class="btn btn-danger btn-sm" @click="deleteModel(model.id)">删除</button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
          <div v-else class="empty-state" style="padding: 32px;">
            <div class="empty-icon">🤖</div>
            <div class="empty-title">暂无模型配置</div>
            <div class="empty-desc">{{ keys.length === 0 ? '请先添加 API Key' : '添加你要测试的模型' }}</div>
          </div>
        </div>
      </div>

      <!-- 全局设置 -->
      <div class="card">
        <div class="card-header">
          <span style="font-weight: 600;">🎛️ 全局设置</span>
        </div>
        <div class="card-body">
          <div class="form-group">
            <label class="form-label">相似度匹配阈值</label>
            <div style="display: flex; align-items: center; gap: 12px;">
              <input type="range" v-model.number="globalSettings.similarity_threshold" min="0" max="1" step="0.05" style="flex: 1;">
              <span style="font-size: 14px; font-weight: 600; color: var(--primary-light); min-width: 48px;">
                {{ (globalSettings.similarity_threshold * 100).toFixed(0) }}%
              </span>
            </div>
          </div>
          <button class="btn btn-primary" @click="saveSettings">保存设置</button>
        </div>
      </div>
    </div>

    <!-- API Key 编辑 Modal -->
    <div class="modal-overlay" v-if="showKeyModal" @click.self="closeKeyModal">
      <div class="modal">
        <div class="modal-header">
          <span class="modal-title">{{ editingKey ? '编辑 API Key' : '添加 API Key' }}</span>
          <button class="btn-icon" @click="closeKeyModal">✕</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label">名称</label>
            <input class="form-input" v-model="keyForm.name" placeholder="例如：OpenAI 主账号" />
          </div>
          <div class="form-group">
            <label class="form-label">提供商</label>
            <select class="form-select" v-model="keyForm.provider">
              <option value="openai">OpenAI</option>
              <option value="anthropic">Anthropic</option>
              <option value="gemini">Google Gemini</option>
              <option value="custom">自定义</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">API Key</label>
            <input class="form-input" v-model="keyForm.key" type="password" placeholder="sk-..." />
          </div>
          <div class="form-group">
            <label class="form-label">Base URL（可选）</label>
            <input class="form-input" v-model="keyForm.base_url" placeholder="https://api.openai.com/v1" />
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="closeKeyModal">取消</button>
          <button class="btn btn-primary" @click="saveKey">{{ editingKey ? '更新' : '添加' }}</button>
        </div>
      </div>
    </div>

    <!-- 模型配置 Modal -->
    <div class="modal-overlay" v-if="showModelModal" @click.self="closeModelModal">
      <div class="modal">
        <div class="modal-header">
          <span class="modal-title">{{ editingModel ? '编辑模型' : '添加模型' }}</span>
          <button class="btn-icon" @click="closeModelModal">✕</button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label">显示名称</label>
            <input class="form-input" v-model="modelForm.name" placeholder="例如：GPT-4o" />
          </div>
          <div class="form-group">
            <label class="form-label">关联 API Key</label>
            <select class="form-select" v-model="modelForm.api_key_id">
              <option v-for="key in keys" :key="key.id" :value="key.id">{{ key.name }} ({{ key.provider }})</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">API 格式</label>
            <select class="form-select" v-model="modelForm.api_format">
              <option value="openai_chat">OpenAI Chat</option>
              <option value="openai_response">OpenAI Response</option>
              <option value="gemini">Gemini</option>
              <option value="anthropic">Anthropic</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">模型名称</label>
            <input class="form-input" v-model="modelForm.model_name" placeholder="例如：gpt-4o, claude-sonnet-4-20250514" />
          </div>
          <div class="form-group">
            <label class="form-label">温度 ({{ modelForm.temperature }})</label>
            <input type="range" v-model.number="modelForm.temperature" min="0" max="2" step="0.1" />
          </div>
          <div class="form-group">
            <label class="form-label">Top-P ({{ modelForm.top_p }})</label>
            <input type="range" v-model.number="modelForm.top_p" min="0" max="1" step="0.05" />
          </div>
          <div class="form-group" style="display: flex; align-items: center; justify-content: space-between;">
            <label class="form-label" style="margin-bottom: 0;">思考模式</label>
            <div class="toggle" :class="{ active: modelForm.thinking }" @click="modelForm.thinking = !modelForm.thinking"></div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn btn-secondary" @click="closeModelModal">取消</button>
          <button class="btn btn-primary" @click="saveModel">{{ editingModel ? '更新' : '添加' }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, inject } from 'vue'
import { api } from '../utils/api.js'

const showToast = inject('showToast')

const keys = ref([])
const models = ref([])
const globalSettings = reactive({ similarity_threshold: 0.9 })

const formatMap = {
  openai_chat: 'OpenAI Chat',
  openai_response: 'OpenAI Response',
  gemini: 'Gemini',
  anthropic: 'Anthropic',
}

// API Key Modal
const showKeyModal = ref(false)
const editingKey = ref(null)
const keyForm = reactive({ name: '', provider: 'openai', key: '', base_url: '' })

function closeKeyModal() {
  showKeyModal.value = false
  editingKey.value = null
  Object.assign(keyForm, { name: '', provider: 'openai', key: '', base_url: '' })
}

function editKey(key) {
  editingKey.value = key
  Object.assign(keyForm, { name: key.name, provider: key.provider, key: '', base_url: key.base_url || '' })
  showKeyModal.value = true
}

async function saveKey() {
  try {
    const data = { ...keyForm }
    if (!data.base_url) data.base_url = null
    if (editingKey.value) {
      if (!data.key) delete data.key
      await api.updateKey(editingKey.value.id, data)
      showToast('API Key 已更新')
    } else {
      await api.createKey(data)
      showToast('API Key 已添加')
    }
    closeKeyModal()
    await loadKeys()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function deleteKey(id) {
  if (!confirm('确定删除此 API Key？关联的模型配置也将被删除。')) return
  try {
    await api.deleteKey(id)
    showToast('已删除')
    await loadKeys()
    await loadModels()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// Model Modal
const showModelModal = ref(false)
const editingModel = ref(null)
const modelForm = reactive({
  name: '', api_key_id: '', api_format: 'openai_chat',
  model_name: '', temperature: 1.0, top_p: 1.0, thinking: false,
})

function closeModelModal() {
  showModelModal.value = false
  editingModel.value = null
  Object.assign(modelForm, {
    name: '', api_key_id: keys.value[0]?.id || '', api_format: 'openai_chat',
    model_name: '', temperature: 1.0, top_p: 1.0, thinking: false,
  })
}

function editModel(model) {
  editingModel.value = model
  Object.assign(modelForm, {
    name: model.name, api_key_id: model.api_key_id, api_format: model.api_format,
    model_name: model.model_name, temperature: model.temperature,
    top_p: model.top_p, thinking: model.thinking,
  })
  showModelModal.value = true
}

async function saveModel() {
  try {
    if (editingModel.value) {
      await api.updateModel(editingModel.value.id, { ...modelForm })
      showToast('模型配置已更新')
    } else {
      await api.createModel({ ...modelForm })
      showToast('模型已添加')
    }
    closeModelModal()
    await loadModels()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function deleteModel(id) {
  if (!confirm('确定删除此模型配置？')) return
  try {
    await api.deleteModel(id)
    showToast('已删除')
    await loadModels()
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// Settings
async function saveSettings() {
  try {
    await api.updateSettings(globalSettings)
    showToast('设置已保存')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// Load data
async function loadKeys() {
  try { keys.value = await api.getKeys() } catch (e) { console.error(e) }
}

async function loadModels() {
  try { models.value = await api.getModels() } catch (e) { console.error(e) }
}

async function loadSettings() {
  try {
    const s = await api.getSettings()
    if (s.similarity_threshold) globalSettings.similarity_threshold = parseFloat(s.similarity_threshold)
  } catch (e) { console.error(e) }
}

onMounted(async () => {
  await Promise.all([loadKeys(), loadModels(), loadSettings()])
  if (keys.value.length > 0) modelForm.api_key_id = keys.value[0].id
})
</script>
