<template>
  <div style="display: flex; flex-direction: column; height: 100%; overflow: hidden;">
    <div class="page-header" style="justify-content: space-between;">
      <div style="display: flex; align-items: center; gap: 12px;">
        <button class="btn-icon" @click="router.push('/eval')">←</button>
        <h1 class="page-title">评测报告: {{ task ? task.name : '加载中...' }}</h1>
        <span v-if="task" class="status-badge" :class="task.status">{{ task.status.toUpperCase() }}</span>
      </div>
      <div>
        <button class="btn btn-secondary btn-sm" @click="loadData">刷新</button>
      </div>
    </div>

    <div v-if="loading" class="empty-state" style="flex: 1;">
      <div class="empty-title">加载中...</div>
    </div>
    
    <div v-else-if="!task" class="empty-state" style="flex: 1;">
      <div class="empty-icon">❌</div>
      <div class="empty-title">任务不存在</div>
    </div>

    <div v-else style="flex: 1; overflow-y: auto; padding: 24px; display: flex; flex-direction: column; gap: 24px;">
      
      <!-- 如果正在运行 -->
      <div v-if="task.status === 'running'" style="background: rgba(59, 130, 246, 0.1); border: 1px solid rgba(59, 130, 246, 0.3); padding: 16px; border-radius: var(--radius-md); display: flex; align-items: center; gap: 12px; color: #3b82f6;">
        <span class="typing-indicator" style="background: transparent;"><span></span><span></span><span></span></span>
        评测任务正在后台执行中，请耐心等待。系统将自动刷新。
      </div>

      <!-- 评测模式提示 -->
      <div v-if="task.eval_mode === 'full_conversation'" style="background: rgba(245, 158, 11, 0.1); border: 1px solid rgba(245, 158, 11, 0.3); padding: 16px; border-radius: var(--radius-md); display: flex; align-items: center; gap: 12px; color: #d97706;">
        <span style="font-size: 20px;">💡</span>
        <div style="font-size: 13px;">
          <strong>多轮测试模式说明：</strong><br/>
          系统将逐轮拆解对比测试用例。为了防止误差累积，每一轮测试时，输入上下文均使用<span style="text-decoration: underline;">数据集中确定的标准历史对话</span>，而不会使用被测模型在前面轮次自己生成的回复。
        </div>
      </div>
      <div v-if="task.eval_mode === 'last_only'" style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.3); padding: 16px; border-radius: var(--radius-md); display: flex; align-items: center; gap: 12px; color: #059669;">
        <span style="font-size: 20px;">💡</span>
        <div style="font-size: 13px;">
          <strong>单轮测试模式说明：</strong><br/>
          系统仅对每个用例中的最后一条 Assistant 回复进行比对评测。之前的历史对话仅作为此次测试的上下文传入，无需额外对比。
        </div>
      </div>

      <!-- 概览报表 -->
      <div v-if="task.results && summaryData.length > 0">
        <h3 style="margin-top: 0;">总体概览</h3>
        <div style="overflow-x: auto; border: 1px solid var(--border-color); border-radius: var(--radius-md);">
          <table class="report-table">
            <thead>
              <tr>
                <th>模型</th>
                <th>通过用例</th>
                <th>通过率</th>
                <th>平均分</th>
                <th>平均总耗时</th>
                <th>平均 TPM</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in summaryData" :key="s.model_id">
                <td style="font-weight: 500;">{{ s.model_name }}</td>
                <td>{{ s.passed_items }} / {{ s.total_items }}</td>
                <td>
                  <div style="display: flex; align-items: center; gap: 8px;">
                    <div style="flex: 1; height: 6px; background: var(--bg-color); border-radius: 3px; overflow: hidden;">
                      <div :style="{ width: `${s.pass_rate * 100}%`, height: '100%', background: s.pass_rate >= 0.8 ? '#10b981' : (s.pass_rate >= 0.5 ? '#f59e0b' : '#ef4444') }"></div>
                    </div>
                    <span style="font-size: 12px; width: 40px;">{{ (s.pass_rate * 100).toFixed(1) }}%</span>
                  </div>
                </td>
                <td>{{ s.avg_score.toFixed(2) }}</td>
                <td>{{ s.avg_total_time.toFixed(2) }}s</td>
                <td>{{ Math.round(s.avg_tpm) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 详情矩阵 -->
      <div v-if="task.results && matrixData.length > 0" style="flex: 1; display: flex; flex-direction: column;">
        <h3 style="margin-top: 0;">用例详情对比</h3>
        <div style="overflow: auto; border: 1px solid var(--border-color); border-radius: var(--radius-md);">
          <table class="report-table matrix-table">
            <thead>
              <tr>
                <th style="min-width: 320px; width: 30%;">上下文与预期结果 (Context & Expected)</th>
                <th v-for="m in uniqueModels" :key="m.id" style="min-width: 350px; width: 35%;">
                  {{ m.name }}
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in matrixData" :key="row.item_id">
                <td style="vertical-align: top; padding: 16px;">
                  <div style="display: flex; flex-direction: column; gap: 16px; height: 100%;">
                    
                    <!-- 历史对话展示 -->
                    <div v-if="row.prompt_msgs && row.prompt_msgs.length > 0" style="display: flex; flex-direction: column; flex: 1;">
                      <div style="font-size: 13px; font-weight: 600; color: var(--text-secondary); margin-bottom: 8px; display: flex; align-items: center; gap: 4px;">
                        <span>📝 输入上下文 (Context)</span>
                      </div>
                      <div style="display: flex; flex-direction: column; gap: 8px; max-height: 400px; overflow-y: auto; padding-right: 4px;">
                        <div v-for="(msg, idx) in row.prompt_msgs" :key="idx" 
                             style="background: var(--bg-color); border: 1px solid var(--border-color); border-radius: 8px; padding: 10px 14px;">
                          <div style="font-size: 11px; font-weight: bold; margin-bottom: 6px;" 
                               :style="{ color: msg.role === 'user' ? '#3b82f6' : (msg.role === 'assistant' ? '#10b981' : '#f59e0b') }">
                            {{ msg.role.toUpperCase() }}
                          </div>
                          <div style="font-size: 13px; white-space: pre-wrap; word-break: break-all; line-height: 1.5; color: var(--text-color);">{{ msg.content }}</div>
                        </div>
                      </div>
                    </div>
                    
                    <!-- 预期答案展示 -->
                    <div>
                      <div style="font-size: 13px; font-weight: 600; color: #059669; margin-bottom: 8px; display: flex; align-items: center; gap: 4px;">
                        <span>🎯 本轮预期答案 (Expected)</span>
                      </div>
                      <div style="background: rgba(16, 185, 129, 0.05); border: 1px solid rgba(16, 185, 129, 0.2); border-radius: 8px; padding: 12px 14px; font-size: 13px; white-space: pre-wrap; word-break: break-all; line-height: 1.5; color: #065f46;">
                        {{ row.expected || '无' }}
                      </div>
                    </div>

                  </div>
                </td>
                
                <td v-for="m in uniqueModels" :key="m.id" style="vertical-align: top; padding: 16px;">
                  <div v-if="row.models[m.id]" class="result-cell" :class="{ passed: row.models[m.id].passed, failed: !row.models[m.id].passed }" style="padding: 16px; border-radius: 8px; border: 1px solid var(--border-color); background: var(--surface-color); height: 100%; display: flex; flex-direction: column;">
                    
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 12px; border-bottom: 1px solid var(--border-color); padding-bottom: 12px;">
                      <span class="badge" :class="row.models[m.id].passed ? 'badge-primary' : 'badge-danger'" style="font-size: 13px; padding: 4px 10px;">
                        {{ row.models[m.id].passed ? '✅ 通过' : '❌ 失败' }} <span style="opacity: 0.8; margin-left: 4px;">(得分: {{ row.models[m.id].score.toFixed(2) }})</span>
                      </span>
                      <span style="font-size: 12px; color: var(--text-muted); background: var(--bg-color); padding: 4px 8px; border-radius: 12px; border: 1px solid var(--border-color);">
                        ⏱️ {{ row.models[m.id].stats?.total_time?.toFixed(2) || 0 }}s
                      </span>
                    </div>
                    
                    <div v-if="row.models[m.id].reason" style="font-size: 12px; color: var(--text-secondary); margin-bottom: 16px; font-style: italic; background: var(--bg-color); padding: 10px 12px; border-radius: 6px; border-left: 3px solid var(--border-color); line-height: 1.4;">
                      💡 判据: {{ row.models[m.id].reason }}
                    </div>
                    
                    <div style="flex: 1; display: flex; flex-direction: column;">
                      <div style="font-size: 13px; font-weight: 600; color: #3b82f6; margin-bottom: 8px; display: flex; align-items: center; gap: 4px;">
                        <span>🤖 模型实际输出 (Output)</span>
                      </div>
                      <div style="font-size: 13px; white-space: pre-wrap; word-break: break-all; background: rgba(59, 130, 246, 0.05); padding: 12px 14px; border-radius: 8px; border: 1px solid rgba(59, 130, 246, 0.15); flex: 1; max-height: 500px; overflow-y: auto; line-height: 1.5; color: var(--text-color);">{{ row.models[m.id].output }}</div>
                    </div>
                  </div>
                  
                  <div v-else style="color: var(--text-muted); font-size: 13px; text-align: center; padding: 20px 0; background: var(--bg-color); border-radius: 8px; border: 1px dashed var(--border-color); height: 100%; display: flex; align-items: center; justify-content: center;">
                    无测试数据
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, inject } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../utils/api.js'

const route = useRoute()
const router = useRouter()
const showToast = inject('showToast')

const loading = ref(true)
const task = ref(null)
const timer = ref(null)

onMounted(() => {
  loadData()
})

onUnmounted(() => {
  if (timer.value) clearInterval(timer.value)
})

async function loadData() {
  try {
    const id = route.params.id
    task.value = await api.getEvalTask(id)
    
    // 如果正在运行，开启轮询
    if (task.value.status === 'running') {
      if (!timer.value) {
        timer.value = setInterval(loadData, 3000)
      }
    } else {
      if (timer.value) {
        clearInterval(timer.value)
        timer.value = null
      }
    }
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    loading.value = false
  }
}

// 计算独立的参与模型列表
const uniqueModels = computed(() => {
  if (!task.value || !task.value.results) return []
  const map = {}
  task.value.results.forEach(r => {
    map[r.model_id] = r.model_name
  })
  return Object.keys(map).map(id => ({ id, name: map[id] }))
})

// 计算汇总数据
const summaryData = computed(() => {
  if (!task.value || !task.value.results) return []
  const map = {}
  
  uniqueModels.value.forEach(m => {
    map[m.id] = {
      model_id: m.id,
      model_name: m.name,
      total_items: 0,
      passed_items: 0,
      total_score: 0,
      total_time: 0,
      total_tpm: 0,
    }
  })
  
  task.value.results.forEach(r => {
    if (map[r.model_id]) {
      const s = map[r.model_id]
      s.total_items++
      if (r.passed) s.passed_items++
      s.total_score += r.score
      if (r.stats && r.stats.total_time) s.total_time += r.stats.total_time
      if (r.stats && r.stats.tokens_per_minute) s.total_tpm += r.stats.tokens_per_minute
    }
  })
  
  return Object.values(map).map(s => ({
    ...s,
    pass_rate: s.total_items > 0 ? s.passed_items / s.total_items : 0,
    avg_score: s.total_items > 0 ? s.total_score / s.total_items : 0,
    avg_total_time: s.total_items > 0 ? s.total_time / s.total_items : 0,
    avg_tpm: s.total_items > 0 ? s.total_tpm / s.total_items : 0,
  })).sort((a, b) => b.pass_rate - a.pass_rate || b.avg_score - a.avg_score)
})

// 计算表格矩阵数据
const matrixData = computed(() => {
  if (!task.value || !task.value.results) return []
  
  // 按 item_id 分组
  const itemsMap = {}
  task.value.results.forEach(r => {
    if (!itemsMap[r.item_id]) {
      itemsMap[r.item_id] = {
        item_id: r.item_id,
        expected: r.expected,
        prompt_msgs: r.prompt_msgs || [],
        models: {}
      }
    }
    itemsMap[r.item_id].models[r.model_id] = r
  })
  
  return Object.values(itemsMap)
})



</script>

<style scoped>
.status-badge {
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 4px;
  font-weight: bold;
}
.status-badge.running { background: rgba(59, 130, 246, 0.2); color: #3b82f6; }
.status-badge.completed { background: rgba(16, 185, 129, 0.2); color: #10b981; }
.status-badge.failed { background: rgba(239, 68, 68, 0.2); color: #ef4444; }

.report-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  background: var(--surface-color);
}
.report-table th, .report-table td {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border-color);
  border-right: 1px solid var(--border-color);
  text-align: left;
}
.report-table th {
  background: rgba(0,0,0,0.2);
  color: var(--text-secondary);
  font-weight: 500;
  position: sticky;
  top: 0;
  z-index: 10;
}

.result-cell {
  background: rgba(0,0,0,0.1);
  padding: 10px;
  border-radius: var(--radius-sm);
  border-left: 3px solid transparent;
}
.result-cell.passed {
  border-left-color: #10b981;
}
.result-cell.failed {
  border-left-color: #ef4444;
}

.output-preview {
  font-size: 12px;
  color: var(--text-primary);
  background: rgba(0,0,0,0.2);
  padding: 8px;
  border-radius: 4px;
  max-height: 100px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 5;
  -webkit-box-orient: vertical;
  cursor: pointer;
  transition: background 0.2s;
  white-space: pre-wrap;
  word-break: break-all;
}
.output-preview:hover {
  background: rgba(255,255,255,0.05);
}

.code-box {
  background: rgba(0,0,0,0.2);
  padding: 10px;
  border-radius: var(--radius-sm);
}

.badge-danger {
  background: rgba(239, 68, 68, 0.2);
  color: #ef4444;
}
</style>
