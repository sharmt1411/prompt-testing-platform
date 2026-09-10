<template>
  <div style="display: flex; flex-direction: column; height: 100%;">
    <!-- 顶部工具栏 -->
    <div class="page-header" style="gap: 12px; flex-wrap: wrap;">
      <h1 class="page-title">💬 对话测试</h1>
      <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-left: auto;">
        <button class="btn btn-sm" @click="showModelSelection = !showModelSelection" :class="showModelSelection ? 'btn-primary' : 'btn-secondary'">
          🤖 选择模型 ({{selectedModelIds.length}})
        </button>
        <button class="btn btn-sm" @click="useUnifiedConfig = !useUnifiedConfig" title="统一模型设置" :class="useUnifiedConfig ? 'btn-primary' : 'btn-secondary'">
          ⚙️ 统一设置
        </button>
        <button class="btn btn-secondary btn-sm" @click="openLoadDatasetModal" title="从数据集载入已有上下文">📂 数据集载入</button>
        <button class="btn btn-secondary btn-sm" @click="openLoadTextModal" title="从文本/JSON载入临时对话">📄 文本载入</button>
        <button class="btn btn-secondary btn-sm" @click="clearAll" title="清空所有对话">🗑️ 清空</button>
        <button class="btn btn-primary btn-sm" @click="saveCurrentChat" title="保存为数据集">💾 保存</button>
      </div>
    </div>

    <!-- 模型选择面板 -->
    <div v-if="showModelSelection" style="padding: 12px 24px; background: var(--bg-tertiary); border-bottom: 1px solid var(--border-color); display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
      <span style="font-size: 13px; font-weight: 600; color: var(--text-color); margin-right: 8px;">启用模型：</span>
      <label
        v-for="model in allModels"
        :key="model.id"
        style="display: flex; align-items: center; gap: 5px; cursor: pointer; font-size: 12px; padding: 6px 14px; border-radius: 20px; transition: all 150ms;"
        :style="selectedModelIds.includes(model.id)
          ? 'background: var(--primary); color: white; box-shadow: 0 2px 8px var(--primary-glow);'
          : 'background: var(--bg-primary); color: var(--text-secondary); border: 1px solid var(--border-color);'"
      >
        <input
          type="checkbox"
          :value="model.id"
          v-model="selectedModelIds"
          style="display: none;"
        />
        {{ model.name }}
      </label>
    </div>

    <!-- 统一模型设置面板 -->
    <div v-if="useUnifiedConfig" style="padding: 12px 24px; background: var(--surface-color); border-bottom: 1px solid var(--border-color); display: flex; align-items: center; gap: 24px; flex-wrap: wrap;">
      <div style="font-weight: 600; color: var(--text-color); font-size: 13px; white-space: nowrap;">统一模型参数：</div>
      
      <div style="display: flex; gap: 32px; flex-wrap: wrap; align-items: center; flex: 1;">
        <div style="display: flex; align-items: center; gap: 12px; min-width: 250px;">
          <span style="font-size: 13px; color: var(--text-secondary); white-space: nowrap;">温度 ({{ unifiedConfig.temperature }})</span>
          <input type="range" v-model.number="unifiedConfig.temperature" min="0" max="2" step="0.1" style="flex: 1;" />
        </div>
        
        <div style="display: flex; align-items: center; gap: 12px; min-width: 250px;">
          <span style="font-size: 13px; color: var(--text-secondary); white-space: nowrap;">Top-P ({{ unifiedConfig.top_p }})</span>
          <input type="range" v-model.number="unifiedConfig.top_p" min="0" max="1" step="0.05" style="flex: 1;" />
        </div>
        
        <div style="display: flex; align-items: center; gap: 12px;">
          <span style="font-size: 13px; color: var(--text-secondary); white-space: nowrap;">思考模式 (Thinking)</span>
          <div class="toggle" :class="{ active: unifiedConfig.thinking }" @click="toggleUnifiedThinking"></div>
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
            <div style="display: flex; gap: 6px; align-items: center;">
              <button
                v-if="chatStates[modelId]?.streaming"
                class="btn btn-danger btn-sm"
                @click="stopGeneration(modelId)"
                title="停止当前模型生成"
                style="font-size: 12px; padding: 2px 8px;"
              >🛑 停止</button>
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
              <div class="toggle" :class="{ active: ensureState(modelId).config.thinking }" @click="toggleModelThinking(modelId)"></div>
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
                  <button
                    v-if="msg.isStreaming"
                    class="btn btn-danger btn-sm"
                    @click="stopGeneration(modelId)"
                    title="停止生成"
                    style="font-size: 12px; padding: 4px 8px;"
                  >🛑 停止</button>
                  <button class="btn btn-secondary btn-sm" @click="editMessage(modelId, idx)" title="编辑" style="font-size: 12px; padding: 4px 8px;" :disabled="msg.isStreaming">✏️ 编辑</button>
                  <button
                    v-if="msg.role === 'user' || msg.role === 'assistant'"
                    class="btn btn-secondary btn-sm"
                    @click="regenerateFrom(modelId, idx)"
                    title="重新生成回复"
                    style="font-size: 12px; padding: 4px 8px;"
                    :disabled="msg.isStreaming"
                  >🔄 重新生成</button>
                  <button class="btn btn-secondary btn-sm" @click="deleteTestMessage(modelId, idx)" title="删除" style="font-size: 12px; padding: 4px 8px; color: var(--danger);" :disabled="msg.isStreaming">🗑️ 删除</button>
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
                  @input="autoResize"
                  :ref="el => { if(el) setTimeout(() => autoResize(el), 50) }"
                  style="max-height: 400px; overflow-y: auto; resize: none; field-sizing: content;"
                ></textarea>
                <div style="display: flex; gap: 6px; margin-top: 6px;">
                  <button class="btn btn-primary btn-sm" @click="saveEditMessage">保存</button>
                  <button class="btn btn-secondary btn-sm" @click="editingMsg = null">取消</button>
                </div>
              </div>
              <div v-else class="msg-content">
                <div v-if="msg.reasoning_content" style="padding: 10px; background: var(--bg-tertiary); border-left: 3px solid var(--primary-color); color: var(--text-secondary); margin-bottom: 8px; font-size: 13px; white-space: pre-wrap;">{{ msg.reasoning_content }}<span class="typing-indicator" v-if="msg.isStreaming && !msg.content && (!msg.tool_calls || msg.tool_calls.length === 0)"><span></span><span></span><span></span></span></div>
                
                <template v-if="msg.role !== 'tool' && (msg.content || (!msg.reasoning_content && (!msg.tool_calls || msg.tool_calls.length === 0)))">
                  {{ msg.content }}
                  <span class="typing-indicator" v-if="msg.isStreaming && (msg.content || (!msg.reasoning_content && !msg.tool_calls))">
                    <span></span><span></span><span></span>
                  </span>
                </template>

                <!-- 渲染工具调用 -->
                <div v-if="msg.tool_calls && msg.tool_calls.length > 0" style="margin-top: 10px; display: flex; flex-direction: column; gap: 8px;">
                  <div v-for="(tc, tcIdx) in msg.tool_calls" :key="tcIdx" style="background: var(--bg-primary); border: 1px solid var(--border-color); border-radius: 6px; overflow: hidden;">
                    <div style="padding: 6px 12px; background: var(--bg-tertiary); border-bottom: 1px solid var(--border-color); font-size: 12px; font-weight: bold; color: var(--text-color); display: flex; justify-content: space-between; align-items: center;">
                      <span>🛠️ 调用工具: {{ tc.function?.name || '未知函数' }}</span>
                      <span style="font-size: 10px; color: var(--text-secondary);">ID: {{ tc.id }}</span>
                    </div>
                    <div style="padding: 10px; font-family: monospace; font-size: 12px; color: var(--text-secondary); white-space: pre-wrap;">
                      {{ tc.function?.arguments || '' }}
                    </div>
                  </div>
                  <div v-if="msg.isStreaming" class="typing-indicator" style="margin-top: 4px;"><span></span><span></span><span></span></div>
                  <!-- 添加工具返回按钮 -->
                  <div v-if="!msg.isStreaming && idx === getMessages(modelId).length - 1" style="display: flex; justify-content: flex-end; margin-top: 4px;">
                    <button class="btn btn-sm btn-secondary" @click="addToolResponseTemplate(modelId, msg)">🔧 模拟工具返回</button>
                  </div>
                </div>

                <!-- 渲染工具结果消息 -->
                <div v-if="msg.role === 'tool'" style="font-family: monospace; font-size: 13px; color: var(--text-color); white-space: pre-wrap; background: var(--bg-tertiary); padding: 8px; border-radius: 4px;">
                  <div style="font-size: 11px; color: var(--text-secondary); margin-bottom: 4px; display: flex; justify-content: space-between;">
                    <span>目标工具: {{ msg.name || '未知' }}</span>
                    <span>ID: {{ msg.tool_call_id || '未知' }}</span>
                  </div>
                  {{ msg.content }}
                  <div v-if="!msg.isStreaming && idx === getMessages(modelId).length - 1" style="display: flex; justify-content: flex-end; margin-top: 8px;">
                    <button class="btn btn-sm btn-primary" @click="continueGeneration(modelId)">🚀 继续生成</button>
                  </div>
                </div>

                <!-- 渲染错误信息反馈 -->
                <div v-if="msg.error" class="msg-error-banner">
                  <div class="msg-error-header">
                    <span class="msg-error-icon">⚠️</span>
                    <span class="msg-error-title">模型响应失败</span>
                  </div>
                  <div class="msg-error-body">{{ msg.error }}</div>
                  <div class="msg-error-actions" v-if="!msg.isStreaming">
                    <button class="btn btn-sm btn-danger" @click="retryMessage(modelId, idx)">🔄 重新生成</button>
                  </div>
                </div>
              </div>

              <!-- 统计信息 -->
              <div class="msg-stats" v-if="msg.stats">
                <span class="stat-item">⏱️ 首token: {{ msg.stats.first_token_time }}s</span>
                <span class="stat-item">⏳ 总耗时: {{ msg.stats.total_time }}s</span>
                <span class="stat-item">📊 TPM: {{ msg.stats.tokens_per_minute }}</span>
              </div>
            </div>


          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input-area">
        <!-- System Prompt -->
        <div v-if="activePanel === 'system'" style="margin-bottom: 10px; width: 100%; max-width: 800px;">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px;">
            <label class="form-label" style="margin: 0;">SYSTEM PROMPT</label>
            <button class="btn-icon btn-sm" @click="activePanel = null" style="width: 20px; height: 20px; font-size: 10px;">✕</button>
          </div>
          <textarea
            class="form-textarea"
            v-model="systemPrompt"
            placeholder="输入系统提示词..."
            @input="autoResize"
            :ref="el => { if(el) setTimeout(() => autoResize(el), 50) }"
            style="max-height: 400px; overflow-y: auto; resize: none; field-sizing: content; min-height: 60px;"
          ></textarea>
        </div>
        <!-- Variables -->
        <div v-if="activePanel === 'variables'" style="margin-bottom: 10px; width: 100%; max-width: 800px;">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px;">
            <label class="form-label" style="margin: 0;">变量 (VARIABLES) - JSON格式</label>
            <button class="btn-icon btn-sm" @click="activePanel = null" style="width: 20px; height: 20px; font-size: 10px;">✕</button>
          </div>
          <textarea
            class="form-textarea"
            v-model="variablesStr"
            placeholder="输入 JSON 格式变量，例如: {&#34;name&#34;: &#34;世界&#34;}"
            @input="autoResize"
            :ref="el => { if(el) setTimeout(() => autoResize(el), 50) }"
            style="font-family: monospace; max-height: 400px; overflow-y: auto; resize: none; field-sizing: content; min-height: 60px;"
          ></textarea>
        </div>
        <!-- Tools -->
        <div v-if="activePanel === 'tools'" style="margin-bottom: 10px; width: 100%; max-width: 800px;">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 6px;">
            <label class="form-label" style="margin: 0;">工具 (TOOLS) - JSON数组格式</label>
            <button class="btn-icon btn-sm" @click="activePanel = null" style="width: 20px; height: 20px; font-size: 10px;">✕</button>
          </div>
          <textarea
            class="form-textarea"
            v-model="toolsStr"
            placeholder="输入 JSON 格式工具数组，例如: [{&#34;type&#34;: &#34;function&#34;, ...}]"
            @input="autoResize"
            :ref="el => { if(el) setTimeout(() => autoResize(el), 50) }"
            style="font-family: monospace; max-height: 400px; overflow-y: auto; resize: none; field-sizing: content; min-height: 60px;"
          ></textarea>
        </div>
        <div class="chat-input-wrapper">
          <div style="display: flex; flex-direction: column; gap: 4px; padding-right: 8px; margin-right: 8px;">
            <button
              class="btn-icon"
              :class="{ 'btn-primary': activePanel === 'system' }"
              @click="togglePanel('system')"
              title="设置 System Prompt"
              style="font-size: 14px;"
            >📋</button>
            <button
              class="btn-icon"
              :class="{ 'btn-primary': activePanel === 'variables' }"
              @click="togglePanel('variables')"
              title="设置 变量(Variables)"
              style="font-size: 14px;"
            >🔣</button>
            <button
              class="btn-icon"
              :class="{ 'btn-primary': activePanel === 'tools' }"
              @click="togglePanel('tools')"
              title="设置 工具(Tools)"
              style="font-size: 14px;"
            >🛠️</button>
          </div>
          <textarea
            class="chat-input"
            v-model="userInput"
            @keydown.enter.exact.prevent="sendMessage"
            placeholder="输入消息，Enter 发送..."
            rows="1"
          ></textarea>
          <button
            v-if="anyStreaming"
            class="btn btn-danger"
            @click="stopAllGenerations"
            title="停止所有模型生成"
          >
            🛑 停止生成
          </button>
          <button
            v-else
            class="btn btn-primary"
            @click="sendMessage"
            :disabled="!userInput.trim()"
          >
            发送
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
        <div class="form-group" v-if="loadDatasetForm.itemId">
          <div style="display: flex; flex-direction: column; gap: 8px; margin-top: 12px; font-size: 13px;">
            <label style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
              <input type="checkbox" v-model="loadDatasetForm.loadSystem" />
              加载历史系统提示词 (System Prompt)
            </label>
            <label style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
              <input type="checkbox" v-model="loadDatasetForm.loadTools" />
              加载历史工具配置 (Tools)
            </label>
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showLoadDatasetModal = false">取消</button>
          <button class="btn btn-primary" @click="confirmLoadDatasetItem">载入</button>
        </div>
      </div>
    </div>

    <!-- 从文本载入临时对话弹窗 -->
    <div v-if="showLoadTextModal" class="modal-overlay">
      <div class="modal" style="max-width: 600px;">
        <h3 style="margin-top: 0;">从文本载入对话</h3>
        <div class="form-group">
          <label class="form-label">对话文本 (支持 JSON 或特定文本格式)</label>
          <textarea
            class="form-textarea"
            v-model="loadTextContent"
            placeholder="支持从 messages JSON 载入，或以下格式：\n--- 仅用户对话 ---\n...\n_end_\n\n或者\n--- 完整对话记录 ---\n机器人：...\n用户：..."
            rows="10"
            style="resize: vertical; font-family: monospace; min-height: 200px;"
          ></textarea>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showLoadTextModal = false">取消</button>
          <button class="btn btn-primary" @click="confirmLoadText">载入</button>
        </div>
      </div>
    </div>

    <!-- 导入大模型配置确认弹窗 -->
    <div v-if="showImportConfigModal" class="modal-overlay">
      <div class="modal" style="max-width: 500px;">
        <h3 style="margin-top: 0;">检测到请求参数，是否覆盖当前配置？</h3>
        
        <div style="margin-bottom: 16px; font-size: 13px; color: var(--text-secondary); background: var(--bg-tertiary); padding: 8px; border-radius: 4px;">
          ✓ 对话记录 (messages) 将自动导入
        </div>

        <div class="form-group" style="display: flex; flex-direction: column; gap: 10px;">
          <label v-if="importConfigData.system !== undefined" style="display: flex; align-items: flex-start; gap: 8px; cursor: pointer;">
            <input type="checkbox" v-model="importConfigData.checks.system" style="margin-top: 2px;" />
            <div style="overflow: hidden; flex: 1;">
              <div>System Prompt</div>
              <div style="font-size: 12px; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{{ importConfigData.system }}</div>
            </div>
          </label>

          <label v-if="importConfigData.tools !== undefined" style="display: flex; align-items: flex-start; gap: 8px; cursor: pointer;">
            <input type="checkbox" v-model="importConfigData.checks.tools" style="margin-top: 2px;" />
            <div>
              <div>Tools</div>
              <div style="font-size: 12px; color: var(--text-secondary);">检测到 {{ importConfigData.tools.length || 0 }} 个工具</div>
            </div>
          </label>

          <label v-if="importConfigData.temperature !== undefined" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
            <input type="checkbox" v-model="importConfigData.checks.temperature" />
            <span>温度 (Temperature): {{ importConfigData.temperature }}</span>
          </label>

          <label v-if="importConfigData.top_p !== undefined" style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
            <input type="checkbox" v-model="importConfigData.checks.top_p" />
            <span>Top-P: {{ importConfigData.top_p }}</span>
          </label>
        </div>

        <div class="modal-actions" style="margin-top: 20px;">
          <button class="btn btn-secondary" @click="showImportConfigModal = false">取消</button>
          <button class="btn btn-primary" @click="applyImportConfig">确认覆盖</button>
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

const showModelSelection = ref(true)
const allModels = ref([])
const selectedModelIds = ref([])
const userInput = ref('')
const systemPrompt = ref('')
const variablesStr = ref('')
const toolsStr = ref('')
const activePanel = ref(null) // 'system' | 'variables' | 'tools' | null

function togglePanel(panel) {
  if (activePanel.value === panel) {
    activePanel.value = null
  } else {
    activePanel.value = panel
  }
}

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

function parseTools() {
  const val = toolsStr.value.trim()
  if (!val) return undefined
  try {
    const parsed = JSON.parse(val)
    if (!Array.isArray(parsed)) {
      showToast('Tools 必须是 JSON 数组格式', 'error')
      return false
    }
    return parsed
  } catch (e) {
    showToast('Tools JSON 格式错误', 'error')
    return false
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

const roleLabels = { system: 'SYSTEM', user: 'USER', assistant: 'ASSISTANT', tool: 'TOOL' }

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
      abortController: null,
      config: {
        temperature: defaultModel ? defaultModel.temperature : 1.0,
        top_p: defaultModel ? defaultModel.top_p : 1.0,
        thinking: defaultModel ? defaultModel.thinking : false,
      }
    }
  }
  return chatStates[modelId]
}

function addToolResponseTemplate(modelId, msg) {
  const state = ensureState(modelId)
  if (!msg.tool_calls || msg.tool_calls.length === 0) return
  
  for (const tc of msg.tool_calls) {
    state.messages.push({
      role: 'tool',
      tool_call_id: tc.id,
      name: tc.function?.name,
      content: '{\n  "result": "success"\n}'
    })
  }
  scrollToBottom(modelId)
}

function getMessages(modelId) { return ensureState(modelId).messages }
function isStreaming(modelId) { return ensureState(modelId).streaming }
function getStreamingContent(modelId) { return ensureState(modelId).streamContent }
function getStreamingReasoningContent(modelId) { return ensureState(modelId).streamReasoningContent }

const anyStreaming = computed(() => {
  return selectedModelIds.value.some(id => chatStates[id]?.streaming)
})

function stopGeneration(modelId) {
  const state = chatStates[modelId]
  if (state) {
    if (state.abortController) {
      state.abortController.abort()
      state.abortController = null
    }
    state.streaming = false
    state.messages.forEach(m => {
      if (m.isStreaming) m.isStreaming = false
    })
  }
}

function stopAllGenerations() {
  for (const modelId of selectedModelIds.value) {
    stopGeneration(modelId)
  }
}

function getModelName(id) {
  return allModels.value.find(m => m.id === id)?.name || '未知模型'
}

function getModelDetail(id) {
  const m = allModels.value.find(m => m.id === id)
  return m ? m.model_name : ''
}

// 思考模式切换（含兼容性检查提示）
function getThinkingWarning(modelId, newThinkingState) {
  const model = allModels.value.find(m => m.id === modelId)
  if (!model) return null

  const param = newThinkingState ? model.thinking_on_param : model.thinking_off_param

  if (param === 'unknown') {
    return `⚠️ ${model.name} 尚未检测思考参数兼容性，切换可能无实际效果。建议在设置页对该模型执行检测。`
  }
  if (param === 'none') {
    const dir = newThinkingState ? '开启' : '关闭'
    return `⚠️ ${model.name} 不支持通过参数${dir}思考，该操作不会下发控制参数。`
  }
  return null
}

function toggleUnifiedThinking() {
  const newVal = !unifiedConfig.thinking
  unifiedConfig.thinking = newVal

  // 检查所有选中模型的兼容性
  const warnings = new Set()
  for (const modelId of selectedModelIds.value) {
    const w = getThinkingWarning(modelId, newVal)
    if (w) warnings.add(w)
  }
  if (warnings.size === 1) {
    showToast([...warnings][0], 'warning')
  } else if (warnings.size > 1) {
    showToast(`⚠️ 部分模型不支持思考参数控制，请前往设置页查看各模型的兼容性状态。`, 'warning')
  }
}

function toggleModelThinking(modelId) {
  const state = ensureState(modelId)
  const newVal = !state.config.thinking
  state.config.thinking = newVal

  const w = getThinkingWarning(modelId, newVal)
  if (w) showToast(w, 'warning')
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

async function streamResponse(modelId, targetIndex = null) {
  const state = ensureState(modelId)
  const varsObj = parseVariables()
  if (varsObj === null) return // JSON 格式错误，终止发送
  
  const toolsArr = parseTools()
  if (toolsArr === false) return // JSON 格式错误，终止发送
  
  let contextMessages = state.messages;
  
  if (targetIndex === null) {
    targetIndex = state.messages.length;
    state.messages.push({ role: 'assistant', content: '', reasoning_content: '', tool_calls: [], isStreaming: true, error: null });
    contextMessages = state.messages.slice(0, targetIndex);
  } else {
    if (state.messages[targetIndex]) {
      state.messages[targetIndex].error = null;
    }
    contextMessages = state.messages.slice(0, targetIndex);
  }

  if (state.abortController) {
    state.abortController.abort()
  }

  const controller = new AbortController()
  state.abortController = controller
  state.streaming = true

  const messages = contextMessages.map(m => ({ 
    role: m.role, 
    content: m.content !== undefined && m.content !== null ? renderTemplate(m.content, varsObj) : '',
    reasoning_content: m.reasoning_content || undefined,
    tool_calls: m.tool_calls || undefined,
    tool_call_id: m.tool_call_id || undefined,
    name: m.name || undefined
  }))

  const configSource = useUnifiedConfig.value ? unifiedConfig : state.config;

  const shouldScroll = targetIndex === state.messages.length - 1;
  
  const endpoint = targetIndex === state.messages.length - 1 ? '/api/chat/send' : '/api/chat/regenerate';

  await streamChatSSE(endpoint, { 
    model_id: modelId, 
    messages,
    temperature: configSource.temperature,
    top_p: configSource.top_p,
    thinking: configSource.thinking,
    tools: toolsArr || undefined
  }, {
    onReasoningToken(token) {
      if (state.messages[targetIndex]) {
        state.messages[targetIndex].reasoning_content = (state.messages[targetIndex].reasoning_content || '') + token
        if (shouldScroll) scrollToBottom(modelId)
      }
    },
    onToolCalls(toolCallsChunk) {
      if (state.messages[targetIndex]) {
        if (!state.messages[targetIndex].tool_calls) {
          state.messages[targetIndex].tool_calls = [];
        }
        const currentToolCalls = state.messages[targetIndex].tool_calls;
        
        const normalizedChunks = Array.isArray(toolCallsChunk) ? toolCallsChunk : [toolCallsChunk];
        for (const chunk of normalizedChunks) {
          const index = chunk.index !== undefined ? chunk.index : 0;
          if (!currentToolCalls[index]) {
            const newChunk = { ...chunk };
            newChunk.index = index;
            currentToolCalls.splice(index, 1, newChunk);
          } else {
            if (chunk.id) currentToolCalls[index].id = chunk.id;
            if (chunk.type) currentToolCalls[index].type = chunk.type;
            if (chunk.function) {
              if (!currentToolCalls[index].function) currentToolCalls[index].function = {};
              if (chunk.function.name) currentToolCalls[index].function.name = chunk.function.name;
              if (chunk.function.arguments) {
                currentToolCalls[index].function.arguments = (currentToolCalls[index].function.arguments || '') + chunk.function.arguments;
              }
            }
          }
        }
        
        if (shouldScroll) scrollToBottom(modelId)
      }
    },
    onToken(token) {
      if (state.messages[targetIndex]) {
        state.messages[targetIndex].content += token
        if (shouldScroll) scrollToBottom(modelId)
      }
    },
    onStats(stats) {
      if (state.messages[targetIndex]) {
        state.messages[targetIndex].stats = stats
        state.messages[targetIndex].isStreaming = false
      }
      state.streaming = false
      state.abortController = null
      if (shouldScroll) scrollToBottom(modelId)
    },
    onDone(res) {
      if (state.messages[targetIndex]) {
        state.messages[targetIndex].isStreaming = false
      }
      state.streaming = false
      state.abortController = null
      if (shouldScroll) scrollToBottom(modelId)
      if (res?.aborted) {
        showToast(`${getModelName(modelId)}: 已停止生成`, 'info')
      }
    },
    onError(err) {
      if (state.messages[targetIndex]) {
        state.messages[targetIndex].isStreaming = false
        state.messages[targetIndex].error = err
      }
      state.streaming = false
      state.abortController = null
      showToast(`${getModelName(modelId)}: ${err}`, 'error')
      if (shouldScroll) scrollToBottom(modelId)
    },
  }, controller.signal)
}

function retryMessage(modelId, index) {
  const state = ensureState(modelId)
  if (state.messages[index]) {
    state.messages[index].error = null
    state.messages[index].content = ''
    state.messages[index].reasoning_content = ''
    state.messages[index].tool_calls = []
    state.messages[index].isStreaming = true
    streamResponse(modelId, index)
  }
}


// 编辑消息
const editingMsg = ref(null)

function autoResize(event) {
  const el = event.target || event;
  if (!el || !el.style) return;
  el.style.height = 'auto';
  el.style.height = el.scrollHeight + 'px';
}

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
  if (index < 0 || index >= state.messages.length) return;
  
  let assistantIndex = index;
  if (state.messages[index].role !== 'assistant') {
    assistantIndex = index + 1;
  }
  
  if (assistantIndex <= 0) return;

  if (assistantIndex < state.messages.length && state.messages[assistantIndex].role === 'assistant') {
    state.messages[assistantIndex] = { role: 'assistant', content: '', reasoning_content: '', tool_calls: [], isStreaming: true };
  } else {
    state.messages.splice(assistantIndex, 0, { role: 'assistant', content: '', reasoning_content: '', tool_calls: [], isStreaming: true });
  }

  await streamResponse(modelId, assistantIndex)
}

// 继续生成（当编辑完 Tool Response 后手动触发下一轮 Assistant 回复）
async function continueGeneration(modelId) {
  const state = ensureState(modelId)
  if (state.messages.length > 0 && state.messages[state.messages.length - 1].role === 'tool') {
    await streamResponse(modelId)
  }
}

// 删除当前对话节点
function deleteTestMessage(modelId, index) {
  if (!confirm('确定删除此条消息？')) return
  ensureState(modelId).messages.splice(index, 1)
}

// 清空对话
function clearAll() {
  for (const modelId of selectedModelIds.value) {
    stopGeneration(modelId)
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
        messages: state.messages.map(m => ({ role: m.role, content: m.content, reasoning_content: m.reasoning_content, tool_calls: m.tool_calls, tool_call_id: m.tool_call_id, name: m.name })),
        system_prompt: systemPrompt.value.trim(),
        tools: toolsStr.value.trim()
      })
      
      if (saveHistoryForm.value.saveToDataset && saveHistoryForm.value.datasetId) {
        await api.createDatasetItem(saveHistoryForm.value.datasetId, {
          name: convName,
          description: "",
          messages: state.messages.map(m => ({ role: m.role, content: m.content, reasoning_content: m.reasoning_content, tool_calls: m.tool_calls, tool_call_id: m.tool_call_id, name: m.name })),
          expected_answer: "",
          variables: parseVariables() || {},
          system_prompt: systemPrompt.value.trim(),
          tools: toolsStr.value.trim()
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
  msgs = msgs.map(m => ({ role: m.role, content: m.content, reasoning_content: m.reasoning_content, tool_calls: m.tool_calls, tool_call_id: m.tool_call_id, name: m.name }))

  if (saveDatasetForm.value.useLastAsExpected && msgs[msgs.length - 1].role === 'assistant') {
    expected = msgs.pop().content
  }

  try {
    await api.createDatasetItem(saveDatasetForm.value.datasetId, {
      name: saveDatasetForm.value.name,
      description: saveDatasetForm.value.description,
      messages: msgs,
      expected_answer: expected,
      variables: {},
      system_prompt: systemPrompt.value.trim(),
      tools: toolsStr.value.trim()
    })
    showToast('成功保存到数据集！')
    showSaveDatasetModal.value = false
  } catch (e) {
    showToast(e.message, 'error')
  }
}

// ====== 载入用例逻辑 ======
const showLoadDatasetModal = ref(false)
const loadDatasetForm = ref({ datasetId: '', itemId: '', loadSystem: true, loadTools: true })
const datasetItemsForLoad = ref([])

async function openLoadDatasetModal() {
  loadDatasetForm.value = { datasetId: '', itemId: '', loadSystem: true, loadTools: true }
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
  if (Object.keys(item.variables).length > 0) activePanel.value = 'variables'
  
  // 回填 system prompt 和 tools
  if (loadDatasetForm.value.loadSystem && item.system_prompt) {
    systemPrompt.value = item.system_prompt
    activePanel.value = 'system'
  }
  if (loadDatasetForm.value.loadTools && item.tools) {
    toolsStr.value = item.tools
    activePanel.value = 'tools'
  }
  
  // 给每一个选中的模型同步 messages
  for (const modelId of selectedModelIds.value) {
    const state = ensureState(modelId)
    // 深拷贝 messages
    state.messages = JSON.parse(JSON.stringify(item.messages))
  }
  
  showLoadDatasetModal.value = false
  showToast('载入成功！')
}

// ====== 从文本载入逻辑 ======
const showLoadTextModal = ref(false)
const loadTextContent = ref('')
const showImportConfigModal = ref(false)
const importConfigData = ref({ checks: {} })

function openLoadTextModal() {
  loadTextContent.value = ''
  showLoadTextModal.value = true
}

function extractLLMPayload(text) {
  let start = text.indexOf('{');
  while (start !== -1) {
    let braceCount = 0;
    let end = -1;
    let inString = false;
    let stringChar = null;
    let escape = false;

    for (let i = start; i < text.length; i++) {
      const char = text[i];
      if (escape) {
        escape = false;
        continue;
      }
      if (char === '\\') {
        escape = true;
        continue;
      }
      if (char === '"' || char === "'") {
        if (!inString) {
          inString = true;
          stringChar = char;
        } else if (stringChar === char) {
          inString = false;
        }
      }
      
      if (!inString) {
        if (char === '{') braceCount++;
        else if (char === '}') braceCount--;
        
        if (braceCount === 0) {
          end = i;
          break;
        }
      }
    }
    
    if (end !== -1) {
      const candidate = text.substring(start, end + 1);
      try {
        const fn = new Function("True", "False", "None", "return " + candidate);
        const obj = fn(true, false, null);
        if (obj && obj.messages && Array.isArray(obj.messages)) {
          return obj;
        }
      } catch (e) {
        // ignore and try next '{'
      }
    }
    start = text.indexOf('{', start + 1);
  }
  return null;
}

function applyImportMessages(messagesToLoad, sysPrompt) {
  let finalMessages = JSON.parse(JSON.stringify(messagesToLoad))
  // 如果没有带入新的 system 并且当前有 system prompt
  if (finalMessages.length > 0 && finalMessages[0].role !== 'system') {
    const currentSys = sysPrompt !== undefined ? sysPrompt : systemPrompt.value;
    if (currentSys && currentSys.trim()) {
      finalMessages.unshift({ role: 'system', content: currentSys.trim() })
    }
  }

  for (const modelId of selectedModelIds.value) {
    const state = ensureState(modelId)
    state.messages = JSON.parse(JSON.stringify(finalMessages))
  }
}

function applyImportConfig() {
  const data = importConfigData.value
  
  if (data.checks.system && data.system !== undefined) {
    systemPrompt.value = data.system
    activePanel.value = 'system'
  }
  
  if (data.checks.tools && data.tools !== undefined) {
    toolsStr.value = JSON.stringify(data.tools, null, 2)
    activePanel.value = 'tools'
  }
  
  if (data.checks.temperature && data.temperature !== undefined) {
    if (useUnifiedConfig.value) {
      unifiedConfig.temperature = data.temperature
    } else {
      for (const modelId of selectedModelIds.value) {
        ensureState(modelId).config.temperature = data.temperature
      }
    }
  }
  
  if (data.checks.top_p && data.top_p !== undefined) {
    if (useUnifiedConfig.value) {
      unifiedConfig.top_p = data.top_p
    } else {
      for (const modelId of selectedModelIds.value) {
        ensureState(modelId).config.top_p = data.top_p
      }
    }
  }
  
  const sysToUse = data.checks.system ? data.system : systemPrompt.value;
  applyImportMessages(data.messages, sysToUse)
  
  showImportConfigModal.value = false
  showToast('覆盖并载入成功！')
}

function confirmLoadText() {
  if (!loadTextContent.value.trim()) return showToast('请输入内容', 'error')
  if (selectedModelIds.value.length === 0) return showToast('请先选择要测试的模型', 'error')

  const text = loadTextContent.value.trim()

  // 尝试提取大模型 payload
  const payload = extractLLMPayload(text)
  if (payload) {
    const data = { checks: {}, messages: [] }
    let hasExtraConfig = false;
    
    let sysPrompt = undefined
    const sysIndex = payload.messages.findIndex(m => m.role === 'system')
    if (sysIndex !== -1) {
      sysPrompt = payload.messages[sysIndex].content
      payload.messages.splice(sysIndex, 1)
      data.system = sysPrompt
      data.checks.system = !systemPrompt.value.trim()
      hasExtraConfig = true;
    }
    
    data.messages = payload.messages;
    
    if (payload.tools !== undefined) {
      data.tools = payload.tools;
      data.checks.tools = !toolsStr.value.trim();
      hasExtraConfig = true;
    }
    
    if (payload.temperature !== undefined) {
      data.temperature = payload.temperature;
      data.checks.temperature = true;
      hasExtraConfig = true;
    }
    
    if (payload.top_p !== undefined) {
      data.top_p = payload.top_p;
      data.checks.top_p = true;
      hasExtraConfig = true;
    }
    
    if (hasExtraConfig) {
      importConfigData.value = data
      showImportConfigModal.value = true
      showLoadTextModal.value = false
      return
    } else {
      applyImportMessages(data.messages, systemPrompt.value)
      showLoadTextModal.value = false
      showToast('载入成功！')
      return
    }
  }

  let parsedMessages = []
  
  // 首先尝试作为 JSON 解析
  if (text.startsWith('[') && text.endsWith(']')) {
    try {
      parsedMessages = JSON.parse(text)
    } catch(e) {
      return showToast('JSON 解析失败', 'error')
    }
  } else {
    // 按行解析文本
    const lines = text.split('\n')
    let currentSection = null
    for (const line of lines) {
      if (line.startsWith('--- 仅用户对话 ---')) {
        currentSection = 'user_only'
        continue
      } else if (line.startsWith('--- 完整对话记录 ---')) {
        currentSection = 'full_record'
        parsedMessages = [] // 如果同时包含，优先采纳完整对话，清空前面的记录
        continue
      } else if (line.startsWith('_end_')) {
        if (currentSection === 'user_only') currentSection = null
        continue
      }

      if (currentSection === 'user_only' && line.trim()) {
        parsedMessages.push({ role: 'user', content: line.trim() })
      } else if (currentSection === 'full_record' && line.trim()) {
        let content = line.trim()
        const userMatch = content.match(/^用户\s*[：:]\s*(.*)/);
        const botMatch = content.match(/^机器人\s*[：:]\s*(.*)/);
        if (userMatch) {
          parsedMessages.push({ role: 'user', content: userMatch[1].trim() })
        } else if (botMatch) {
          let botContent = botMatch[1].replace('/data/process_record/键盘音1.wav', '')
          parsedMessages.push({ role: 'assistant', content: botContent.trim() })
        } else if (parsedMessages.length > 0) {
          parsedMessages[parsedMessages.length - 1].content += '\n' + content
        }
      }
    }
    if (parsedMessages.length === 0) {
      return showToast('无法识别的内容格式', 'error')
    }
  }
  
  if (parsedMessages.length === 0) return showToast('未解析到任何消息', 'error')

  applyImportMessages(parsedMessages, systemPrompt.value)
  
  showLoadTextModal.value = false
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
