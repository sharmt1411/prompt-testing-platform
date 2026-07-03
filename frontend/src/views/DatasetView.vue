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
        <!-- 顶部信息 -->
        <div style="padding: 16px 24px; border-bottom: 1px solid var(--border-color); display: flex; justify-content: space-between; align-items: flex-start;">
          <div>
            <h2 style="margin: 0 0 8px 0;">{{ currentDataset.name }}</h2>
            <div style="color: var(--text-secondary); font-size: 13px;">{{ currentDataset.description || '暂无描述' }}</div>
          </div>
          <div style="display: flex; gap: 10px;">
            <button class="btn btn-secondary btn-sm" @click="deleteDataset(currentDataset)">删除数据集</button>
            <button class="btn btn-primary btn-sm" @click="openCreateItemModal">添加测试记录</button>
          </div>
        </div>

        <!-- 记录列表 -->
        <div style="flex: 1; overflow-y: auto; padding: 24px;">
          <div v-if="currentItems.length === 0" class="empty-state">
            <div class="empty-icon">📭</div>
            <div class="empty-title">暂无测试记录</div>
            <div class="empty-desc">点击右上角添加记录</div>
          </div>
          
          <div v-else style="display: flex; flex-direction: column; gap: 16px;">
            <div v-for="(item, idx) in currentItems" :key="item.id" class="data-card">
              <div class="data-card-header" style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px solid var(--border-color);">
                <div style="display: flex; align-items: center; gap: 8px;">
                  <span class="badge badge-secondary">#{{ idx + 1 }}</span>
                  <span style="font-weight: 600; font-size: 14px;">{{ item.name || '未命名用例' }}</span>
                </div>
                <div style="display: flex; gap: 8px;">
                  <button class="btn-icon btn-sm" @click="openEditItemModal(item)" title="编辑">✏️</button>
                  <button class="btn-icon btn-sm" @click="deleteItem(item)" title="删除">🗑️</button>
                </div>
              </div>
              <div v-if="item.description" style="font-size: 12px; color: var(--text-secondary); margin-bottom: 12px;">
                {{ item.description }}
              </div>
              
              <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                <!-- 左半边：消息 -->
                <div>
                  <div class="label-title">上下文 (Messages)</div>
                  <div class="code-box" style="margin-top: 6px; font-size: 12px;">
                    <div v-for="(msg, mIdx) in item.messages" :key="mIdx" style="margin-bottom: 4px;">
                      <span :class="'role-tag ' + msg.role">{{ msg.role.toUpperCase() }}</span>
                      <span style="white-space: pre-wrap; word-break: break-all;">{{ msg.content }}</span>
                    </div>
                  </div>
                </div>

                <!-- 右半边：变量 -->
                <div style="display: flex; flex-direction: column; gap: 12px;">
                  <div>
                    <div class="label-title">变量 (Variables)</div>
                    <div class="code-box" style="margin-top: 6px; font-size: 12px;">
                      <pre style="margin: 0;">{{ formatJSON(item.variables) }}</pre>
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
      <div class="modal" style="width: 700px; max-width: 90vw;">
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
          <label class="form-label">
            Messages (JSON 格式数组)
            <span style="font-size: 12px; color: var(--text-muted); font-weight: normal; margin-left: 8px;">可以使用 &#123;&#123;变量名&#125;&#125; 占位符</span>
          </label>
          <textarea class="form-textarea" v-model="itemForm.messagesStr" rows="6" style="font-family: monospace; font-size: 13px;" placeholder='[&#10;  {"role": "user", "content": "你好，{{name}}！"}&#10;]'></textarea>
        </div>
        
        <div class="form-group">
          <label class="form-label">变量 (Variables) - JSON 格式</label>
          <textarea class="form-textarea" v-model="itemForm.variablesStr" rows="4" style="font-family: monospace; font-size: 13px;" placeholder='{&#10;  "name": "世界"&#10;}'></textarea>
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
import { ref, onMounted, inject } from 'vue'
import { api } from '../utils/api.js'

const showToast = inject('showToast')

const datasets = ref([])
const currentDataset = ref(null)
const currentItems = ref([])

const showDatasetModal = ref(false)
const datasetForm = ref({ name: '', description: '' })

const showItemModal = ref(false)
const editingItem = ref(null)
const itemForm = ref({ name: '', description: '', messagesStr: '[\n  {\n    "role": "user",\n    "content": ""\n  }\n]', variablesStr: '{}', expected_answer: '' })

onMounted(async () => {
  await loadDatasets()
})

async function loadDatasets() {
  try {
    datasets.value = await api.getDatasets()
    if (currentDataset.value) {
      // refresh current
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
    expected_answer: ''
  }
  showItemModal.value = true
}

function openEditItemModal(item) {
  editingItem.value = item
  itemForm.value = {
    name: item.name || '',
    description: item.description || '',
    messagesStr: JSON.stringify(item.messages, null, 2),
    variablesStr: JSON.stringify(item.variables, null, 2),
    expected_answer: item.expected_answer || ''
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
    expected_answer: itemForm.value.expected_answer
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
  padding: 16px;
}

.label-title {
  font-size: 12px;
  font-weight: 500;
  color: var(--text-secondary);
}

.code-box {
  background: rgba(0,0,0,0.2);
  border-radius: var(--radius-sm);
  padding: 10px;
  border: 1px solid var(--border-color);
}

.role-tag {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: bold;
  margin-right: 6px;
  vertical-align: top;
}
.role-tag.system { background: #333; color: #fff; }
.role-tag.user { background: var(--primary-glow); color: var(--primary-light); }
.role-tag.assistant { background: rgba(16, 185, 129, 0.2); color: #10b981; }
</style>
