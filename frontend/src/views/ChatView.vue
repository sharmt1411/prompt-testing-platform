<template>
  <div style="display: flex; flex-direction: column; height: 100%;">
    <!-- 顶部工具栏 -->
    <div class="page-header" style="gap: 12px; flex-wrap: wrap;">
      <h1 class="page-title">💬 对话测试</h1>
      <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-left: auto;">
        <button class="btn btn-sm" @click="showModelSelection = !showModelSelection" :class="showModelSelection ? 'btn-primary' : 'btn-secondary'">
          🤖 选择模型 ({{selectedModelIds.length}})
        </button>
        <button class="btn btn-sm" @click="useUnifiedConfig = !useUnifiedConfig" title="统一模型设置" :class="useUnifiedConfig ? 'btn-primary' : 'btn-secondary'">
          ⚙️ 统一设置
        </button>
        <button
          class="btn btn-sm"
          @click="syncScrollEnabled = !syncScrollEnabled"
          :class="syncScrollEnabled ? 'btn-primary' : 'btn-secondary'"
          title="开启后，滚动某一列时其他模型列将根据消息内容自动对齐滚动"
        >
          🔗 内容同步滚动
        </button>
        <button
          class="btn btn-secondary btn-sm"
          @click="toggleAllToolsFold"
          :title="globalFoldTools ? '展开所有工具调用与返回结果' : '折叠所有工具调用与返回结果'"
        >
          {{ globalFoldTools ? '📂 展开工具' : '📁 折叠工具' }}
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
            <div style="display: flex; align-items: center; justify-content: space-between; color: var(--text-secondary); margin-bottom: 10px;">
              <span>思考模式 (Thinking)</span>
              <div class="toggle" :class="{ active: ensureState(modelId).config.thinking }" @click="toggleModelThinking(modelId)"></div>
            </div>
            <!-- 按渠道展示思考强度快捷选项 -->
            <div v-if="getThinkingEffortOptions(modelId).length > 0" style="margin-bottom: 10px;">
              <div style="display: flex; justify-content: space-between; margin-bottom: 4px; color: var(--text-secondary);">
                <span>{{ getThinkingEffortLabel(modelId) }}</span>
              </div>
              <select class="form-select" v-model="ensureState(modelId).config.thinking_effort" style="font-size: 12px; padding: 4px 8px;">
                <option value="">跟随模型配置</option>
                <option v-for="opt in getThinkingEffortOptions(modelId)" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
              </select>
            </div>
            <!-- 自定义请求参数 (JSON，测试时深度合并) -->
            <div>
              <div style="display: flex; justify-content: space-between; margin-bottom: 4px; color: var(--text-secondary);">
                <span>自定义请求参数 (JSON)</span>
                <span v-if="ensureState(modelId).config.extra_params_error" style="color: var(--danger); font-size: 11px;">格式错误</span>
              </div>
              <textarea
                class="form-textarea"
                v-model="ensureState(modelId).config.extra_params_text"
                @input="validateModelExtraParams(modelId)"
                :placeholder="getExtraParamsPlaceholder(modelId)"
                rows="3"
                style="font-family: monospace; font-size: 11px; line-height: 1.45; width: 100%; resize: vertical;"
              ></textarea>
            </div>
          </div>

          <!-- 抽离置顶的独立 System Prompt 栏 -->
          <div class="sticky-system-bar">
            <div class="sticky-system-header" @click="ensureState(modelId).showSystemEditor = !ensureState(modelId).showSystemEditor">
              <div style="display: flex; align-items: center; gap: 6px; overflow: hidden; flex: 1;">
                <span class="badge" style="background: rgba(20, 184, 166, 0.15); color: var(--primary); font-size: 10px; flex-shrink: 0;">📋 SYSTEM</span>
                <span class="sticky-system-preview" v-if="getModelSystemPrompt(modelId)">
                  {{ getModelSystemPrompt(modelId) }}
                </span>
                <span v-else style="font-size: 12px; color: var(--text-muted); font-style: italic;">未设置系统提示词（点击展开编辑）</span>
              </div>
              <div style="display: flex; align-items: center; gap: 6px; flex-shrink: 0;" @click.stop>
                <span v-if="getModelSystemPrompt(modelId)" style="font-size: 11px; color: var(--text-muted);">
                  {{ getModelSystemPrompt(modelId).length }}字
                </span>
                <button
                  class="btn btn-secondary btn-sm"
                  style="padding: 2px 6px; font-size: 11px;"
                  @click="syncSystemPromptToAll(getModelSystemPrompt(modelId), modelId)"
                  title="将当前模型的 System Prompt 同步覆盖到全局及所有模型"
                >🔄 同步到全部</button>
                <button
                  class="btn btn-sm"
                  :class="ensureState(modelId).showSystemEditor ? 'btn-primary' : 'btn-secondary'"
                  style="padding: 2px 8px; font-size: 11px;"
                  @click="ensureState(modelId).showSystemEditor = !ensureState(modelId).showSystemEditor"
                >
                  {{ ensureState(modelId).showSystemEditor ? '收起 ▲' : '📖 展开 / 编辑 ▼' }}
                </button>
              </div>
            </div>
            <div v-if="ensureState(modelId).showSystemEditor" class="sticky-system-body">
              <textarea
                class="form-textarea"
                :value="getModelSystemPrompt(modelId)"
                @input="onModelSystemInput(modelId, $event.target.value)"
                placeholder="输入当前模型专属的 System Prompt..."
                style="font-size: 13px; line-height: 1.6; height: 280px; max-height: 42vh; min-height: 140px; overflow-y: auto; resize: vertical;"
              ></textarea>
            </div>
          </div>

          <!-- 消息列表 -->
          <div
            class="chat-messages"
            :ref="el => setMsgRef(modelId, el)"
            @mouseenter="activeScrollModelId = modelId"
            @scroll="onColumnScroll(modelId, $event)"
          >
            <!-- 已折叠历史消息提示条 -->
            <div
              v-if="getCollapsedCount(modelId) > 0"
              class="collapsed-history-banner"
              @click="unfoldHistory(modelId)"
            >
              <span>📁 已折叠此前 <b>{{ getCollapsedCount(modelId) }}</b> 条历史消息（重测时仍会完整作为上下文发送）</span>
              <div style="display: flex; gap: 6px;" @click.stop>
                <button class="btn btn-secondary btn-sm" style="padding: 2px 8px; font-size: 11px;" @click="unfoldHistoryStep(modelId, 4)">➕ 展开近4条</button>
                <button class="btn btn-primary btn-sm" style="padding: 2px 8px; font-size: 11px;" @click="unfoldHistory(modelId)">⬇️ 全部展开</button>
              </div>
            </div>

            <template v-for="(msg, idx) in getMessages(modelId)" :key="idx">
              <div
                v-if="msg.role !== 'system' && idx >= (ensureState(modelId).collapsedBeforeIdx || 0)"
                class="chat-message"
                :class="[msg.role, { 'is-anchor-msg': isMessageAnchor(modelId, idx) }]"
                :data-msg-idx="idx"
              >
                <div class="msg-role">
                  <span class="msg-index-badge">#{{ getVisibleTurnNumber(modelId, idx) }}</span>
                  <span>{{ roleLabels[msg.role] || msg.role }}</span>
                  <span v-if="isMessageAnchor(modelId, idx)" class="badge badge-primary" style="font-size: 10px; padding: 1px 6px;">🎯 重测锚点</span>

                  <div class="msg-actions">
                    <button
                      v-if="msg.isStreaming"
                      class="btn btn-danger btn-sm"
                      @click="stopGeneration(modelId)"
                      title="停止生成"
                      style="font-size: 11px; padding: 3px 6px;"
                    >🛑 停止</button>
                    <button
                      v-if="hasPriorVisibleMessages(modelId, idx)"
                      class="btn btn-secondary btn-sm"
                      @click="foldBeforeMessage(modelId, idx)"
                      title="折叠此条消息之前的所有历史对话（不删除数据）"
                      style="font-size: 11px; padding: 3px 6px;"
                    >⬆️ 折叠此前</button>
                    <button
                      v-if="selectedModelIds.length > 1"
                      class="btn btn-secondary btn-sm"
                      @click="alignOtherColumnsToMessage(modelId, idx, true)"
                      title="将其他模型列按内容匹配同步滚动对齐到此条消息"
                      style="font-size: 11px; padding: 3px 6px;"
                    >📍 对齐</button>
                    <button
                      v-if="msg.role === 'user' || msg.role === 'assistant'"
                      class="btn btn-sm"
                      :class="isMessageAnchor(modelId, idx) ? 'btn-primary' : 'btn-secondary'"
                      @click="setAnchorMessage(modelId, idx)"
                      title="设为重测锚点，方便修改提示词后在底部一键从此处重测"
                      style="font-size: 11px; padding: 3px 6px;"
                    >🎯 锚点</button>
                    <button
                      class="btn btn-secondary btn-sm"
                      @click="editMessage(modelId, idx)"
                      title="编辑"
                      style="font-size: 11px; padding: 3px 6px;"
                      :disabled="msg.isStreaming"
                    >✏️ 编辑</button>
                    <button
                      v-if="msg.role === 'user' || msg.role === 'assistant'"
                      class="btn btn-secondary btn-sm"
                      @click="regenerateFrom(modelId, idx, true)"
                      title="从此处重新生成回复（保留后续对话）"
                      style="font-size: 11px; padding: 3px 6px;"
                      :disabled="msg.isStreaming"
                    >🔄 重新生成</button>
                    <button
                      class="btn btn-secondary btn-sm"
                      @click="deleteTestMessage(modelId, idx)"
                      title="删除"
                      style="font-size: 11px; padding: 3px 6px; color: var(--danger);"
                      :disabled="msg.isStreaming"
                    >🗑️</button>
                  </div>
                </div>

                <!-- 编辑模式 -->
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

                <!-- 正常展示模式 -->
                <div v-else class="msg-content">
                  <!-- 思考过程（支持折叠） -->
                  <div v-if="msg.reasoning_content" class="collapsible-block reasoning-block">
                    <div class="collapsible-header" @click="toggleMsgFold(msg, 'reasoning')">
                      <span>💭 思考过程 ({{ msg.reasoning_content.length }} 字)</span>
                      <span style="font-size: 11px; color: var(--text-muted);">
                        {{ isMsgPartFolded(msg, 'reasoning') ? '展开 ▼' : '收起 ▲' }}
                      </span>
                    </div>
                    <div v-if="!isMsgPartFolded(msg, 'reasoning')" class="collapsible-body" style="border-left: 3px solid var(--primary); color: var(--text-secondary); font-size: 13px;">
                      {{ msg.reasoning_content }}<span class="typing-indicator" v-if="msg.isStreaming && !msg.content && (!msg.tool_calls || msg.tool_calls.length === 0)"><span></span><span></span><span></span></span>
                    </div>
                  </div>
                  
                  <!-- 普通文本内容 -->
                  <template v-if="msg.role !== 'tool' && (msg.content || (!msg.reasoning_content && (!msg.tool_calls || msg.tool_calls.length === 0)))">
                    {{ msg.content }}
                    <span class="typing-indicator" v-if="msg.isStreaming && (msg.content || (!msg.reasoning_content && !msg.tool_calls))">
                      <span></span><span></span><span></span>
                    </span>
                  </template>

                  <!-- 渲染工具调用（支持参数折叠） -->
                  <div v-if="msg.tool_calls && msg.tool_calls.length > 0" style="margin-top: 8px; display: flex; flex-direction: column; gap: 6px;">
                    <div v-for="(tc, tcIdx) in msg.tool_calls" :key="tcIdx" class="tool-call-card">
                      <div class="tool-call-header" @click="toggleToolCallFold(msg, tcIdx)">
                        <div style="display: flex; align-items: center; gap: 6px; overflow: hidden; flex: 1;">
                          <span style="font-weight: 600; color: var(--text-color); flex-shrink: 0;">🛠️ 调用: {{ tc.function?.name || '未知函数' }}</span>
                          <span v-if="isToolCallFolded(msg, tcIdx, tc)" class="tool-inline-preview">
                            {{ formatSingleLinePreview(tc.function?.arguments, 60) }}
                          </span>
                        </div>
                        <div style="display: flex; align-items: center; gap: 8px; flex-shrink: 0;">
                          <span v-if="tc.id" style="font-size: 10px; color: var(--text-muted);">ID: {{ tc.id }}</span>
                          <span style="font-size: 11px; color: var(--primary);">
                            {{ isToolCallFolded(msg, tcIdx, tc) ? '展开 ▼' : '收起 ▲' }}
                          </span>
                        </div>
                      </div>
                      <div v-if="!isToolCallFolded(msg, tcIdx, tc)" class="tool-call-body">
                        {{ tc.function?.arguments || '' }}
                      </div>
                    </div>
                    <div v-if="msg.isStreaming" class="typing-indicator" style="margin-top: 4px;"><span></span><span></span><span></span></div>
                    <!-- 添加工具返回按钮 -->
                    <div v-if="!msg.isStreaming && idx === getMessages(modelId).length - 1" style="display: flex; justify-content: flex-end; margin-top: 4px;">
                      <button class="btn btn-sm btn-secondary" @click="addToolResponseTemplate(modelId, msg)">🔧 模拟工具返回</button>
                    </div>
                  </div>

                  <!-- 渲染工具结果消息（默认折叠，操作外置） -->
                  <div v-if="msg.role === 'tool'" class="tool-result-card">
                    <div class="tool-result-header" @click="toggleMsgFold(msg, 'tool')">
                      <div style="display: flex; align-items: center; gap: 6px; overflow: hidden; flex: 1;">
                        <span style="font-weight: 600; color: var(--text-color); flex-shrink: 0;">
                          🔧 工具返回{{ resolveToolName(getMessages(modelId), msg, idx) ? ': ' + resolveToolName(getMessages(modelId), msg, idx) : '' }}
                        </span>
                        <span v-if="isToolResultFolded(msg)" class="tool-inline-preview">
                          {{ formatSingleLinePreview(msg.content, 65) }}
                        </span>
                      </div>
                      <div style="display: flex; align-items: center; gap: 8px; flex-shrink: 0;">
                        <span style="font-size: 10px; color: var(--text-muted);" v-if="msg.content">{{ msg.content.length }} 字符</span>
                        <span style="font-size: 10px; color: var(--text-muted);" v-if="msg.tool_call_id">ID: {{ msg.tool_call_id }}</span>
                        <span style="font-size: 11px; color: var(--primary); font-weight: 500;">
                          {{ isToolResultFolded(msg) ? '展开 ▼' : '收起 ▲' }}
                        </span>
                      </div>
                    </div>
                    <div v-if="!isToolResultFolded(msg)" class="tool-result-body">
                      {{ msg.content }}
                    </div>
                    <div v-if="!msg.isStreaming && idx === getMessages(modelId).length - 1" style="display: flex; justify-content: flex-end; padding: 6px 10px; border-top: 1px solid var(--border-color); background: var(--bg-secondary);">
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
            </template>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="chat-input-area">
        <!-- 重测锚点快捷控制栏（免滚动直接重测与定位） -->
        <div v-if="anchorInfo" class="anchor-quick-bar">
          <div style="display: flex; align-items: center; gap: 8px; overflow: hidden; flex: 1;">
            <span class="badge badge-primary" style="flex-shrink: 0;">🎯 重测锚点</span>
            <span style="font-size: 12px; font-weight: 600; color: var(--text-color); flex-shrink: 0;">
              {{ roleLabels[anchorInfo.role] || anchorInfo.role }}:
            </span>
            <span style="font-size: 12px; color: var(--text-secondary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
              {{ anchorInfo.preview }}
            </span>
          </div>
          <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap; flex-shrink: 0;">
            <button
              class="btn btn-secondary btn-sm"
              style="padding: 3px 8px; font-size: 11px;"
              @click="scrollToAnchorAll"
              title="将所有模型列按内容匹配滚动定位到锚点消息"
            >📍 定位到锚点</button>
            <button
              class="btn btn-secondary btn-sm"
              style="padding: 3px 8px; font-size: 11px;"
              @click="foldBeforeAnchorAll"
              title="折叠各模型列在锚点之前的历史消息"
            >⬆️ 折叠锚点前</button>
            <button
              class="btn btn-primary btn-sm"
              style="padding: 3px 10px; font-size: 12px;"
              :disabled="anyStreaming"
              @click="regenerateFromAnchorAll"
              title="所有已选模型同步从该锚点重新生成回复（保留后续消息）"
            >⚡ 全模型从锚点重测</button>
            <template v-if="selectedModelIds.length > 1">
              <button
                v-for="mId in selectedModelIds"
                :key="mId"
                class="btn btn-secondary btn-sm"
                style="padding: 3px 8px; font-size: 11px;"
                :disabled="chatStates[mId]?.streaming"
                @click="regenerateFromAnchorSingle(mId)"
                :title="`仅让 ${getModelName(mId)} 从锚点重新生成`"
              >🔄 {{ getModelName(mId) }}</button>
            </template>
            <button
              class="btn-icon btn-sm"
              style="width: 22px; height: 22px; font-size: 11px;"
              @click="anchorInfo = null"
              title="取消锚点"
            >✕</button>
          </div>
        </div>

        <!-- System Prompt 底部悬浮弹出面板（不挤压对话流、两侧不留白底、支持大高度与全展开） -->
        <div v-if="activePanel === 'system'" class="floating-input-panel" :class="{ 'full-width': panelFullWidth }">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 10px; flex-wrap: wrap; gap: 8px;">
            <div style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
              <label class="form-label" style="margin: 0; margin-right: 4px;">📋 SYSTEM PROMPT:</label>
              <button
                class="btn btn-sm"
                style="padding: 3px 10px; font-size: 11px;"
                :class="systemPanelTarget === 'all' ? 'btn-primary' : 'btn-secondary'"
                @click="systemPanelTarget = 'all'"
              >🌐 全局 / 全部同步</button>
              <button
                v-for="mId in selectedModelIds"
                :key="mId"
                class="btn btn-sm"
                style="padding: 3px 10px; font-size: 11px;"
                :class="systemPanelTarget === mId ? 'btn-primary' : 'btn-secondary'"
                @click="systemPanelTarget = mId"
              >🤖 {{ getModelName(mId) }}</button>
            </div>
            <div style="display: flex; align-items: center; gap: 6px;">
              <button
                v-if="systemPanelTarget !== 'all'"
                class="btn btn-secondary btn-sm"
                style="padding: 3px 8px; font-size: 11px;"
                @click="syncSystemPromptToAll(currentBottomSystemPrompt, systemPanelTarget)"
                title="将当前正在编辑的模型提示词同步覆盖到所有模型"
              >🔄 同步当前到所有模型</button>
              <button
                class="btn btn-secondary btn-sm"
                style="padding: 3px 8px; font-size: 11px;"
                @click="panelFullHeight = !panelFullHeight"
                title="切换高度限制，方便长提示词完整展开编辑"
              >{{ panelFullHeight ? '↕ 恢复适中高' : '↕ 完全展开' }}</button>
              <button
                class="btn btn-secondary btn-sm"
                style="padding: 3px 8px; font-size: 11px;"
                @click="panelFullWidth = !panelFullWidth"
                title="切换面板宽度"
              >{{ panelFullWidth ? '↔ 居中宽屏' : '↔ 铺满全宽' }}</button>
              <button class="btn-icon btn-sm" @click="activePanel = null" style="width: 24px; height: 24px; font-size: 12px;">✕</button>
            </div>
          </div>
          <textarea
            class="form-textarea"
            :value="currentBottomSystemPrompt"
            @input="onBottomSystemInput($event.target.value)"
            :placeholder="systemPanelTarget === 'all' ? '输入全局系统提示词（将实时同步给所有选中模型）...' : `正在独立编辑 ${getModelName(systemPanelTarget)} 的系统提示词...`"
            :style="panelFullHeight
              ? 'font-size: 13.5px; line-height: 1.6; height: calc(100vh - 250px); max-height: calc(100vh - 250px); min-height: 260px; overflow-y: auto; resize: vertical;'
              : 'font-size: 13.5px; line-height: 1.6; height: 340px; max-height: calc(100vh - 260px); min-height: 180px; overflow-y: auto; resize: vertical;'"
          ></textarea>
          <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 8px; font-size: 11px; color: var(--text-muted);">
            <span v-if="systemPanelTarget === 'all'">💡 当前处于「全部同步」模式：输入内容会实时应用到所有已选模型。如需单独微调某模型，请点击上方对应模型按钮。</span>
            <span v-else>💡 当前正在单独修改 <b>{{ getModelName(systemPanelTarget) }}</b> 的提示词，其他模型不受影响。</span>
            <span>{{ currentBottomSystemPrompt.length }} 字符</span>
          </div>
        </div>

        <!-- Variables 底部悬浮弹出面板 -->
        <div v-if="activePanel === 'variables'" class="floating-input-panel" :class="{ 'full-width': panelFullWidth }">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
            <label class="form-label" style="margin: 0;">🔣 变量 (VARIABLES) - JSON格式</label>
            <div style="display: flex; align-items: center; gap: 6px;">
              <button class="btn btn-secondary btn-sm" style="padding: 3px 8px; font-size: 11px;" @click="panelFullHeight = !panelFullHeight">
                {{ panelFullHeight ? '↕ 恢复适中高' : '↕ 完全展开' }}
              </button>
              <button class="btn btn-secondary btn-sm" style="padding: 3px 8px; font-size: 11px;" @click="panelFullWidth = !panelFullWidth">
                {{ panelFullWidth ? '↔ 居中宽屏' : '↔ 铺满全宽' }}
              </button>
              <button class="btn-icon btn-sm" @click="activePanel = null" style="width: 24px; height: 24px; font-size: 12px;">✕</button>
            </div>
          </div>
          <textarea
            class="form-textarea"
            v-model="variablesStr"
            placeholder="输入 JSON 格式变量，例如: {&#34;name&#34;: &#34;世界&#34;}"
            :style="panelFullHeight
              ? 'font-family: monospace; font-size: 13px; height: calc(100vh - 250px); max-height: calc(100vh - 250px); min-height: 220px; overflow-y: auto; resize: vertical;'
              : 'font-family: monospace; font-size: 13px; height: 280px; max-height: calc(100vh - 260px); min-height: 160px; overflow-y: auto; resize: vertical;'"
          ></textarea>
        </div>

        <!-- Tools 底部悬浮弹出面板 -->
        <div v-if="activePanel === 'tools'" class="floating-input-panel" :class="{ 'full-width': panelFullWidth }">
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
            <label class="form-label" style="margin: 0;">🛠️ 工具 (TOOLS) - JSON数组格式</label>
            <div style="display: flex; align-items: center; gap: 6px;">
              <button class="btn btn-secondary btn-sm" style="padding: 3px 8px; font-size: 11px;" @click="panelFullHeight = !panelFullHeight">
                {{ panelFullHeight ? '↕ 恢复适中高' : '↕ 加大高度' }}
              </button>
              <button class="btn btn-secondary btn-sm" style="padding: 3px 8px; font-size: 11px;" @click="panelFullWidth = !panelFullWidth">
                {{ panelFullWidth ? '↔ 居中宽屏' : '↔ 铺满全宽' }}
              </button>
              <button class="btn-icon btn-sm" @click="activePanel = null" style="width: 24px; height: 24px; font-size: 12px;">✕</button>
            </div>
          </div>
          <textarea
            class="form-textarea"
            v-model="toolsStr"
            placeholder="输入 JSON 格式工具数组，例如: [{&#34;type&#34;: &#34;function&#34;, ...}]"
            :style="panelFullHeight
              ? 'font-family: monospace; font-size: 13px; height: calc(100vh - 250px); max-height: calc(100vh - 250px); min-height: 260px; overflow-y: auto; resize: vertical;'
              : 'font-family: monospace; font-size: 13px; height: 340px; max-height: calc(100vh - 260px); min-height: 180px; overflow-y: auto; resize: vertical;'"
          ></textarea>
        </div>

        <div class="chat-input-wrapper">
          <div style="display: flex; flex-direction: column; gap: 4px; padding-right: 8px; margin-right: 8px;">
            <button
              class="btn-icon"
              :class="{ 'btn-primary': activePanel === 'system' }"
              @click="togglePanel('system')"
              title="设置 System Prompt（支持按模型独立切换或全局同步）"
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
              #{{ idx + 1 }} {{ item.name || '未命名用例' }} ({{ item.messages?.length || 0 }}条消息)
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
const systemPanelTarget = ref('all') // 'all' | modelId
const panelFullHeight = ref(false)
const panelFullWidth = ref(false)

// 同步滚动与折叠控制
const syncScrollEnabled = ref(true)
const activeScrollModelId = ref(null)
let isProgrammaticScroll = false
const globalFoldTools = ref(true)

// 重测锚点信息
const anchorInfo = ref(null) // { sourceModelId, sourceIdx, role, content, preview, prevUserContent, nextUserContent }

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
const chatStates = reactive({})

function ensureState(modelId) {
  if (!chatStates[modelId]) {
    const defaultModel = allModels.value.find(m => m.id === modelId)
    chatStates[modelId] = { 
      messages: [], 
      systemPrompt: systemPrompt.value || '',
      showSystemEditor: false,
      systemFullExpand: false,
      collapsedBeforeIdx: 0,
      streaming: false, 
      streamContent: '',
      streamReasoningContent: '',
      showConfig: false,
      abortController: null,
      config: {
        temperature: defaultModel ? defaultModel.temperature : 1.0,
        top_p: defaultModel ? defaultModel.top_p : 1.0,
        thinking: defaultModel ? defaultModel.thinking : false,
        thinking_effort: '',
        extra_params_text: (defaultModel && defaultModel.extra_params && Object.keys(defaultModel.extra_params).length > 0)
          ? JSON.stringify(defaultModel.extra_params, null, 2)
          : '',
        extra_params_error: '',
      }
    }
  }
  return chatStates[modelId]
}

// ====== 独立与全局 System Prompt 管理 ======
function getModelSystemPrompt(modelId) {
  const state = ensureState(modelId)
  const sysMsg = state.messages.find(m => m.role === 'system')
  if (sysMsg !== undefined) {
    return sysMsg.content || ''
  }
  return state.systemPrompt || ''
}

function setModelSystemPrompt(modelId, newContent) {
  const state = ensureState(modelId)
  state.systemPrompt = newContent
  const sysIdx = state.messages.findIndex(m => m.role === 'system')
  if (sysIdx !== -1) {
    state.messages[sysIdx].content = newContent
  } else if (state.messages.length > 0 && newContent.trim() !== '') {
    state.messages.unshift({ role: 'system', content: newContent })
    if (state.collapsedBeforeIdx > 0) {
      state.collapsedBeforeIdx += 1
    }
    if (anchorInfo.value && anchorInfo.value.sourceModelId === modelId) {
      anchorInfo.value.sourceIdx += 1
    }
  }
}

function onModelSystemInput(modelId, val) {
  setModelSystemPrompt(modelId, val)
}

const currentBottomSystemPrompt = computed(() => {
  if (systemPanelTarget.value === 'all') {
    return systemPrompt.value
  }
  return getModelSystemPrompt(systemPanelTarget.value)
})

function onBottomSystemInput(val) {
  if (systemPanelTarget.value === 'all') {
    systemPrompt.value = val
    for (const mId of selectedModelIds.value) {
      setModelSystemPrompt(mId, val)
    }
  } else {
    setModelSystemPrompt(systemPanelTarget.value, val)
  }
}

function syncSystemPromptToAll(content, fromModelId = null) {
  systemPrompt.value = content
  for (const mId of selectedModelIds.value) {
    setModelSystemPrompt(mId, content)
  }
  const fromName = fromModelId ? ` (${getModelName(fromModelId)})` : ''
  showToast(`已将系统提示词${fromName}同步到所有模型`)
}

// ====== 工具调用、工具结果与思考过程折叠逻辑 ======
function resolveToolName(messages, msg, idx) {
  if (!msg) return ''
  if (msg.name && msg.name !== '未知') return msg.name
  if (!Array.isArray(messages)) return ''

  // 1. 优先通过 tool_call_id 精确匹配前面 assistant 的 tool_calls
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

  // 2. 若无 tool_call_id 或未匹配上，按顺序回溯紧邻的前一条含 tool_calls 的 assistant 消息
  if (idx !== undefined) {
    for (let i = idx - 1; i >= 0; i--) {
      const m = messages[i]
      if (!m) continue
      if (m.role === 'tool') continue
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

function formatSingleLinePreview(text, maxLen = 60) {
  if (!text) return ''
  const compact = String(text).replace(/\s+/g, ' ').trim()
  return compact.length > maxLen ? compact.slice(0, maxLen) + '...' : compact
}

function isToolResultFolded(msg) {
  if (msg._toolFolded !== undefined) return msg._toolFolded
  if (!msg.content) return false
  return globalFoldTools.value && (msg.content.length > 80 || msg.content.includes('\n'))
}

function isToolCallFolded(msg, tcIdx, tc) {
  if (msg.isStreaming) return false
  if (msg._tcFoldMap && msg._tcFoldMap[tcIdx] !== undefined) {
    return msg._tcFoldMap[tcIdx]
  }
  const args = tc?.function?.arguments || ''
  return globalFoldTools.value && (args.length > 90 || args.includes('\n'))
}

function toggleToolCallFold(msg, tcIdx) {
  if (!msg._tcFoldMap) msg._tcFoldMap = {}
  const tc = msg.tool_calls?.[tcIdx]
  const current = isToolCallFolded(msg, tcIdx, tc)
  msg._tcFoldMap[tcIdx] = !current
}

function isMsgPartFolded(msg, part) {
  if (part === 'reasoning') {
    if (msg.isStreaming && !msg.content) return false
    if (msg._reasoningFolded !== undefined) return msg._reasoningFolded
    return false
  }
  if (part === 'tool') {
    return isToolResultFolded(msg)
  }
  return false
}

function toggleMsgFold(msg, part) {
  if (part === 'reasoning') {
    msg._reasoningFolded = !isMsgPartFolded(msg, 'reasoning')
  } else if (part === 'tool') {
    msg._toolFolded = !isToolResultFolded(msg)
  }
}

function toggleAllToolsFold() {
  globalFoldTools.value = !globalFoldTools.value
  for (const mId of selectedModelIds.value) {
    const msgs = ensureState(mId).messages
    for (const m of msgs) {
      delete m._toolFolded
      delete m._tcFoldMap
    }
  }
}

// ====== 历史消息折叠（不删除消息） ======
function getVisibleTurnNumber(modelId, idx) {
  const msgs = getMessages(modelId)
  let count = 0
  for (let i = 0; i <= idx && i < msgs.length; i++) {
    if (msgs[i].role !== 'system') count++
  }
  return count
}

function hasPriorVisibleMessages(modelId, idx) {
  const state = ensureState(modelId)
  const start = state.collapsedBeforeIdx || 0
  for (let i = start; i < idx; i++) {
    if (state.messages[i] && state.messages[i].role !== 'system') return true
  }
  return false
}

function getCollapsedCount(modelId) {
  const state = ensureState(modelId)
  const limit = state.collapsedBeforeIdx || 0
  let count = 0
  for (let i = 0; i < limit && i < state.messages.length; i++) {
    if (state.messages[i].role !== 'system') count++
  }
  return count
}

function foldBeforeMessage(modelId, idx) {
  ensureState(modelId).collapsedBeforeIdx = idx
  if (syncScrollEnabled.value && selectedModelIds.value.length > 1) {
    for (const otherId of selectedModelIds.value) {
      if (otherId === modelId) continue
      const matchIdx = findMatchingMessageIndex(modelId, idx, otherId)
      if (matchIdx !== -1) {
        ensureState(otherId).collapsedBeforeIdx = matchIdx
      }
    }
  }
}

function unfoldHistory(modelId) {
  ensureState(modelId).collapsedBeforeIdx = 0
  if (syncScrollEnabled.value && selectedModelIds.value.length > 1) {
    for (const otherId of selectedModelIds.value) {
      ensureState(otherId).collapsedBeforeIdx = 0
    }
  }
}

function unfoldHistoryStep(modelId, stepCount = 4) {
  const state = ensureState(modelId)
  state.collapsedBeforeIdx = Math.max(0, (state.collapsedBeforeIdx || 0) - stepCount)
}

// ====== 基于消息内容的跨模型匹配、同步滚动与重测锚点 ======
function getMsgSignature(msg) {
  if (!msg) return ''
  let parts = [msg.content || '']
  if (msg.tool_calls && msg.tool_calls.length > 0) {
    parts.push(msg.tool_calls.map(tc => `${tc.function?.name || ''}:${tc.function?.arguments || ''}`).join('|'))
  }
  if (msg.role === 'tool') {
    parts.push(`${msg.name || ''}:${msg.tool_call_id || ''}`)
  }
  return parts.join(' ').replace(/\s+/g, ' ').trim()
}

function calcTextSimilarity(strA, strB) {
  const a = (strA || '').trim()
  const b = (strB || '').trim()
  if (!a && !b) return 0.6
  if (!a || !b) return 0
  if (a === b) return 1.0
  const shortStr = a.length <= b.length ? a : b
  const longStr = a.length <= b.length ? b : a
  if (longStr.includes(shortStr) && shortStr.length >= 4) {
    return 0.85 + 0.14 * (shortStr.length / longStr.length)
  }
  // Bigram Dice 相似度（取前400字符防卡顿）
  const s1 = a.slice(0, 400)
  const s2 = b.slice(0, 400)
  if (s1.length < 2 || s2.length < 2) return s1 === s2 ? 1 : 0
  const bigrams1 = new Map()
  for (let i = 0; i < s1.length - 1; i++) {
    const bg = s1.slice(i, i + 2)
    bigrams1.set(bg, (bigrams1.get(bg) || 0) + 1)
  }
  let intersection = 0
  for (let i = 0; i < s2.length - 1; i++) {
    const bg = s2.slice(i, i + 2)
    const count = bigrams1.get(bg) || 0
    if (count > 0) {
      bigrams1.set(bg, count - 1)
      intersection++
    }
  }
  return (2.0 * intersection) / ((s1.length - 1) + (s2.length - 1))
}

function findNearestRoleMsgContent(messages, fromIdx, direction, targetRole = 'user') {
  let i = fromIdx + direction
  while (i >= 0 && i < messages.length) {
    const m = messages[i]
    if (m && m.role === targetRole && (m.content || '').trim()) {
      return m.content.trim()
    }
    i += direction
  }
  return ''
}

function findMatchingMessageIndex(sourceModelId, sourceIdx, targetModelId) {
  if (sourceModelId === targetModelId) return sourceIdx
  const sourceMsgs = getMessages(sourceModelId)
  const targetMsgs = getMessages(targetModelId)
  const sourceMsg = sourceMsgs[sourceIdx]
  if (!sourceMsg || targetMsgs.length === 0) return -1

  const sourceSig = getMsgSignature(sourceMsg)
  const prevUserSource = findNearestRoleMsgContent(sourceMsgs, sourceIdx, -1, 'user')
  const nextUserSource = findNearestRoleMsgContent(sourceMsgs, sourceIdx, 1, 'user')
  const sourceRelPos = sourceIdx / Math.max(1, sourceMsgs.length)

  return findBestMatchInTarget(
    {
      role: sourceMsg.role,
      sig: sourceSig,
      prevUserContent: prevUserSource,
      nextUserContent: nextUserSource,
      relPos: sourceRelPos
    },
    targetMsgs
  )
}

function findBestMatchInTarget(descriptor, targetMsgs) {
  let bestIdx = -1
  let bestScore = -1

  for (let i = 0; i < targetMsgs.length; i++) {
    const m = targetMsgs[i]
    if (m.role === 'system') continue
    if (m.role !== descriptor.role) continue

    const targetSig = getMsgSignature(m)
    const selfSim = calcTextSimilarity(descriptor.sig, targetSig)

    const prevUserTarget = findNearestRoleMsgContent(targetMsgs, i, -1, 'user')
    const nextUserTarget = findNearestRoleMsgContent(targetMsgs, i, 1, 'user')

    let contextScore = 0
    let contextWeight = 0
    if (descriptor.prevUserContent || prevUserTarget) {
      contextScore += calcTextSimilarity(descriptor.prevUserContent, prevUserTarget) * 35
      contextWeight += 35
    }
    if (descriptor.nextUserContent || nextUserTarget) {
      contextScore += calcTextSimilarity(descriptor.nextUserContent, nextUserTarget) * 20
      contextWeight += 20
    }

    const targetRelPos = i / Math.max(1, targetMsgs.length)
    const posPenalty = Math.abs((descriptor.relPos ?? 0.5) - targetRelPos) * 8

    // 若是 assistant 回复，不同模型生成内容可能不同，更依赖前后 user 上下文匹配
    const selfWeight = descriptor.role === 'assistant' ? 45 : 65
    const totalScore = selfSim * selfWeight + (contextWeight > 0 ? contextScore : 20) - posPenalty

    if (totalScore > bestScore) {
      bestScore = totalScore
      bestIdx = i
    }
  }

  return bestIdx
}

// 计算消息元素在滚动容器内的真实纵向偏移量（不受上方模型选择栏等外部面板展开影响）
function getElementOffsetInContainer(container, el) {
  if (!container || !el) return 0
  const containerRect = container.getBoundingClientRect()
  const elRect = el.getBoundingClientRect()
  return container.scrollTop + (elRect.top - containerRect.top)
}

function onColumnScroll(modelId, event) {
  if (!syncScrollEnabled.value || isProgrammaticScroll) return
  if (activeScrollModelId.value && activeScrollModelId.value !== modelId) return
  if (selectedModelIds.value.length <= 1) return

  const container = event.target
  if (!container) return

  // 判断是否滚到顶部或底部
  const isAtTop = container.scrollTop <= 8
  const isAtBottom = container.scrollHeight - container.scrollTop - container.clientHeight <= 12

  const msgEls = container.querySelectorAll('[data-msg-idx]')
  if (msgEls.length === 0) return

  // 寻找当前视口顶部基准线处的消息元素（基于真实可视矩形位置）
  const containerRect = container.getBoundingClientRect()
  let anchorEl = msgEls[0]
  for (const el of msgEls) {
    const elBottomInViewport = el.getBoundingClientRect().bottom - containerRect.top
    if (elBottomInViewport > 20) {
      anchorEl = el
      break
    }
  }

  const sourceIdx = Number(anchorEl.dataset.msgIdx)
  const anchorTopInViewport = anchorEl.getBoundingClientRect().top - containerRect.top
  const offsetWithinMsg = -anchorTopInViewport
  const offsetRatio = offsetWithinMsg / Math.max(1, anchorEl.offsetHeight)

  isProgrammaticScroll = true
  for (const otherId of selectedModelIds.value) {
    if (otherId === modelId) continue
    const otherContainer = msgRefs[otherId]
    if (!otherContainer) continue

    if (isAtTop) {
      otherContainer.scrollTop = 0
      continue
    }
    if (isAtBottom) {
      otherContainer.scrollTop = otherContainer.scrollHeight
      continue
    }

    const targetIdx = findMatchingMessageIndex(modelId, sourceIdx, otherId)
    if (targetIdx !== -1) {
      const targetEl = otherContainer.querySelector(`[data-msg-idx="${targetIdx}"]`)
      if (targetEl) {
        const targetTop = getElementOffsetInContainer(otherContainer, targetEl)
        otherContainer.scrollTop = Math.max(0, targetTop + offsetRatio * targetEl.offsetHeight)
      }
    }
  }
  requestAnimationFrame(() => {
    isProgrammaticScroll = false
  })
}

function alignOtherColumnsToMessage(sourceModelId, sourceIdx, showToastMsg = false) {
  const sourceContainer = msgRefs[sourceModelId]
  const sourceEl = sourceContainer?.querySelector(`[data-msg-idx="${sourceIdx}"]`)
  const targetOffsetInViewport = sourceEl && sourceContainer
    ? Math.max(16, Math.min(120, sourceEl.getBoundingClientRect().top - sourceContainer.getBoundingClientRect().top))
    : 20

  isProgrammaticScroll = true
  for (const mId of selectedModelIds.value) {
    const matchIdx = mId === sourceModelId ? sourceIdx : findMatchingMessageIndex(sourceModelId, sourceIdx, mId)
    if (matchIdx === -1) continue
    const state = ensureState(mId)
    if (state.collapsedBeforeIdx > matchIdx) {
      state.collapsedBeforeIdx = matchIdx
    }
    nextTick(() => {
      const container = msgRefs[mId]
      const el = container?.querySelector(`[data-msg-idx="${matchIdx}"]`)
      if (container && el) {
        const elTop = getElementOffsetInContainer(container, el)
        container.scrollTo({
          top: Math.max(0, elTop - targetOffsetInViewport),
          behavior: 'smooth'
        })
      }
    })
  }
  setTimeout(() => {
    isProgrammaticScroll = false
  }, 400)
  if (showToastMsg) {
    showToast('已按消息内容将各模型列同步对齐')
  }
}

// ====== 重测锚点管理 ======
function setAnchorMessage(modelId, idx, silent = false) {
  const msgs = getMessages(modelId)
  const msg = msgs[idx]
  if (!msg) return

  if (!silent && isMessageAnchor(modelId, idx)) {
    anchorInfo.value = null
    return
  }

  const sig = getMsgSignature(msg)
  anchorInfo.value = {
    sourceModelId: modelId,
    sourceIdx: idx,
    role: msg.role,
    sig,
    preview: formatSingleLinePreview(msg.content || sig, 55),
    prevUserContent: findNearestRoleMsgContent(msgs, idx, -1, 'user'),
    nextUserContent: findNearestRoleMsgContent(msgs, idx, 1, 'user'),
    relPos: idx / Math.max(1, msgs.length)
  }

  if (!silent) {
    alignOtherColumnsToMessage(modelId, idx, false)
    showToast('🎯 已设为重测锚点，修改提示词后可在底部直接一键重测')
  }
}

function getAnchorIndexForModel(modelId) {
  if (!anchorInfo.value) return -1
  const msgs = getMessages(modelId)
  if (anchorInfo.value.sourceModelId === modelId && msgs[anchorInfo.value.sourceIdx]?.role === anchorInfo.value.role) {
    const currentSig = getMsgSignature(msgs[anchorInfo.value.sourceIdx])
    if (calcTextSimilarity(currentSig, anchorInfo.value.sig) >= 0.5 || anchorInfo.value.role === 'assistant') {
      return anchorInfo.value.sourceIdx
    }
  }
  return findBestMatchInTarget(anchorInfo.value, msgs)
}

function isMessageAnchor(modelId, idx) {
  if (!anchorInfo.value) return false
  return getAnchorIndexForModel(modelId) === idx
}

function scrollToAnchorAll() {
  if (!anchorInfo.value) return
  isProgrammaticScroll = true
  for (const mId of selectedModelIds.value) {
    const idx = getAnchorIndexForModel(mId)
    if (idx === -1) continue
    const state = ensureState(mId)
    if (state.collapsedBeforeIdx > idx) {
      state.collapsedBeforeIdx = idx
    }
    nextTick(() => {
      const container = msgRefs[mId]
      const el = container?.querySelector(`[data-msg-idx="${idx}"]`)
      if (container && el) {
        const elTop = getElementOffsetInContainer(container, el)
        container.scrollTo({
          top: Math.max(0, elTop - 20),
          behavior: 'smooth'
        })
      }
    })
  }
  setTimeout(() => {
    isProgrammaticScroll = false
  }, 450)
}

function foldBeforeAnchorAll() {
  if (!anchorInfo.value) return
  for (const mId of selectedModelIds.value) {
    const idx = getAnchorIndexForModel(mId)
    if (idx > 0) {
      ensureState(mId).collapsedBeforeIdx = idx
    }
  }
  scrollToAnchorAll()
}

async function regenerateFromAnchorAll() {
  if (!anchorInfo.value) return
  scrollToAnchorAll()
  const tasks = []
  for (const mId of selectedModelIds.value) {
    const idx = getAnchorIndexForModel(mId)
    if (idx !== -1) {
      tasks.push(regenerateFrom(mId, idx, false))
    }
  }
  await Promise.all(tasks)
}

async function regenerateFromAnchorSingle(modelId) {
  if (!anchorInfo.value) return
  const idx = getAnchorIndexForModel(modelId)
  if (idx === -1) {
    showToast(`在 ${getModelName(modelId)} 中未找到匹配的锚点消息`, 'warning')
    return
  }
  const state = ensureState(modelId)
  if (state.collapsedBeforeIdx > idx) {
    state.collapsedBeforeIdx = idx
  }
  nextTick(() => {
    const container = msgRefs[modelId]
    const el = container?.querySelector(`[data-msg-idx="${idx}"]`)
    if (container && el) {
      const elTop = getElementOffsetInContainer(container, el)
      container.scrollTo({ top: Math.max(0, elTop - 20), behavior: 'smooth' })
    }
  })
  await regenerateFrom(modelId, idx, false)
}

function addToolResponseTemplate(modelId, msg) {
  const state = ensureState(modelId)
  if (!msg.tool_calls || msg.tool_calls.length === 0) return
  
  for (const tc of msg.tool_calls) {
    state.messages.push({
      role: 'tool',
      tool_call_id: tc.id,
      name: tc.function?.name,
      content: '{\n  "result": "success"\n}',
      _toolFolded: false
    })
  }
  scrollToBottom(modelId)
}

function getMessages(modelId) { return ensureState(modelId).messages }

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
function getModelById(modelId) {
  return allModels.value.find(m => m.id === modelId)
}

function getThinkingEffortLabel(modelId) {
  const m = getModelById(modelId)
  if (!m) return '思考强度'
  if (m.api_format === 'gemini' || m.api_format === 'gemini_interactions') {
    return '思考强度 (thinking_level)'
  }
  return '思考强度 (reasoning_effort)'
}

function getThinkingEffortOptions(modelId) {
  const m = getModelById(modelId)
  if (!m) return []
  if (m.api_format === 'gemini' || m.api_format === 'gemini_interactions') {
    const name = (m.model_name || '').toLowerCase()
    const isG4Or38 = name.startsWith('gemini-4') || name.includes('gemini-3.8-flash')
    const opts = []
    if (!isG4Or38) {
      opts.push({ value: 'minimal', label: 'minimal (近关闭)' })
    }
    opts.push(
      { value: 'low', label: isG4Or38 ? 'low (Gemini 4 最低)' : 'low' },
      { value: 'medium', label: 'medium' },
      { value: 'high', label: 'high' },
      { value: 'xhigh', label: 'xhigh (Hydrogen / Neon)' },
    )
    return opts
  }
  if (m.api_format === 'openai_chat' || m.api_format === 'openai_response') {
    return [
      { value: 'low', label: 'low' },
      { value: 'medium', label: 'medium' },
      { value: 'high', label: 'high' },
    ]
  }
  return []
}

function getExtraParamsPlaceholder(modelId) {
  const m = getModelById(modelId)
  if (m && (m.api_format === 'gemini' || m.api_format === 'gemini_interactions')) {
    return '{"generation_config": {"thinking_level": "medium", "max_output_tokens": 4096}}'
  }
  if (m && m.api_format === 'anthropic') {
    return '{"thinking": {"type": "enabled", "budget_tokens": 4096}}'
  }
  return '{"reasoning_effort": "high", "max_tokens": 4096}'
}

function validateModelExtraParams(modelId) {
  const state = ensureState(modelId)
  const raw = (state.config.extra_params_text || '').trim()
  if (!raw) {
    state.config.extra_params_error = ''
    return {}
  }
  try {
    const parsed = JSON.parse(raw)
    if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
      state.config.extra_params_error = '需为 JSON 对象'
      return null
    }
    state.config.extra_params_error = ''
    return parsed
  } catch (e) {
    state.config.extra_params_error = e.message
    return null
  }
}

function buildModelExtraParams(modelId) {
  const state = ensureState(modelId)
  const m = getModelById(modelId)
  const result = {}

  const effort = state.config.thinking_effort
  if (effort && m) {
    if (m.api_format === 'gemini' || m.api_format === 'gemini_interactions') {
      result.generation_config = { thinking_level: effort }
    } else if (m.api_format === 'openai_chat' || m.api_format === 'openai_response') {
      result.reasoning_effort = effort
    }
  }

  const parsedCustom = validateModelExtraParams(modelId)
  if (parsedCustom === null) {
    return null
  }
  for (const [k, v] of Object.entries(parsedCustom)) {
    if (v && typeof v === 'object' && !Array.isArray(v) && result[k] && typeof result[k] === 'object' && !Array.isArray(result[k])) {
      result[k] = { ...result[k], ...v }
    } else {
      result[k] = v
    }
  }
  return Object.keys(result).length > 0 ? result : undefined
}

function getThinkingWarning(modelId, newThinkingState) {
  const model = allModels.value.find(m => m.id === modelId)
  if (!model) return null
  if (model.api_format === 'gemini' || model.api_format === 'gemini_interactions') {
    return null
  }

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
    if (el) {
      isProgrammaticScroll = true
      el.scrollTop = el.scrollHeight
      requestAnimationFrame(() => {
        isProgrammaticScroll = false
      })
    }
  })
}

// 发送消息
async function sendMessage() {
  const text = userInput.value.trim()
  if (!text || anyStreaming.value) return

  userInput.value = ''

  for (const modelId of selectedModelIds.value) {
    const state = ensureState(modelId)
    const modelSysPrompt = getModelSystemPrompt(modelId).trim()

    if (state.messages.length === 0 && modelSysPrompt) {
      state.messages.push({ role: 'system', content: modelSysPrompt })
    }

    state.messages.push({ role: 'user', content: text })
    scrollToBottom(modelId)

    streamResponse(modelId)
  }
}

async function streamResponse(modelId, targetIndex = null) {
  const state = ensureState(modelId)
  const varsObj = parseVariables()
  if (varsObj === null) return
  
  const toolsArr = parseTools()
  if (toolsArr === false) return
  
  // 确保模型独立设置的 systemPrompt 已同步到 messages
  const modelSysPrompt = getModelSystemPrompt(modelId).trim()
  const existingSysIdx = state.messages.findIndex(m => m.role === 'system')
  if (existingSysIdx === -1 && modelSysPrompt) {
    state.messages.unshift({ role: 'system', content: modelSysPrompt })
    if (targetIndex !== null) targetIndex += 1
  }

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

  // 过滤掉内容为空的 system 消息
  const messages = contextMessages
    .filter(m => !(m.role === 'system' && (!m.content || !m.content.trim())))
    .map(m => ({ 
      role: m.role, 
      content: m.content !== undefined && m.content !== null ? renderTemplate(m.content, varsObj) : '',
      reasoning_content: m.reasoning_content || undefined,
      tool_calls: m.tool_calls || undefined,
      tool_call_id: m.tool_call_id || undefined,
      name: m.name || undefined
    }))

  const configSource = useUnifiedConfig.value ? unifiedConfig : state.config;
  const extraParamsPayload = buildModelExtraParams(modelId);
  if (extraParamsPayload === null) {
    showToast(`${getModelName(modelId)} 的自定义请求参数 JSON 格式有误，请检查后重试`, 'error');
    state.streaming = false;
    return;
  }

  const shouldScroll = targetIndex === state.messages.length - 1;
  
  const endpoint = targetIndex === state.messages.length - 1 ? '/api/chat/send' : '/api/chat/regenerate';

  await streamChatSSE(endpoint, { 
    model_id: modelId, 
    messages,
    temperature: configSource.temperature,
    top_p: configSource.top_p,
    thinking: configSource.thinking,
    tools: toolsArr || undefined,
    extra_params: extraParamsPayload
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
  if (msg.role === 'system') {
    ensureState(modelId).systemPrompt = content
  }
  editingMsg.value = null
}

// 重新生成（保持原有逻辑，不删除后续消息，同时自动记录为重测锚点方便二次重测）
async function regenerateFrom(modelId, index, recordAnchor = false) {
  const state = ensureState(modelId)
  if (index < 0 || index >= state.messages.length) return;
  
  if (recordAnchor) {
    setAnchorMessage(modelId, index, true)
  }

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
  anchorInfo.value = null
  for (const modelId of selectedModelIds.value) {
    stopGeneration(modelId)
    const state = ensureState(modelId)
    state.messages = []
    state.collapsedBeforeIdx = 0
    state.streaming = false
    state.streamContent = ''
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
      
      const modelSysPrompt = getModelSystemPrompt(modelId).trim() || systemPrompt.value.trim()
        
      await api.saveConversation({
        name: convName,
        model_id: modelId,
        messages: state.messages.map(m => ({ role: m.role, content: m.content, reasoning_content: m.reasoning_content, tool_calls: m.tool_calls, tool_call_id: m.tool_call_id, name: m.name })),
        system_prompt: modelSysPrompt,
        tools: toolsStr.value.trim()
      })
      
      if (saveHistoryForm.value.saveToDataset && saveHistoryForm.value.datasetId) {
        await api.createDatasetItem(saveHistoryForm.value.datasetId, {
          name: convName,
          description: "",
          messages: state.messages.map(m => ({ role: m.role, content: m.content, reasoning_content: m.reasoning_content, tool_calls: m.tool_calls, tool_call_id: m.tool_call_id, name: m.name })),
          expected_answer: "",
          variables: parseVariables() || {},
          system_prompt: modelSysPrompt,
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
  const targetModelId = saveDatasetForm.value.modelId
  const state = ensureState(targetModelId)
  if (state.messages.length === 0) return showToast('当前对话为空', 'error')

  let msgs = [...state.messages]
  let expected = ''
  
  msgs = msgs.map(m => ({ role: m.role, content: m.content, reasoning_content: m.reasoning_content, tool_calls: m.tool_calls, tool_call_id: m.tool_call_id, name: m.name }))

  if (saveDatasetForm.value.useLastAsExpected && msgs[msgs.length - 1].role === 'assistant') {
    expected = msgs.pop().content
  }

  const modelSysPrompt = getModelSystemPrompt(targetModelId).trim() || systemPrompt.value.trim()

  try {
    await api.createDatasetItem(saveDatasetForm.value.datasetId, {
      name: saveDatasetForm.value.name,
      description: saveDatasetForm.value.description,
      messages: msgs,
      expected_answer: expected,
      variables: parseVariables() || {},
      system_prompt: modelSysPrompt,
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

function loadDatasetItemIntoChat(item, options = { loadSystem: true, loadTools: true }) {
  if (!item) return
  if (selectedModelIds.value.length === 0 && allModels.value.length > 0) {
    selectedModelIds.value = [allModels.value[0].id]
  }
  if (selectedModelIds.value.length === 0) {
    showToast('请先选择要测试的模型', 'error')
    return false
  }

  variablesStr.value = JSON.stringify(item.variables || {}, null, 2)
  if (item.variables && Object.keys(item.variables).length > 0) {
    activePanel.value = 'variables'
  }

  const sysFromMsg = item.messages?.find(m => m.role === 'system')?.content || ''
  const finalSys = item.system_prompt || sysFromMsg

  if (options.loadSystem && finalSys) {
    systemPrompt.value = finalSys
  }
  if (options.loadTools && item.tools) {
    toolsStr.value = typeof item.tools === 'string' ? item.tools : JSON.stringify(item.tools, null, 2)
  }

  applyImportMessages(item.messages || [], options.loadSystem ? finalSys : undefined)
  anchorInfo.value = null
  return true
}

function confirmLoadDatasetItem() {
  const item = datasetItemsForLoad.value.find(i => i.id === loadDatasetForm.value.itemId)
  if (!item) return showToast('请选择用例', 'error')
  if (loadDatasetItemIntoChat(item, {
    loadSystem: loadDatasetForm.value.loadSystem,
    loadTools: loadDatasetForm.value.loadTools
  })) {
    showLoadDatasetModal.value = false
    showToast('载入成功！')
  }
}

function checkPendingDatasetItemLoad() {
  const raw = sessionStorage.getItem('pending_load_dataset_item')
  if (!raw) return
  sessionStorage.removeItem('pending_load_dataset_item')
  try {
    const item = JSON.parse(raw)
    if (loadDatasetItemIntoChat(item, { loadSystem: true, loadTools: true })) {
      showToast(`已从数据集载入用例：${item.name || '未命名用例'}`)
    }
  } catch (e) {
    console.error(e)
  }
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
  const currentSys = sysPrompt !== undefined ? sysPrompt : systemPrompt.value
  const existingSysIdx = finalMessages.findIndex(m => m.role === 'system')

  if (existingSysIdx === -1 && currentSys && currentSys.trim()) {
    finalMessages.unshift({ role: 'system', content: currentSys.trim() })
  } else if (existingSysIdx !== -1 && sysPrompt !== undefined && sysPrompt.trim()) {
    finalMessages[existingSysIdx].content = sysPrompt.trim()
  }

  // 自动根据前文 assistant.tool_calls 关联补全 tool 消息缺失的 name 字段
  for (let i = 0; i < finalMessages.length; i++) {
    const m = finalMessages[i]
    if (m && m.role === 'tool' && !m.name) {
      const resolved = resolveToolName(finalMessages, m, i)
      if (resolved) m.name = resolved
    }
  }

  const resolvedSys = finalMessages.find(m => m.role === 'system')?.content || currentSys || ''
  if (resolvedSys) {
    systemPrompt.value = resolvedSys
  }

  anchorInfo.value = null
  for (const modelId of selectedModelIds.value) {
    const state = ensureState(modelId)
    state.messages = JSON.parse(JSON.stringify(finalMessages))
    state.systemPrompt = resolvedSys
    state.collapsedBeforeIdx = 0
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
  
  if (text.startsWith('[') && text.endsWith(']')) {
    try {
      parsedMessages = JSON.parse(text)
    } catch(e) {
      return showToast('JSON 解析失败', 'error')
    }
  } else {
    const lines = text.split('\n')
    let currentSection = null
    for (const line of lines) {
      if (line.startsWith('--- 仅用户对话 ---')) {
        currentSection = 'user_only'
        continue
      } else if (line.startsWith('--- 完整对话记录 ---')) {
        currentSection = 'full_record'
        parsedMessages = []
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
  if (systemPanelTarget.value !== 'all' && !newVal.includes(systemPanelTarget.value)) {
    systemPanelTarget.value = 'all'
  }

  const added = newVal.find(id => !oldVal.includes(id))
  if (added) {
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
  
  const sourceState = ensureState(sourceId)
  const targetState = ensureState(targetId)
  targetState.messages = JSON.parse(JSON.stringify(sourceState.messages))
  targetState.systemPrompt = getModelSystemPrompt(sourceId)
  targetState.collapsedBeforeIdx = sourceState.collapsedBeforeIdx || 0
  
  showSyncHistoryModal.value = false
  showToast('同步成功！')
}

// 加载模型
async function loadModels() {
  try {
    allModels.value = await api.getModels()
    checkPendingDatasetItemLoad()
  } catch (e) {
    console.error(e)
  }
}

onMounted(loadModels)
onActivated(loadModels)
</script>
