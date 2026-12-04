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
                <th>开启参数</th>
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
                  <span :class="thinkingParamBadgeClass(model.thinking_on_param, 'on', model.thinking_default)" style="font-size: 11px;">
                    {{ thinkingParamLabel(model.thinking_on_param, 'on', model.thinking_default) }}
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
            <input class="form-input" v-model="keyForm.base_url" :placeholder="keyForm.provider === 'gemini' ? 'https://generativelanguage.googleapis.com/v1beta/interactions' : 'https://api.openai.com/v1'" />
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
            <select class="form-select" v-model="modelForm.api_key_id" @change="onModelKeyChange">
              <option v-for="key in keys" :key="key.id" :value="key.id">{{ key.name }} ({{ key.provider }})</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">API 格式</label>
            <select class="form-select" v-model="modelForm.api_format" @change="onModelFormatChange">
              <option value="openai_chat">OpenAI Chat</option>
              <option value="openai_response">OpenAI Response</option>
              <option value="gemini">Gemini (Interactions API)</option>
              <option value="gemini_legacy">Gemini (旧版 generateContent)</option>
              <option value="anthropic">Anthropic</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">模型名称</label>
            <input class="form-input" v-model="modelForm.model_name" placeholder="例如：gemini-4-hydrogen, gpt-4o, claude-sonnet-4-20250514" />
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

          <!-- 思考参数配置与兼容性检测区 -->
          <div style="border: 1px solid var(--border-color); border-radius: 8px; padding: 14px; background: var(--bg-tertiary); margin-top: 4px;">
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px;">
              <span style="font-size: 13px; font-weight: 600; color: var(--text-color);">🔬 思考参数配置与检测</span>
              <button
                type="button"
                class="btn btn-sm"
                :class="canDetect ? 'btn-primary' : 'btn-secondary'"
                :disabled="!canDetect || detecting"
                @click="runDetection"
                :title="canDetect ? '向模型发送探测请求（会产生少量 Token 费用）' : '请先填写关联 API Key 和模型名称'"
              >
                <span v-if="detecting">⟳ 检测中...</span>
                <span v-else-if="detectDone">🔄 重新检测</span>
                <span v-else>🔍 自动检测</span>
              </button>
            </div>

            <!-- 提示说明（按渠道展示不同说明） -->
            <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 10px; line-height: 1.5;">
              {{ thinkingChannelHint }}
            </div>

            <!-- 检测步骤进度 -->
            <div v-if="detecting || detectDone" style="font-size: 12px; display: flex; flex-direction: column; gap: 4px; margin-bottom: 12px; padding: 8px 10px; background: var(--bg-primary); border-radius: 6px; border: 1px solid var(--border-color);">
              <div v-for="(step, i) in detectSteps" :key="i" style="display: flex; align-items: center; gap: 6px; color: var(--text-secondary);">
                <span style="width: 14px; text-align: center;">
                  <span v-if="step.status === 'done'" style="color: var(--success);">✓</span>
                  <span v-else-if="step.status === 'running'" style="color: var(--primary-light);">⟳</span>
                  <span v-else-if="step.status === 'error'" style="color: var(--danger);">✗</span>
                  <span v-else style="opacity: 0.4;">○</span>
                </span>
                <span :style="step.status === 'error' ? 'color: var(--danger);' : ''">
                  {{ step.label }}
                  <span v-if="step.detail" style="opacity: 0.75;">— {{ step.detail }}</span>
                </span>
              </div>
            </div>

            <!-- 参数手动选择表单（按渠道动态过滤选项） -->
            <div style="display: flex; flex-direction: column; gap: 10px;">
              <div class="form-group" style="margin-bottom: 0;">
                <label class="form-label" style="font-size: 12px; margin-bottom: 4px;">默认思考状态</label>
                <select class="form-select" v-model="modelForm.thinking_default" style="font-size: 13px;">
                  <option value="unknown">未检测 / 未知 (unknown)</option>
                  <option value="on">默认开启 (on)</option>
                  <option value="off">默认关闭 (off)</option>
                </select>
              </div>

              <div class="form-group" style="margin-bottom: 0;">
                <label class="form-label" style="font-size: 12px; margin-bottom: 4px;">开启思考参数格式 (thinking_on_param)</label>
                <select class="form-select" v-model="modelForm.thinking_on_param" style="font-size: 13px;">
                  <option v-for="opt in thinkingOnOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
                </select>
              </div>

              <div class="form-group" style="margin-bottom: 0;">
                <label class="form-label" style="font-size: 12px; margin-bottom: 4px;">关闭思考参数格式 (thinking_off_param)</label>
                <select class="form-select" v-model="modelForm.thinking_off_param" style="font-size: 13px;">
                  <option v-for="opt in thinkingOffOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
                </select>
              </div>
            </div>
          </div>

          <!-- 自定义请求参数 (JSON) -->
          <div style="border: 1px solid var(--border-color); border-radius: 8px; padding: 14px; background: var(--bg-tertiary); margin-top: 12px;">
            <div style="font-size: 13px; font-weight: 600; color: var(--text-color); margin-bottom: 6px;">🧩 自定义请求参数（JSON，深度合并到请求体）</div>
            <div style="font-size: 11px; color: var(--text-muted); margin-bottom: 8px; line-height: 1.5;">
              可选。每次调用该模型时会自动深度合并到请求体（嵌套对象会递归合并，字段设为 <code>null</code> 可移除默认字段）。
            </div>
            <textarea
              class="form-textarea"
              v-model="modelForm.extra_params_text"
              :placeholder="extraParamsPlaceholder"
              rows="4"
              style="font-family: monospace; font-size: 12px; line-height: 1.5;"
            ></textarea>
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
  gemini: 'Gemini (Interactions)',
  gemini_legacy: 'Gemini (旧版)',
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
  thinking_default: 'unknown', thinking_off_param: 'unknown', thinking_on_param: 'unknown',
  extra_params_text: '',
  is_shared: false
})

const createInitialSteps = (done = false) => [
  { label: 'Step 1: 默认请求（无参数）', status: done ? 'done' : 'pending', detail: '' },
  { label: 'Step 2: 测试 thinking 对象格式', status: done ? 'done' : 'pending', detail: '' },
  { label: 'Step 3: 测试 enable_thinking 布尔格式', status: done ? 'done' : 'pending', detail: '' },
  { label: 'Step 4: 测试 chat_template_kwargs 格式', status: done ? 'done' : 'pending', detail: '' },
  { label: 'Step 5: 测试 reasoning 对象格式', status: done ? 'done' : 'pending', detail: '' },
]

// 检测相关状态
const detecting = ref(false)
const detectDone = ref(false)
const detectSteps = ref(createInitialSteps())

const canDetect = computed(() => !!modelForm.api_key_id && !!modelForm.model_name)

const thinkingChannelHint = computed(() => {
  if (modelForm.api_format === 'gemini' || modelForm.api_format === 'gemini_interactions') {
    return '💡 Gemini Interactions API 通过 generation_config.thinking_level 控制思考深度。Gemini 4 与 3.8 Flash 最低档为 low（不可完全关闭）；3.5/3.6 Flash/Lite 支持 minimal。'
  }
  if (modelForm.api_format === 'gemini_legacy') {
    return '💡 旧版 generateContent 接口不在此处自动下发思考参数，如需控制请在下方「自定义请求参数」中设置 generationConfig.thinkingConfig。'
  }
  if (modelForm.api_format === 'anthropic') {
    return '💡 Anthropic 渠道选择 thinking 对象格式后，开启思考将下发 {"thinking": {"type": "enabled", "budget_tokens": 4096}}，可通过下方自定义请求参数调整 budget_tokens。'
  }
  return '💡 可点击「自动检测」识别参数支持，也可手动选择 OpenAI 兼容的思考控制参数或 reasoning_effort。'
})

const thinkingOnOptions = computed(() => {
  if (modelForm.api_format === 'gemini' || modelForm.api_format === 'gemini_interactions') {
    return [
      { value: 'unknown', label: '模型默认档位（如 Hydrogen 默认 high）' },
      { value: 'low', label: 'thinking_level: low（最快、最少思考）' },
      { value: 'medium', label: 'thinking_level: medium（均衡）' },
      { value: 'high', label: 'thinking_level: high（深度推理）' },
      { value: 'xhigh', label: 'thinking_level: xhigh（最深推理，仅 Hydrogen / Neon）' },
    ]
  }
  if (modelForm.api_format === 'gemini_legacy') {
    return [
      { value: 'unknown', label: '不带控制参数（通过自定义请求参数设置）' },
      { value: 'none', label: '无需参数' },
    ]
  }
  if (modelForm.api_format === 'anthropic') {
    return [
      { value: 'unknown', label: '未配置（不带控制参数）' },
      { value: 'none', label: '无需参数 / 不支持' },
      { value: 'thinking_object', label: 'thinking 对象格式 ({"thinking": {"type": "enabled", "budget_tokens": 4096}})' },
    ]
  }
  return [
    { value: 'unknown', label: '未配置 / 未检测 (不带控制参数)' },
    { value: 'none', label: '无需参数 / 不支持 (不带控制参数)' },
    { value: 'thinking_object', label: 'thinking 对象格式 ({"thinking": {"type": "enabled"}})' },
    { value: 'enable_thinking_bool', label: 'enable_thinking 布尔 ({"enable_thinking": true})' },
    { value: 'chat_template_kwargs', label: 'chat_template_kwargs ({"chat_template_kwargs": {"enable_thinking": true}})' },
    { value: 'reasoning_object', label: 'reasoning 对象格式 ({"reasoning": {"enabled": true}})' },
    { value: 'reasoning_effort_low', label: 'reasoning_effort: low' },
    { value: 'reasoning_effort_medium', label: 'reasoning_effort: medium' },
    { value: 'reasoning_effort_high', label: 'reasoning_effort: high' },
  ]
})

const thinkingOffOptions = computed(() => {
  if (modelForm.api_format === 'gemini' || modelForm.api_format === 'gemini_interactions') {
    return [
      { value: 'unknown', label: '自动最低档（Gemini 4 自动 low / 3.5-3.6 自动 minimal）' },
      { value: 'minimal', label: 'thinking_level: minimal（仅 3.5/3.6 Flash/Lite）' },
      { value: 'low', label: 'thinking_level: low（Gemini 4 最低档）' },
      { value: 'medium', label: 'thinking_level: medium' },
    ]
  }
  if (modelForm.api_format === 'gemini_legacy') {
    return [
      { value: 'unknown', label: '不带控制参数（通过自定义请求参数设置）' },
      { value: 'none', label: '无需参数' },
    ]
  }
  if (modelForm.api_format === 'anthropic') {
    return [
      { value: 'unknown', label: '未配置（不带控制参数）' },
      { value: 'none', label: '无需参数 / 不支持' },
      { value: 'thinking_object', label: 'thinking 对象格式 ({"thinking": {"type": "disabled"}})' },
    ]
  }
  return [
    { value: 'unknown', label: '未配置 / 未检测 (不带控制参数)' },
    { value: 'none', label: '无需参数 / 不支持 (不带控制参数)' },
    { value: 'thinking_object', label: 'thinking 对象格式 ({"thinking": {"type": "disabled"}})' },
    { value: 'enable_thinking_bool', label: 'enable_thinking 布尔 ({"enable_thinking": false})' },
    { value: 'chat_template_kwargs', label: 'chat_template_kwargs ({"chat_template_kwargs": {"enable_thinking": false}})' },
    { value: 'reasoning_object', label: 'reasoning 对象格式 ({"reasoning": {"enabled": false}})' },
    { value: 'reasoning_effort_low', label: 'reasoning_effort: low' },
  ]
})

const extraParamsPlaceholder = computed(() => {
  if (modelForm.api_format === 'gemini' || modelForm.api_format === 'gemini_interactions') {
    return '例如：\n{\n  "generation_config": {\n    "thinking_level": "medium",\n    "max_output_tokens": 8192\n  }\n}'
  }
  if (modelForm.api_format === 'anthropic') {
    return '例如：\n{\n  "max_tokens": 8192,\n  "thinking": {"type": "enabled", "budget_tokens": 4096}\n}'
  }
  return '例如：\n{\n  "reasoning_effort": "high",\n  "max_tokens": 4096\n}'
})

function onModelFormatChange() {
  const validOn = thinkingOnOptions.value.map(o => o.value)
  const validOff = thinkingOffOptions.value.map(o => o.value)
  if (!validOn.includes(modelForm.thinking_on_param)) {
    modelForm.thinking_on_param = 'unknown'
  }
  if (!validOff.includes(modelForm.thinking_off_param)) {
    modelForm.thinking_off_param = 'unknown'
  }
}

function onModelKeyChange() {
  const selectedKey = keys.value.find(k => k.id === modelForm.api_key_id)
  if (!selectedKey) return
  if (selectedKey.provider === 'gemini') {
    modelForm.api_format = 'gemini'
  } else if (selectedKey.provider === 'anthropic') {
    modelForm.api_format = 'anthropic'
  } else if (selectedKey.provider === 'openai') {
    modelForm.api_format = 'openai_chat'
  }
  onModelFormatChange()
}

function closeModelModal() {
  showModelModal.value = false
  editingModel.value = null
  detecting.value = false
  detectDone.value = false
  detectSteps.value = createInitialSteps()
  Object.assign(modelForm, {
    name: '', api_key_id: keys.value[0]?.id || '', api_format: 'openai_chat',
    model_name: '', temperature: 1.0, top_p: 1.0, thinking: false,
    thinking_default: 'unknown', thinking_off_param: 'unknown', thinking_on_param: 'unknown',
    extra_params_text: '',
    is_shared: false
  })
}

function editModel(model) {
  editingModel.value = model
  detecting.value = false
  detectDone.value = model.thinking_default !== 'unknown'
  detectSteps.value = createInitialSteps(detectDone.value)
  const hasExtra = model.extra_params && Object.keys(model.extra_params).length > 0
  Object.assign(modelForm, {
    name: model.name, api_key_id: model.api_key_id, api_format: model.api_format,
    model_name: model.model_name, temperature: model.temperature,
    top_p: model.top_p, thinking: model.thinking,
    thinking_default: model.thinking_default || 'unknown',
    thinking_off_param: model.thinking_off_param || 'unknown',
    thinking_on_param: model.thinking_on_param || 'unknown',
    extra_params_text: hasExtra ? JSON.stringify(model.extra_params, null, 2) : '',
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
    { label: 'Step 2: 测试 thinking 对象格式', status: 'pending', detail: '' },
    { label: 'Step 3: 测试 enable_thinking 布尔格式', status: 'pending', detail: '' },
    { label: 'Step 4: 测试 chat_template_kwargs 格式', status: 'pending', detail: '' },
    { label: 'Step 5: 测试 reasoning 对象格式', status: 'pending', detail: '' },
  ]

  try {
    const result = await api.detectThinking({
      api_key_id: modelForm.api_key_id,
      model_name: modelForm.model_name,
      api_format: modelForm.api_format,
    })

    // 更新表单结果
    modelForm.thinking_default = result.thinking_default
    modelForm.thinking_off_param = result.thinking_off_param
    modelForm.thinking_on_param = result.thinking_on_param

    // 更新步骤展示
    const d = result.details
    detectSteps.value[0].status = 'done'
    detectSteps.value[0].detail = `默认${result.thinking_default === 'on' ? '开启' : '关闭'}思考`

    const isDefaultOn = result.thinking_default === 'on'
    const successReasoningCheck = (step) => isDefaultOn ? (step.has_reasoning === false) : (step.has_reasoning === true)
    const successText = isDefaultOn ? '关闭有效' : '开启有效'

    if (d.step2) {
      detectSteps.value[1].status = d.step2.error ? 'error' : 'done'
      detectSteps.value[1].detail = d.step2.error || (successReasoningCheck(d.step2) ? successText : '无效')
    } else {
      detectSteps.value[1].status = 'done'
      detectSteps.value[1].detail = '跳过'
    }

    if (d.step3) {
      detectSteps.value[2].status = d.step3.error ? 'error' : 'done'
      detectSteps.value[2].detail = d.step3.error || (successReasoningCheck(d.step3) ? successText : '无效')
    } else {
      detectSteps.value[2].status = 'done'
      detectSteps.value[2].detail = '跳过'
    }

    if (d.step4) {
      detectSteps.value[3].status = d.step4.error ? 'error' : 'done'
      detectSteps.value[3].detail = d.step4.error || (successReasoningCheck(d.step4) ? successText : '无效')
    } else {
      detectSteps.value[3].status = 'done'
      detectSteps.value[3].detail = '跳过'
    }

    if (d.step5) {
      detectSteps.value[4].status = d.step5.error ? 'error' : 'done'
      detectSteps.value[4].detail = d.step5.error || (successReasoningCheck(d.step5) ? successText : '无效')
    } else {
      detectSteps.value[4].status = 'done'
      detectSteps.value[4].detail = '跳过'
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
    thinking_object: 'thinking 对象',
    enable_thinking_bool: 'enable_thinking 布尔',
    chat_template_kwargs: 'chat_template_kwargs',
    reasoning_object: 'reasoning 对象',
    reasoning_effort_low: 'reasoning_effort: low',
    reasoning_effort_medium: 'reasoning_effort: medium',
    reasoning_effort_high: 'reasoning_effort: high',
    minimal: 'thinking_level: minimal',
    low: 'thinking_level: low',
    medium: 'thinking_level: medium',
    high: 'thinking_level: high',
    xhigh: 'thinking_level: xhigh',
    unknown: '未配置',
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
  let extra_params = {}
  const rawExtra = (modelForm.extra_params_text || '').trim()
  if (rawExtra) {
    try {
      const parsed = JSON.parse(rawExtra)
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
        showToast('自定义请求参数必须是 JSON 对象（例如 {"max_tokens": 4096}）', 'error')
        return
      }
      extra_params = parsed
    } catch (e) {
      showToast('自定义请求参数 JSON 格式有误: ' + e.message, 'error')
      return
    }
  }
  const payload = { ...modelForm, extra_params }
  delete payload.extra_params_text
  try {
    if (editingModel.value) {
      await api.updateModel(editingModel.value.id, payload)
      showToast('模型配置已更新')
    } else {
      await api.createModel(payload)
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
