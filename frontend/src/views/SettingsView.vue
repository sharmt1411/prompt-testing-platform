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
                <td>{{ key.name }} <span v-if="key.is_shared" class="badge badge-success" style="font-size: 10px; margin-left: 4px;">共享</span></td>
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
                <th>默认状态</th>
                <th>关闭参数</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="model in models" :key="model.id">
                <td style="font-weight: 500;">{{ model.name }} <span v-if="model.is_shared" class="badge badge-success" style="font-size: 10px; margin-left: 4px;">共享</span></td>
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
                  <span :class="thinkingDefaultBadgeClass(model.thinking_default)" style="font-size: 11px;">
                    {{ thinkingDefaultLabel(model.thinking_default) }}
                  </span>
                </td>
                <td>
                  <span :class="thinkingParamBadgeClass(model.thinking_off_param, 'off', model.thinking_default)" style="font-size: 11px;">
                    {{ thinkingParamLabel(model.thinking_off_param, 'off', model.thinking_default) }}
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
          <div class="form-group" v-if="isAdmin">
            <label class="form-label" style="display: flex; align-items: center; gap: 8px;">
              <input type="checkbox" v-model="keyForm.is_shared" />
              <span>全局共享 (所有用户均可使用该 API Key)</span>
            </label>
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
          <div class="form-group" v-if="isAdmin">
            <label class="form-label" style="display: flex; align-items: center; gap: 8px;">
              <input type="checkbox" v-model="modelForm.is_shared" />
              <span>全局共享 (所有用户均可使用该模型)</span>
            </label>
          </div>

          <!-- 思考参数兼容性检测区 -->
          <div style="border: 1px solid var(--border-color); border-radius: 8px; padding: 14px; background: var(--bg-tertiary); margin-top: 4px;">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;">
              <span style="font-size: 13px; font-weight: 600; color: var(--text-color);">🔬 思考参数兼容性</span>
              <button
                class="btn btn-sm"
                :class="canDetect ? 'btn-primary' : 'btn-secondary'"
                :disabled="!canDetect || detecting"
                @click="runDetection"
                :title="canDetect ? '向模型发送探测请求（会产生少量 Token 费用）' : '请先填写关联 API Key 和模型名称'"
              >
                <span v-if="detecting">⟳ 检测中...</span>
                <span v-else-if="detectDone">🔄 重新检测</span>
                <span v-else>🔍 检测</span>
              </button>
            </div>

            <!-- 费用提示 -->
            <div v-if="canDetect && !detectDone && !detecting" style="font-size: 11px; color: var(--text-muted); margin-bottom: 8px;">
              ⚠️ 检测将发送最多 3 次真实 API 请求，可能产生少量 Token 费用。
            </div>

            <!-- 检测步骤进度 -->
            <div v-if="detecting || detectDone" style="font-size: 12px; display: flex; flex-direction: column; gap: 4px; margin-bottom: 10px;">
              <div v-for="(step, i) in detectSteps" :key="i" style="display: flex; align-items: center; gap: 6px; color: var(--text-secondary);">
                <span style="width: 14px; text-align: center;">
                  <span v-if="step.status === 'done'">✓</span>
                  <span v-else-if="step.status === 'running'">⟳</span>
                  <span v-else-if="step.status === 'error'">✗</span>
                  <span v-else style="opacity: 0.4;">○</span>
                </span>
                <span :style="step.status === 'error' ? 'color: var(--danger);' : ''">
                  {{ step.label }}
                  <span v-if="step.detail" style="opacity: 0.7;">— {{ step.detail }}</span>
                </span>
              </div>
            </div>

            <!-- 检测结果 -->
            <div v-if="detectDone" style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px;">
              <div style="background: var(--bg-primary); border-radius: 6px; padding: 8px 12px;">
                <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 2px;">默认思考状态</div>
                <div style="font-size: 13px; font-weight: 600;" :style="thinkingDefaultColor(modelForm.thinking_default)">
                  {{ thinkingDefaultLabel(modelForm.thinking_default) }}
                </div>
              </div>
              <div style="background: var(--bg-primary); border-radius: 6px; padding: 8px 12px;">
                <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 2px;">关闭思考的参数格式</div>
                <div style="font-size: 13px; font-weight: 600;" :style="thinkingParamColor(modelForm.thinking_off_param, 'off', modelForm.thinking_default)">
                  {{ thinkingParamLabel(modelForm.thinking_off_param, 'off', modelForm.thinking_default) }}
                </div>
              </div>
              <div style="background: var(--bg-primary); border-radius: 6px; padding: 8px 12px; grid-column: 1 / -1;">
                <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 2px;">开启思考的参数格式</div>
                <div style="font-size: 13px; font-weight: 600;" :style="thinkingParamColor(modelForm.thinking_on_param, 'on', modelForm.thinking_default)">
                  {{ thinkingParamLabel(modelForm.thinking_on_param, 'on', modelForm.thinking_default) }}
                </div>
              </div>
            </div>

            <!-- 未检测提示 -->
            <div v-else-if="!detecting" style="font-size: 12px; color: var(--text-muted); text-align: center; padding: 8px 0;">
              {{ canDetect ? '点击「检测」按钮自动探测该模型的参数兼容情况' : '填写关联 API Key 和模型名称后可进行检测' }}
            </div>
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
import { ref, reactive, computed, onMounted, inject } from 'vue'
import { api } from '../utils/api.js'
import { jwtDecode } from 'jwt-decode'

const showToast = inject('showToast')

const isAdmin = computed(() => {
  const token = localStorage.getItem('token')
  if (!token) return false
  try {
    const decoded = jwtDecode(token)
    return decoded.role === 'admin'
  } catch (e) {
    return false
  }
})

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
const keyForm = reactive({ name: '', provider: 'openai', key: '', base_url: '', is_shared: false })

function closeKeyModal() {
  showKeyModal.value = false
  editingKey.value = null
  Object.assign(keyForm, { name: '', provider: 'openai', key: '', base_url: '', is_shared: false })
}

function editKey(key) {
  editingKey.value = key
  Object.assign(keyForm, { name: key.name, provider: key.provider, key: '', base_url: key.base_url || '', is_shared: !!key.is_shared })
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
  thinking_default: 'unknown', thinking_off_param: 'unknown', thinking_on_param: 'unknown', is_shared: false
})

// 检测相关状态
const detecting = ref(false)
const detectDone = ref(false)
const detectSteps = ref([
  { label: 'Step 1: 默认请求（无参数）', status: 'pending', detail: '' },
  { label: 'Step 2: 测试思考开关参数', status: 'pending', detail: '' },
  { label: 'Step 3: 备用参数格式', status: 'pending', detail: '' },
])

const canDetect = computed(() => !!modelForm.api_key_id && !!modelForm.model_name)

function closeModelModal() {
  showModelModal.value = false
  editingModel.value = null
  detecting.value = false
  detectDone.value = false
  detectSteps.value = [
    { label: 'Step 1: 默认请求（无参数）', status: 'pending', detail: '' },
    { label: 'Step 2: 测试思考开关参数', status: 'pending', detail: '' },
    { label: 'Step 3: 备用参数格式', status: 'pending', detail: '' },
  ]
  Object.assign(modelForm, {
    name: '', api_key_id: keys.value[0]?.id || '', api_format: 'openai_chat',
    model_name: '', temperature: 1.0, top_p: 1.0, thinking: false,
    thinking_default: 'unknown', thinking_off_param: 'unknown', thinking_on_param: 'unknown', is_shared: false
  })
}

function editModel(model) {
  editingModel.value = model
  detecting.value = false
  detectDone.value = model.thinking_default !== 'unknown'
  detectSteps.value = [
    { label: 'Step 1: 默认请求（无参数）', status: detectDone.value ? 'done' : 'pending', detail: '' },
    { label: 'Step 2: 测试思考开关参数', status: detectDone.value ? 'done' : 'pending', detail: '' },
    { label: 'Step 3: 备用参数格式', status: detectDone.value ? 'done' : 'pending', detail: '' },
  ]
  Object.assign(modelForm, {
    name: model.name, api_key_id: model.api_key_id, api_format: model.api_format,
    model_name: model.model_name, temperature: model.temperature,
    top_p: model.top_p, thinking: model.thinking,
    thinking_default: model.thinking_default || 'unknown',
    thinking_off_param: model.thinking_off_param || 'unknown',
    thinking_on_param: model.thinking_on_param || 'unknown',
    is_shared: !!model.is_shared
  })
  showModelModal.value = true
}

// 运行检测
async function runDetection() {
  detecting.value = true
  detectDone.value = false
  detectSteps.value = [
    { label: 'Step 1: 默认请求（无参数）', status: 'running', detail: '' },
    { label: 'Step 2: 测试思考开关参数', status: 'pending', detail: '' },
    { label: 'Step 3: 备用参数格式', status: 'pending', detail: '' },
  ]

  try {
    const result = await api.detectThinking({
      api_key_id: modelForm.api_key_id,
      model_name: modelForm.model_name,
    })

    // 更新表单结果
    modelForm.thinking_default = result.thinking_default
    modelForm.thinking_off_param = result.thinking_off_param
    modelForm.thinking_on_param = result.thinking_on_param

    // 更新步骤展示
    const d = result.details
    detectSteps.value[0].status = 'done'
    detectSteps.value[0].detail = `默认${result.thinking_default === 'on' ? '开启' : '关闭'}思考`

    if (d.step2) {
      detectSteps.value[1].status = d.step2.error ? 'error' : 'done'
      detectSteps.value[1].detail = d.step2.error || (d.step2.has_reasoning === false ? '关闭成功' : '无效或已默认关闭')
    } else {
      detectSteps.value[1].status = 'done'
      detectSteps.value[1].detail = '跳过（默认已关闭）'
    }

    if (d.step3) {
      detectSteps.value[2].status = d.step3.error ? 'error' : 'done'
      detectSteps.value[2].detail = d.step3.error || (d.step3.has_reasoning === false ? '备用参数有效' : '无效')
    } else {
      detectSteps.value[2].status = 'done'
      detectSteps.value[2].detail = '跳过'
    }

    detectDone.value = true
  } catch (e) {
    detectSteps.value[0].status = 'error'
    detectSteps.value[0].detail = e.message
    showToast('检测失败: ' + e.message, 'error')
  } finally {
    detecting.value = false
  }
}

// Helper 函数
function thinkingDefaultLabel(val) {
  return { on: '默认开启', off: '默认关闭', unknown: '未检测' }[val] || val
}
// val: 参数格式字段的值（thinking_off_param 或 thinking_on_param）
// direction: 'on' 表示此字段是「开启」参数，'off' 表示「关闭」参数
// thinkingDefault: 模型默认思考状态
function thinkingParamLabel(val, direction, thinkingDefault) {
  if (val === 'none') {
    // 如果「开启参数」且默认已开，说明不需发任何参数就是开的
    if (direction === 'on' && thinkingDefault === 'on') return '无需参数（默认已开启）'
    // 如果「关闭参数」且默认已关，说明不需发任何参数就是关的
    if (direction === 'off' && thinkingDefault === 'off') return '无需参数（默认已关闭）'
    // 其他情况：真正无法控制
    return '不支持控制（无法通过参数切换）'
  }
  return {
    thinking_object: 'thinking 对象格式',
    enable_thinking_bool: 'enable_thinking 布尔',
    unknown: '未检测',
  }[val] || val
}
function thinkingDefaultBadgeClass(val) {
  return val === 'on' ? 'badge badge-success' : val === 'off' ? 'badge' : 'badge badge-warning'
}
function thinkingParamBadgeClass(val, direction, thinkingDefault) {
  // 如果 none 实际上是「默认无需参数」，结果是好的
  if (val === 'none') {
    if ((direction === 'on' && thinkingDefault === 'on') || (direction === 'off' && thinkingDefault === 'off')) {
      return 'badge badge-success'
    }
    return 'badge badge-danger'
  }
  return val === 'unknown' ? 'badge badge-warning' : 'badge badge-success'
}
function thinkingDefaultColor(val) {
  return val === 'on' ? 'color: var(--success)' : val === 'off' ? 'color: var(--text-secondary)' : 'color: var(--text-muted)'
}
function thinkingParamColor(val, direction, thinkingDefault) {
  if (val === 'none') {
    if ((direction === 'on' && thinkingDefault === 'on') || (direction === 'off' && thinkingDefault === 'off')) {
      return 'color: var(--success)'
    }
    return 'color: var(--danger)'
  }
  return val === 'unknown' ? 'color: var(--text-muted)' : 'color: var(--success)'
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
