<template>
  <div style="display: flex; height: 100%; overflow: hidden;">
    <!-- 左侧：数据集列表 -->
    <div style="width: 260px; border-right: 1px solid var(--border-color); display: flex; flex-direction: column; background: var(--bg-color);">
      <div style="padding: 16px; border-bottom: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center;">
        <h2 style="font-size: 16px; margin: 0;">📚 数据集</h2>
        <button class="btn btn-primary btn-sm" @click="openCreateDatasetModal">+</button>
      </div>
      <div style="flex: 1; overflow-y: auto; padding: 10px;">
        <div v-if="datasets.length === 0" style="text-align: center; color: var(--text-muted); font-size: 13px; margin-top: 20px;">
          暂无数据集
        </div>
        <div
          v-for="ds in datasets"
          :key="ds.id"
          class="dataset-item"
          :class="{ active: currentDataset?.id === ds.id }"
          @click="selectDataset(ds)"
        >
          <div style="font-weight: 500;">{{ ds.name }}</div>
          <div style="font-size: 12px; color: var(--text-muted); margin-top: 4px;">{{ ds.item_count }} 条记录</div>
        </div>
      </div>
    </div>

    <!-- 右侧：数据集详情与条目管理 -->
    <div style="flex: 1; display: flex; flex-direction: column; background: var(--bg-color); overflow: hidden;">
      <div v-if="currentDataset" style="flex: 1; display: flex; flex-direction: column; overflow: hidden;">
        <!-- 顶部信息与操作栏 -->
        <div style="padding: 16px 24px; border-bottom: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;">
          <div>
            <h2 style="margin: 0 0 4px 0; font-size: 18px;">{{ currentDataset.name }}</h2>
            <div style="color: var(--text-secondary); font-size: 12.5px;">{{ currentDataset.description || '暂无描述' }}</div>
          </div>
          <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
            <input
              v-if="currentItems.length > 0"
              type="text"
              class="form-input"
              v-model="searchQuery"
              placeholder="🔍 搜索用例名称或对话内容..."
              style="width: 220px; padding: 5px 10px; font-size: 12px;"
            />
            <button
              v-if="currentItems.length > 0"
              class="btn btn-secondary btn-sm"
              @click="toggleExpandAll"
            >
              {{ isAllExpanded ? '📁 全部收起' : '📂 全部展开' }}
            </button>
            <button class="btn btn-secondary btn-sm" @click="deleteDataset(currentDataset)">删除数据集</button>
            <button class="btn btn-primary btn-sm" @click="openCreateItemModal">+ 添加测试记录</button>
          </div>
        </div>

        <!-- 记录列表 -->
        <div style="flex: 1; overflow-y: auto; padding: 20px 24px;">
          <div v-if="currentItems.length === 0" class="empty-state">
            <div class="empty-icon">📭</div>
            <div class="empty-title">暂无测试记录</div>
            <div class="empty-desc">点击右上角添加记录，或在对话测试页将对话保存至数据集</div>
          </div>

          <div v-else-if="filteredItems.length === 0" class="empty-state">
            <div class="empty-icon">🔍</div>
            <div class="empty-title">无匹配结果</div>
            <div class="empty-desc">没有找到包含 "{{ searchQuery }}" 的测试记录</div>
          </div>
          
          <div v-else style="display: flex; flex-direction: column; gap: 12px;">
            <div
              v-for="{ item, originalIdx } in filteredItems"
              :key="item.id"
              class="data-card"
              :class="{ expanded: isItemExpanded(item.id) }"
            >
              <!-- 卡片头部：序号、名称、特征徽章、操作按钮 -->
              <div class="data-card-header" @click="toggleItemExpand(item.id)">
                <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: 1; min-width: 0;">
                  <span class="badge badge-secondary" style="font-family: monospace;">#{{ originalIdx + 1 }}</span>
                  <span style="font-weight: 600; font-size: 14px; color: var(--text-primary);">{{ item.name || '未命名用例' }}</span>
                  <span v-if="item.description" style="font-size: 12px; color: var(--text-muted); max-width: 280px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                    — {{ item.description }}
                  </span>

                  <!-- 统计徽章 -->
                  <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-left: 4px;">
                    <span class="meta-tag">💬 {{ getNonSystemMessages(item).length }} 条对话</span>
                    <span v-if="getEffectiveSystemPrompt(item)" class="meta-tag sys" :title="getEffectiveSystemPrompt(item).slice(0, 200)">
                      📋 System ({{ getEffectiveSystemPrompt(item).length }}字)
                    </span>
                    <span v-if="getToolCallCount(item) > 0" class="meta-tag tool">
                      🔧 {{ getToolCallCount(item) }} 次工具交互
                    </span>
                    <span v-if="hasToolsConfig(item)" class="meta-tag tool">
                      🛠️ 含工具定义
                    </span>
                    <span v-if="hasVariables(item)" class="meta-tag var">
                      🔣 {{ Object.keys(item.variables).length }} 个变量
                    </span>
                    <span v-if="item.expected_answer" class="meta-tag exp">
                      🎯 含预期答案
                    </span>
                  </div>
                </div>

                <div style="display: flex; align-items: center; gap: 6px; flex-shrink: 0;" @click.stop>
                  <button
                    class="btn btn-primary btn-sm"
                    style="padding: 4px 10px; font-size: 12px;"
                    @click="openInChatTest(item)"
                    title="在对话测试页中载入此条用例进行测试"
                  >💬 去测试</button>
                  <button
                    class="btn btn-secondary btn-sm"
                    style="padding: 4px 8px; font-size: 12px;"
                    @click="toggleItemExpand(item.id)"
                  >
                    {{ isItemExpanded(item.id) ? '收起 ▲' : '展开详情 ▼' }}
                  </button>
                  <button class="btn-icon btn-sm" @click="openEditItemModal(item)" title="编辑">✏️</button>
                  <button class="btn-icon btn-sm" @click="deleteItem(item)" title="删除" style="color: var(--danger);">🗑️</button>
                </div>
              </div>

              <!-- 紧凑折叠态：仅展示首尾对话摘要，方便一屏浏览多条 -->
              <div v-if="!isItemExpanded(item.id)" class="compact-preview" @click="toggleItemExpand(item.id)">
                <template v-if="getNonSystemMessages(item).length > 0">
                  <!-- 第一条消息预览 -->
                  <div class="compact-msg-row">
                    <span :class="'role-tag ' + getNonSystemMessages(item)[0].role">
                      {{ getNonSystemMessages(item)[0].role.toUpperCase() }}
                    </span>
                    <span class="compact-msg-text">{{ getMessageSummaryText(getNonSystemMessages(item)[0]) }}</span>
                  </div>

                  <!-- 中间省略提示 -->
                  <div v-if="getNonSystemMessages(item).length > 2" class="compact-middle-hint">
                    ⋯ 中间省略 {{ getNonSystemMessages(item).length - 2 }} 条消息（点击展开查看完整上下文与工具详情）⋯
                  </div>

                  <!-- 最后一条消息预览（当多于1条时） -->
                  <div v-if="getNonSystemMessages(item).length > 1" class="compact-msg-row">
                    <span :class="'role-tag ' + getNonSystemMessages(item)[getNonSystemMessages(item).length - 1].role">
                      {{ getNonSystemMessages(item)[getNonSystemMessages(item).length - 1].role.toUpperCase() }}
                    </span>
                    <span class="compact-msg-text">
                      {{ getMessageSummaryText(getNonSystemMessages(item)[getNonSystemMessages(item).length - 1]) }}
                    </span>
                  </div>
                </template>
                <div v-else style="font-size: 12px; color: var(--text-muted); font-style: italic;">
                  暂无非系统对话消息
                </div>
              </div>

              <!-- 展开详情态：分层展示配置与结构化对话流 -->
              <div v-else class="expanded-detail">
                <div v-if="item.description" style="font-size: 12.5px; color: var(--text-secondary); margin-bottom: 10px; padding: 6px 10px; background: var(--bg-primary); border-radius: 6px; border-left: 3px solid var(--primary);">
                  📝 用例描述：{{ item.description }}
                </div>

                <!-- 顶部可折叠元数据区：System Prompt / Tools / Variables / Expected Answer -->
                <div class="detail-meta-section">
                  <!-- System Prompt 折叠条 -->
                  <div v-if="getEffectiveSystemPrompt(item)" class="meta-fold-box">
                    <div class="meta-fold-header" @click="toggleSubSection(item.id, 'sys')">
                      <div style="display: flex; align-items: center; gap: 8px; overflow: hidden; flex: 1;">
                        <span class="role-tag system" style="margin: 0;">SYSTEM PROMPT</span>
                        <span v-if="!isSubSectionOpen(item.id, 'sys')" class="compact-msg-text" style="font-size: 12px;">
                          {{ getEffectiveSystemPrompt(item) }}
                        </span>
                      </div>
                      <span style="font-size: 11px; color: var(--primary); flex-shrink: 0;">
                        {{ getEffectiveSystemPrompt(item).length }} 字 · {{ isSubSectionOpen(item.id, 'sys') ? '收起 ▲' : '展开全文 ▼' }}
                      </span>
                    </div>
                    <div v-if="isSubSectionOpen(item.id, 'sys')" class="meta-fold-body">
                      {{ getEffectiveSystemPrompt(item) }}
                    </div>
                  </div>

                  <!-- Tools 定义折叠条 -->
                  <div v-if="hasToolsConfig(item)" class="meta-fold-box">
                    <div class="meta-fold-header" @click="toggleSubSection(item.id, 'tools')">
                      <div style="display: flex; align-items: center; gap: 8px; overflow: hidden; flex: 1;">
                        <span class="role-tag tool" style="margin: 0;">TOOLS 定义</span>
                        <span style="font-size: 12px; color: var(--text-secondary);">
                          {{ getToolsSummary(item.tools) }}
                        </span>
                      </div>
                      <span style="font-size: 11px; color: var(--primary); flex-shrink: 0;">
                        {{ isSubSectionOpen(item.id, 'tools') ? '收起 ▲' : '展开 JSON ▼' }}
                      </span>
                    </div>
                    <div v-if="isSubSectionOpen(item.id, 'tools')" class="meta-fold-body" style="font-family: monospace;">
                      {{ item.tools }}
                    </div>
                  </div>

                  <!-- 变量与预期答案并排展示（仅在非空时显示） -->
                  <div v-if="hasVariables(item) || item.expected_answer" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 10px;">
                    <div v-if="hasVariables(item)" class="meta-fold-box" style="padding: 8px 12px;">
                      <div style="font-size: 11px; font-weight: 600; color: var(--text-secondary); margin-bottom: 4px;">🔣 变量 (Variables)</div>
                      <pre style="margin: 0; font-size: 12px; font-family: monospace; white-space: pre-wrap; max-height: 120px; overflow-y: auto;">{{ formatJSON(item.variables) }}</pre>
                    </div>
                    <div v-if="item.expected_answer" class="meta-fold-box" style="padding: 8px 12px; border-color: rgba(16, 185, 129, 0.3); background: rgba(16, 185, 129, 0.04);">
                      <div style="font-size: 11px; font-weight: 600; color: var(--success); margin-bottom: 4px;">🎯 预期答案 (Expected Answer)</div>
                      <div style="font-size: 12.5px; white-space: pre-wrap; max-height: 140px; overflow-y: auto;">{{ item.expected_answer }}</div>
                    </div>
                  </div>
                </div>

                <!-- 结构化对话流（限高内部滚动，支持单条工具/长消息折叠） -->
                <div style="margin-top: 10px;">
                  <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <span class="label-title">💬 对话上下文 ({{ getNonSystemMessages(item).length }} 条)</span>
                  </div>
                  <div class="dataset-messages-container">
                    <div
                      v-for="(msg, mIdx) in getNonSystemMessages(item)"
                      :key="mIdx"
                      class="dataset-msg-item"
                      :class="msg.role"
                    >
                      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 4px;">
                        <div style="display: flex; align-items: center; gap: 6px;">
                          <span style="font-size: 11px; color: var(--text-muted); font-family: monospace;">#{{ mIdx + 1 }}</span>
                          <span :class="'role-tag ' + msg.role" style="margin: 0;">{{ msg.role.toUpperCase() }}</span>
                          <span v-if="msg.role === 'tool' && resolveDatasetToolName(getNonSystemMessages(item), msg, mIdx)" style="font-size: 11px; font-weight: 600; color: var(--text-secondary);">
                            {{ resolveDatasetToolName(getNonSystemMessages(item), msg, mIdx) }}
                          </span>
                          <span v-if="msg.tool_call_id" style="font-size: 10px; color: var(--text-muted);">
                            (ID: {{ msg.tool_call_id }})
                          </span>
                        </div>
                        <button
                          v-if="isDatasetMsgCollapsible(msg)"
                          class="btn btn-secondary btn-sm"
                          style="padding: 1px 6px; font-size: 10px;"
                          @click="toggleDatasetMsgFold(item.id, mIdx, msg)"
                        >
                          {{ isDatasetMsgFolded(item.id, mIdx, msg) ? `展开 (${getMsgCharCount(msg)}字) ▼` : '收起 ▲' }}
                        </button>
                      </div>

                      <!-- 思考过程摘要/展开 -->
                      <div v-if="msg.reasoning_content" style="margin-bottom: 6px; padding: 6px 10px; background: var(--bg-tertiary); border-left: 2px solid var(--primary); border-radius: 4px; font-size: 12px; color: var(--text-secondary);">
                        <div style="display: flex; justify-content: space-between; cursor: pointer;" @click="toggleSubSection(item.id, `reason-${mIdx}`)">
                          <span>💭 思考过程 ({{ msg.reasoning_content.length }} 字)</span>
                          <span style="font-size: 11px; color: var(--primary);">{{ isSubSectionOpen(item.id, `reason-${mIdx}`) ? '收起 ▲' : '展开 ▼' }}</span>
                        </div>
                        <div v-if="isSubSectionOpen(item.id, `reason-${mIdx}`)" style="margin-top: 4px; white-space: pre-wrap; max-height: 200px; overflow-y: auto;">
                          {{ msg.reasoning_content }}
                        </div>
                      </div>

                      <!-- 消息主体内容（支持折叠） -->
                      <div v-if="msg.content">
                        <div v-if="isDatasetMsgFolded(item.id, mIdx, msg)" class="compact-msg-text" style="font-size: 12.5px; color: var(--text-secondary); cursor: pointer;" @click="toggleDatasetMsgFold(item.id, mIdx, msg)">
                          {{ formatSingleLine(msg.content, 140) }}
                        </div>
                        <div v-else style="font-size: 12.5px; white-space: pre-wrap; word-break: break-word; max-height: 260px; overflow-y: auto;" :style="msg.role === 'tool' ? 'font-family: monospace; background: var(--bg-tertiary); padding: 8px; border-radius: 4px;' : ''">
                          {{ msg.content }}
                        </div>
                      </div>

                      <!-- 工具调用展示（解决原本 tool_calls 显示空白的问题） -->
                      <div v-if="msg.tool_calls && msg.tool_calls.length > 0" style="display: flex; flex-direction: column; gap: 4px; margin-top: 4px;">
                        <div
                          v-for="(tc, tcIdx) in msg.tool_calls"
                          :key="tcIdx"
                          style="background: var(--bg-tertiary); border: 1px solid var(--border-color); border-radius: 4px; padding: 6px 10px; font-size: 12px;"
                        >
                          <div style="display: flex; justify-content: space-between; align-items: center; cursor: pointer;" @click="toggleSubSection(item.id, `tc-${mIdx}-${tcIdx}`)">
                            <div style="display: flex; align-items: center; gap: 6px; overflow: hidden; flex: 1;">
                              <span style="font-weight: 600; color: var(--text-primary); flex-shrink: 0;">🛠️ 调用: {{ tc.function?.name || '未知函数' }}</span>
                              <span v-if="!isSubSectionOpen(item.id, `tc-${mIdx}-${tcIdx}`)" class="compact-msg-text" style="font-family: monospace; font-size: 11px;">
                                {{ formatSingleLine(tc.function?.arguments, 80) }}
                              </span>
                            </div>
                            <span style="font-size: 11px; color: var(--primary); flex-shrink: 0; margin-left: 8px;">
                              {{ isSubSectionOpen(item.id, `tc-${mIdx}-${tcIdx}`) ? '收起 ▲' : '参数 ▼' }}
                            </span>
                          </div>
                          <div v-if="isSubSectionOpen(item.id, `tc-${mIdx}-${tcIdx}`)" style="margin-top: 6px; padding-top: 6px; border-top: 1px solid var(--border-color); font-family: monospace; font-size: 11.5px; white-space: pre-wrap; max-height: 200px; overflow-y: auto; color: var(--text-secondary);">
                            {{ tc.function?.arguments }}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <div v-else class="empty-state" style="flex: 1;">
        <div class="empty-icon">👈</div>
        <div class="empty-title">选择或创建数据集</div>
      </div>
    </div>

    <!-- 创建/编辑数据集弹窗 -->
    <div v-if="showDatasetModal" class="modal-overlay">
      <div class="modal">
        <h3 style="margin-top: 0;">新建数据集</h3>
        <div class="form-group">
          <label class="form-label">名称</label>
          <input type="text" class="form-input" v-model="datasetForm.name" />
        </div>
        <div class="form-group">
          <label class="form-label">描述</label>
          <textarea class="form-textarea" v-model="datasetForm.description" rows="2"></textarea>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showDatasetModal = false">取消</button>
          <button class="btn btn-primary" @click="submitDataset">保存</button>
        </div>
      </div>
    </div>

    <!-- 创建/编辑测试记录弹窗 -->
    <div v-if="showItemModal" class="modal-overlay">
      <div class="modal" style="width: 760px; max-width: 92vw;">
        <h3 style="margin-top: 0;">{{ editingItem ? '编辑' : '添加' }}测试记录</h3>
        
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
          <div class="form-group">
            <label class="form-label">用例名称</label>
            <input type="text" class="form-input" v-model="itemForm.name" placeholder="请输入用例名称" />
          </div>
          <div class="form-group">
            <label class="form-label">用例描述</label>
            <input type="text" class="form-input" v-model="itemForm.description" placeholder="一句话描述该测试目的" />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">系统提示词 (System Prompt) - 选填</label>
          <textarea class="form-textarea" v-model="itemForm.system_prompt" rows="3" style="font-size: 12.5px;" placeholder="选填，独立保存的 System Prompt"></textarea>
        </div>

        <div class="form-group">
          <label class="form-label">
            Messages (JSON 格式数组)
            <span style="font-size: 12px; color: var(--text-muted); font-weight: normal; margin-left: 8px;">可以使用 &#123;&#123;变量名&#125;&#125; 占位符</span>
          </label>
          <textarea class="form-textarea" v-model="itemForm.messagesStr" rows="7" style="font-family: monospace; font-size: 12.5px;" placeholder='[&#10;  {"role": "user", "content": "你好，{{name}}！"}&#10;]'></textarea>
        </div>
        
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
          <div class="form-group">
            <label class="form-label">变量 (Variables) - JSON 格式</label>
            <textarea class="form-textarea" v-model="itemForm.variablesStr" rows="3" style="font-family: monospace; font-size: 12.5px;" placeholder='{&#10;  "name": "世界"&#10;}'></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">预期答案 (Expected Answer) - 选填</label>
            <textarea class="form-textarea" v-model="itemForm.expected_answer" rows="3" style="font-size: 12.5px;" placeholder="选填，用于评测比对的预期输出"></textarea>
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">工具定义 (Tools JSON 数组) - 选填</label>
          <textarea class="form-textarea" v-model="itemForm.tools" rows="3" style="font-family: monospace; font-size: 12px;" placeholder='选填，例如 [{"type": "function", "function": {...}}]'></textarea>
        </div>

        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showItemModal = false">取消</button>
          <button class="btn btn-primary" @click="submitItem">保存</button>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, inject } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../utils/api.js'

const router = useRouter()
const showToast = inject('showToast')

const datasets = ref([])
const currentDataset = ref(null)
const currentItems = ref([])
const searchQuery = ref('')

// 展开状态管理
const expandedItems = reactive({}) // { itemId: boolean }
const openSubSections = reactive({}) // { `${itemId}:${key}`: boolean }
const msgFoldOverrides = reactive({}) // { `${itemId}:${mIdx}`: boolean }

const showDatasetModal = ref(false)
const datasetForm = ref({ name: '', description: '' })

const showItemModal = ref(false)
const editingItem = ref(null)
const itemForm = ref({
  name: '',
  description: '',
  messagesStr: '[\n  {\n    "role": "user",\n    "content": ""\n  }\n]',
  variablesStr: '{}',
  expected_answer: '',
  system_prompt: '',
  tools: ''
})

onMounted(async () => {
  await loadDatasets()
})

const filteredItems = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return currentItems.value
    .map((item, originalIdx) => ({ item, originalIdx }))
    .filter(({ item }) => {
      if (!q) return true
      if ((item.name || '').toLowerCase().includes(q)) return true
      if ((item.description || '').toLowerCase().includes(q)) return true
      if ((item.system_prompt || '').toLowerCase().includes(q)) return true
      if (item.messages && item.messages.some(m => (m.content || '').toLowerCase().includes(q))) return true
      return false
    })
})

const isAllExpanded = computed(() => {
  if (filteredItems.value.length === 0) return false
  return filteredItems.value.every(({ item }) => expandedItems[item.id])
})

function isItemExpanded(itemId) {
  return !!expandedItems[itemId]
}

function toggleItemExpand(itemId) {
  expandedItems[itemId] = !expandedItems[itemId]
}

function toggleExpandAll() {
  const target = !isAllExpanded.value
  for (const { item } of filteredItems.value) {
    expandedItems[item.id] = target
  }
}

function isSubSectionOpen(itemId, key) {
  return !!openSubSections[`${itemId}:${key}`]
}

function toggleSubSection(itemId, key) {
  const k = `${itemId}:${key}`
  openSubSections[k] = !openSubSections[k]
}

// 辅助计算函数
function getEffectiveSystemPrompt(item) {
  if (item.system_prompt && item.system_prompt.trim()) {
    return item.system_prompt.trim()
  }
  const sysMsg = item.messages?.find(m => m.role === 'system')
  return sysMsg?.content?.trim() || ''
}

function getNonSystemMessages(item) {
  if (!item.messages) return []
  return item.messages.filter(m => m.role !== 'system')
}

function getToolCallCount(item) {
  if (!item.messages) return 0
  let count = 0
  for (const m of item.messages) {
    if (m.tool_calls && Array.isArray(m.tool_calls)) {
      count += m.tool_calls.length
    } else if (m.role === 'tool') {
      count += 1
    }
  }
  return count
}

function hasToolsConfig(item) {
  return !!(item.tools && String(item.tools).trim() && String(item.tools).trim() !== '[]')
}

function getToolsSummary(toolsStr) {
  try {
    const arr = typeof toolsStr === 'string' ? JSON.parse(toolsStr) : toolsStr
    if (Array.isArray(arr)) {
      const names = arr.map(t => t.function?.name || t.name || 'tool').slice(0, 5)
      return `共 ${arr.length} 个工具 (${names.join(', ')}${arr.length > 5 ? '...' : ''})`
    }
  } catch (e) {
    // ignore
  }
  return `${String(toolsStr).length} 字符`
}

function hasVariables(item) {
  return !!(item.variables && Object.keys(item.variables).length > 0)
}

function formatSingleLine(text, maxLen = 100) {
  if (!text) return ''
  const s = String(text).replace(/\s+/g, ' ').trim()
  return s.length > maxLen ? s.slice(0, maxLen) + '...' : s
}

function resolveDatasetToolName(messages, msg, idx) {
  if (!msg) return ''
  if (msg.name && msg.name !== '未知') return msg.name
  if (!Array.isArray(messages)) return ''

  if (msg.tool_call_id) {
    for (let i = (idx !== undefined ? idx - 1 : messages.length - 1); i >= 0; i--) {
      const m = messages[i]
      if (m && Array.isArray(m.tool_calls)) {
        const matched = m.tool_calls.find(tc => tc && tc.id === msg.tool_call_id)
        if (matched) {
          const fnName = matched.function?.name || matched.name
          if (fnName) return fnName
        }
      }
    }
  }

  if (idx !== undefined) {
    for (let i = idx - 1; i >= 0; i--) {
      const m = messages[i]
      if (!m || m.role === 'tool') continue
      if (Array.isArray(m.tool_calls) && m.tool_calls.length > 0) {
        const toolOffset = idx - i - 1
        const tc = m.tool_calls[toolOffset] || m.tool_calls[0]
        const fnName = tc?.function?.name || tc?.name
        if (fnName) return fnName
      }
      break
    }
  }
  return ''
}

function getMessageSummaryText(msg) {
  if (!msg) return ''
  if (msg.role === 'tool') {
    const nameStr = msg.name ? `[${msg.name}] ` : ''
    return `🔧 工具结果 ${nameStr}${formatSingleLine(msg.content, 90)}`
  }
  if (msg.tool_calls && msg.tool_calls.length > 0) {
    const tcNames = msg.tool_calls.map(tc => `${tc.function?.name || '函数'}(${formatSingleLine(tc.function?.arguments, 40)})`).join(', ')
    const prefix = msg.content ? `${formatSingleLine(msg.content, 50)} | ` : ''
    return `${prefix}🛠️ 调用工具: ${tcNames}`
  }
  return formatSingleLine(msg.content || '(空内容)', 110)
}

function getMsgCharCount(msg) {
  return (msg?.content || '').length
}

function isDatasetMsgCollapsible(msg) {
  if (!msg || !msg.content) return false
  if (msg.role === 'tool') return msg.content.length > 80 || msg.content.includes('\n')
  return msg.content.length > 220 || msg.content.split('\n').length > 4
}

function isDatasetMsgFolded(itemId, mIdx, msg) {
  const key = `${itemId}:${mIdx}`
  if (msgFoldOverrides[key] !== undefined) return msgFoldOverrides[key]
  if (msg.role === 'tool') return isDatasetMsgCollapsible(msg)
  return msg.content && msg.content.length > 300
}

function toggleDatasetMsgFold(itemId, mIdx, msg) {
  const key = `${itemId}:${mIdx}`
  msgFoldOverrides[key] = !isDatasetMsgFolded(itemId, mIdx, msg)
}

function openInChatTest(item) {
  sessionStorage.setItem('pending_load_dataset_item', JSON.stringify(item))
  router.push('/')
}

async function loadDatasets() {
  try {
    datasets.value = await api.getDatasets()
    if (currentDataset.value) {
      const found = datasets.value.find(d => d.id === currentDataset.value.id)
      if (!found) currentDataset.value = null
    }
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function selectDataset(ds) {
  try {
    const detail = await api.getDataset(ds.id)
    currentDataset.value = detail
    currentItems.value = detail.items || []
    searchQuery.value = ''
  } catch (e) {
    showToast(e.message, 'error')
  }
}

function openCreateDatasetModal() {
  datasetForm.value = { name: '', description: '' }
  showDatasetModal.value = true
}

async function submitDataset() {
  if (!datasetForm.value.name.trim()) return showToast('请输入名称', 'error')
  try {
    await api.createDataset(datasetForm.value)
    showDatasetModal.value = false
    await loadDatasets()
    showToast('创建成功')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function deleteDataset(ds) {
  if (!confirm(`确定要删除数据集 "${ds.name}" 及其所有记录吗？`)) return
  try {
    await api.deleteDataset(ds.id)
    currentDataset.value = null
    await loadDatasets()
    showToast('删除成功')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

function openCreateItemModal() {
  editingItem.value = null
  itemForm.value = {
    name: '',
    description: '',
    messagesStr: '[\n  {\n    "role": "user",\n    "content": ""\n  }\n]',
    variablesStr: '{}',
    expected_answer: '',
    system_prompt: '',
    tools: ''
  }
  showItemModal.value = true
}

function openEditItemModal(item) {
  editingItem.value = item
  itemForm.value = {
    name: item.name || '',
    description: item.description || '',
    messagesStr: JSON.stringify(item.messages, null, 2),
    variablesStr: JSON.stringify(item.variables || {}, null, 2),
    expected_answer: item.expected_answer || '',
    system_prompt: item.system_prompt || '',
    tools: item.tools || ''
  }
  showItemModal.value = true
}

async function submitItem() {
  let messages = []
  let variables = {}
  try {
    messages = JSON.parse(itemForm.value.messagesStr)
    if (!Array.isArray(messages)) throw new Error('Messages 必须是数组')
  } catch (e) {
    return showToast('Messages JSON 格式错误', 'error')
  }
  
  try {
    variables = JSON.parse(itemForm.value.variablesStr)
    if (typeof variables !== 'object') throw new Error('Variables 必须是对象')
  } catch (e) {
    return showToast('Variables JSON 格式错误', 'error')
  }

  const payload = {
    name: itemForm.value.name,
    description: itemForm.value.description,
    messages,
    variables,
    expected_answer: itemForm.value.expected_answer,
    system_prompt: itemForm.value.system_prompt,
    tools: itemForm.value.tools
  }

  try {
    if (editingItem.value) {
      await api.updateDatasetItem(currentDataset.value.id, editingItem.value.id, payload)
    } else {
      await api.createDatasetItem(currentDataset.value.id, payload)
    }
    showItemModal.value = false
    await selectDataset(currentDataset.value)
    await loadDatasets()
    showToast('保存成功')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function deleteItem(item) {
  if (!confirm('确定删除这条记录吗？')) return
  try {
    await api.deleteDatasetItem(currentDataset.value.id, item.id)
    await selectDataset(currentDataset.value)
    await loadDatasets()
    showToast('删除成功')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

function formatJSON(obj) {
  if (!obj || Object.keys(obj).length === 0) return '{}'
  return JSON.stringify(obj, null, 2)
}
</script>

<style scoped>
.dataset-item {
  padding: 12px 16px;
  border-radius: var(--radius-md);
  cursor: pointer;
  margin-bottom: 8px;
  transition: all 0.2s;
}
.dataset-item:hover {
  background: var(--surface-color);
}
.dataset-item.active {
  background: var(--primary-glow);
  color: var(--primary-light);
}

.data-card {
  background: var(--surface-color);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 12px 16px;
  transition: border-color 0.2s, box-shadow 0.2s;
}
.data-card:hover {
  border-color: var(--border-light);
}
.data-card.expanded {
  border-color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.data-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  user-select: none;
}

.meta-tag {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 11px;
  font-weight: 500;
  background: var(--bg-tertiary);
  color: var(--text-secondary);
  border: 1px solid var(--border-color);
}
.meta-tag.sys {
  background: rgba(20, 184, 166, 0.1);
  color: var(--primary);
  border-color: rgba(20, 184, 166, 0.25);
}
.meta-tag.tool {
  background: rgba(245, 158, 11, 0.1);
  color: #d97706;
  border-color: rgba(245, 158, 11, 0.25);
}
.meta-tag.var {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
  border-color: rgba(59, 130, 246, 0.25);
}
.meta-tag.exp {
  background: rgba(16, 185, 129, 0.1);
  color: #10b981;
  border-color: rgba(16, 185, 129, 0.25);
}

/* 紧凑预览态 */
.compact-preview {
  margin-top: 10px;
  padding: 8px 12px;
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  display: flex;
  flex-direction: column;
  gap: 6px;
  cursor: pointer;
}
.compact-preview:hover {
  background: var(--bg-hover);
}
.compact-msg-row {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow: hidden;
}
.compact-msg-text {
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
}
.compact-middle-hint {
  font-size: 11px;
  color: var(--text-muted);
  text-align: center;
  padding: 2px 0;
  border-top: 1px dashed var(--border-color);
  border-bottom: 1px dashed var(--border-color);
}

/* 展开详情态 */
.expanded-detail {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color);
}
.detail-meta-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.meta-fold-box {
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  overflow: hidden;
}
.meta-fold-header {
  padding: 6px 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  background: var(--bg-tertiary);
}
.meta-fold-body {
  padding: 10px 12px;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 220px;
  overflow-y: auto;
  border-top: 1px solid var(--border-color);
  color: var(--text-primary);
}

.dataset-messages-container {
  max-height: 460px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px;
  background: var(--bg-primary);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
}

.dataset-msg-item {
  padding: 8px 12px;
  border-radius: 6px;
  border: 1px solid var(--border-color);
  background: var(--surface-color);
}
.dataset-msg-item.user {
  background: var(--bg-tertiary);
}
.dataset-msg-item.tool {
  border-left: 3px solid #f59e0b;
}

.label-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.role-tag {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: bold;
  margin-right: 4px;
  vertical-align: middle;
  flex-shrink: 0;
}
.role-tag.system { background: #334155; color: #f8fafc; }
.role-tag.user { background: var(--primary-glow); color: var(--primary-light); }
.role-tag.assistant { background: rgba(16, 185, 129, 0.18); color: #10b981; }
.role-tag.tool { background: rgba(245, 158, 11, 0.18); color: #d97706; }
</style>
