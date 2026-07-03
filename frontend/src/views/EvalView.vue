<template>
  <div style="display: flex; flex-direction: column; height: 100%; overflow: hidden;">
    <div class="page-header" style="justify-content: space-between;">
      <h1 class="page-title">📊 评测对比</h1>
      <button class="btn btn-primary" @click="showCreateModal = true">发起新评测</button>
    </div>

    <!-- 任务列表 -->
    <div style="flex: 1; overflow-y: auto; padding: 24px;">
      <div v-if="tasks.length === 0" class="empty-state">
        <div class="empty-icon">📭</div>
        <div class="empty-title">暂无评测任务</div>
        <div class="empty-desc">点击右上角发起一次模型对比评测</div>
      </div>

      <div v-else style="display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px;">
        <div v-for="task in tasks" :key="task.id" class="eval-card" @click="goToReport(task.id)">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px;">
            <h3 style="margin: 0; font-size: 16px;">{{ task.name }}</h3>
            <span class="status-badge" :class="task.status">{{ task.status.toUpperCase() }}</span>
          </div>
          <div class="eval-meta">
            <span>匹配方式: {{ task.match_type }}</span>
            <span>涉及模型: {{ task.model_count }} 个</span>
            <span>创建时间: {{ new Date(task.created_at).toLocaleString() }}</span>
          </div>
          <div style="margin-top: 12px; text-align: right;">
            <button class="btn btn-secondary btn-sm" @click.stop="deleteTask(task)">删除</button>
          </div>
        </div>
      </div>
    </div>

    <!-- 发起评测弹窗 -->
    <div v-if="showCreateModal" class="modal-overlay">
      <div class="modal" style="width: 500px;">
        <h3 style="margin-top: 0;">发起评测任务</h3>
        
        <div class="form-group">
          <label class="form-label">任务名称</label>
          <input type="text" class="form-input" v-model="form.name" placeholder="例如：GPT4 vs Claude3 翻译能力对比" />
        </div>

        <div class="form-group">
          <label class="form-label">选择测试数据集</label>
          <select class="form-input" v-model="form.dataset_id">
            <option value="" disabled>请选择...</option>
            <option v-for="ds in datasets" :key="ds.id" :value="ds.id">{{ ds.name }} ({{ ds.item_count }} 用例)</option>
          </select>
        </div>

        <div class="form-group">
          <label class="form-label">选择待测模型 (多选)</label>
          <div style="max-height: 150px; overflow-y: auto; border: 1px solid var(--border-color); padding: 8px; border-radius: var(--radius-sm); background: var(--bg-tertiary);">
            <label v-for="m in models" :key="m.id" style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px; cursor: pointer;">
              <input type="checkbox" :value="m.id" v-model="form.model_ids" />
              <span>{{ m.name }}</span>
            </label>
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">评测模式 (单轮/多轮)</label>
          <select class="form-input" v-model="form.eval_mode">
            <option value="last_only">单轮测试 (仅测试对话最后一条 Assistant 回复)</option>
            <option value="full_conversation">多轮测试 (自动截断并测算所有 Assistant 轮次)</option>
          </select>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
          <div class="form-group">
            <label class="form-label">Temperature (留空用模型默认)</label>
            <input type="number" step="0.1" min="0" max="2" class="form-input" v-model.number="form.temperature" placeholder="留空默认" />
          </div>
          <div class="form-group">
            <label class="form-label">Top P (留空用模型默认)</label>
            <input type="number" step="0.1" min="0" max="1" class="form-input" v-model.number="form.top_p" placeholder="留空默认" />
          </div>
        </div>
        <div class="form-group" style="display: flex; align-items: center; gap: 8px;">
          <input type="checkbox" id="eval_thinking" v-model="form.thinking" />
          <label for="eval_thinking" style="margin: 0; cursor: pointer; font-size: 13px;">开启思考模式 (Thinking)</label>
        </div>

        <div class="form-group">
          <label class="form-label">判断匹配策略</label>
          <select class="form-input" v-model="form.match_type">
            <option value="exact">完全匹配 (Exact Match)</option>
            <option value="similarity">相似度匹配 (Similarity)</option>
            <option value="llm">大模型评委 (LLM Judge)</option>
            <option value="hybrid">混合模式 (完全匹配优先，否则调评委)</option>
          </select>
        </div>

        <!-- 条件展示项 -->
        <div v-if="form.match_type === 'similarity'" class="form-group">
          <label class="form-label">相似度通过阈值 (0-1)</label>
          <input type="number" step="0.05" min="0" max="1" class="form-input" v-model.number="form.threshold" />
        </div>

        <div v-if="['llm', 'hybrid'].includes(form.match_type)" class="form-group">
          <label class="form-label">选择评委大模型</label>
          <select class="form-input" v-model="form.llm_judge_model_id">
            <option value="" disabled>请选择...</option>
            <option v-for="m in models" :key="m.id" :value="m.id">{{ m.name }}</option>
          </select>
        </div>

        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showCreateModal = false">取消</button>
          <button class="btn btn-primary" @click="submitTask" :disabled="submitting">{{ submitting ? '发起中...' : '启动后台评测' }}</button>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { ref, onMounted, inject } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../utils/api.js'

const router = useRouter()
const showToast = inject('showToast')

const tasks = ref([])
const datasets = ref([])
const models = ref([])

const showCreateModal = ref(false)
const submitting = ref(false)

const form = ref({
  name: '',
  dataset_id: '',
  model_ids: [],
  eval_mode: 'last_only',
  match_type: 'exact',
  threshold: 0.9,
  llm_judge_model_id: '',
  temperature: null,
  top_p: null,
  thinking: false
})

onMounted(async () => {
  await loadData()
})

async function loadData() {
  try {
    const [t, ds, ms] = await Promise.all([
      api.getEvalTasks(),
      api.getDatasets(),
      api.getModels()
    ])
    tasks.value = t
    datasets.value = ds
    models.value = ms
  } catch (e) {
    showToast(e.message, 'error')
  }
}

async function submitTask() {
  if (!form.value.name.trim()) return showToast('请输入任务名称', 'error')
  if (!form.value.dataset_id) return showToast('请选择数据集', 'error')
  if (form.value.model_ids.length === 0) return showToast('请至少选择一个待测模型', 'error')
  if (['llm', 'hybrid'].includes(form.value.match_type) && !form.value.llm_judge_model_id) {
    return showToast('请选择评委模型', 'error')
  }

  submitting.value = true
  try {
    const payload = {
      ...form.value,
      temperature: form.value.temperature === '' ? null : form.value.temperature,
      top_p: form.value.top_p === '' ? null : form.value.top_p
    }
    
    await api.startEvalTask(payload)
    showToast('评测任务已启动', 'success')
    showCreateModal.value = false
    await loadData()
    // 可选：直接跳转
    // router.push(`/eval/${res.id}`)
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    submitting.value = false
  }
}

async function deleteTask(task) {
  if (!confirm(`确定要删除任务 "${task.name}" 吗？`)) return
  try {
    await api.deleteEvalTask(task.id)
    await loadData()
    showToast('删除成功')
  } catch (e) {
    showToast(e.message, 'error')
  }
}

function goToReport(id) {
  router.push(`/eval/${id}`)
}
</script>

<style scoped>
.eval-card {
  background: var(--surface-color);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-md);
  padding: 16px;
  cursor: pointer;
  transition: all 0.2s;
}
.eval-card:hover {
  border-color: var(--primary-color);
  box-shadow: 0 4px 12px rgba(0,0,0,0.2);
}

.eval-meta {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 12px;
  color: var(--text-secondary);
}

.status-badge {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: bold;
}
.status-badge.running { background: rgba(59, 130, 246, 0.2); color: #3b82f6; }
.status-badge.completed { background: rgba(16, 185, 129, 0.2); color: #10b981; }
.status-badge.failed { background: rgba(239, 68, 68, 0.2); color: #ef4444; }
.status-badge.pending { background: rgba(156, 163, 175, 0.2); color: #9ca3af; }
</style>
