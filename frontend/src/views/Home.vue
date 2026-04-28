<template>
  <div class="home-container">
    <!-- 顶部导航栏 -->
    <el-header class="header">
      <div class="header-title">
        <el-icon><Monitor /></el-icon>
        <span>OpenCode 工单助手</span>
      </div>
      <div class="header-actions">
        <el-button @click="$router.push('/settings')" type="primary" plain>
          <el-icon><Setting /></el-icon>
          设置
        </el-button>
      </div>
    </el-header>

    <!-- 主内容区 -->
    <el-main class="main-content">
      <!-- 用户选择和操作栏 -->
      <el-card class="toolbar-card">
        <el-row :gutter="20" align="middle">
          <el-col :span="8">
            <div class="user-selector">
              <span class="label">当前用户:</span>
              <el-select
                v-model="currentUser"
                placeholder="选择用户"
                @change="handleUserChange"
                style="width: 200px"
              >
                <el-option
                  v-for="user in users"
                  :key="user.username"
                  :label="user.display_name"
                  :value="user.username"
                />
              </el-select>
            </div>
          </el-col>
          <el-col :span="16" class="text-right">
            <el-input
              v-model="testTaskId"
              placeholder="WIMS Task ID"
              style="width: 150px; margin-right: 10px;"
              size="small"
              clearable
            />
            <el-input
              v-model="testProjectId"
              placeholder="WIMS Project ID"
              style="width: 150px; margin-right: 10px;"
              size="small"
              clearable
            />
            <el-button @click="testEmbedPage" style="margin-right: 10px;">
              <el-icon><Promotion /></el-icon>
              测试嵌入
            </el-button>
            <el-button type="primary" @click="loadTickets" :loading="loading">
              <el-icon><Refresh /></el-icon>
              刷新工单
            </el-button>
          </el-col>
        </el-row>
      </el-card>

      <!-- 工单列表 -->
      <div class="tickets-list" v-loading="loading">
        <el-empty v-if="tickets.length === 0" description="暂无工单" />

        <div v-for="ticket in tickets" :key="ticket.id" class="ticket-card">
          <el-card shadow="hover">
            <div class="ticket-header">
              <div class="ticket-info">
                <el-tag size="small" type="info">{{ ticket.id }}</el-tag>
                <span class="project-name">{{ ticket.project_name }}</span>
                <h3 class="ticket-title">{{ ticket.title }}</h3>
              </div>
              <el-tag :type="getStatusType(ticket.status)">{{ ticket.status }}</el-tag>
            </div>

            <!-- OpenCode 状态和进度显示 -->
            <div v-if="ticket.opencode_status" class="opencode-status">
              <div class="status-row">
                <span class="label">OpenCode 状态:</span>
                <el-tag :type="getOpencodeStatusType(ticket.opencode_status)">
                  {{ getOpencodeStatusText(ticket.opencode_status) }}
                </el-tag>
              </div>
              <div v-if="ticket.opencode_progress !== undefined" class="progress-row">
                <span class="label">进度:</span>
                <el-progress :percentage="ticket.opencode_progress || 0" :stroke-width="12" />
              </div>
              <div v-if="ticket.opencode_result" class="result-row">
                <span class="label">结果:</span>
                <span class="result-text">{{ ticket.opencode_result }}</span>
              </div>
            </div>

            <div class="ticket-content">
              <p class="content-text">{{ ticket.content }}</p>
            </div>

            <div class="ticket-footer">
              <div class="meta-info">
                <span><el-icon><User /></el-icon> {{ ticket.assignee }}</span>
                <span><el-icon><Calendar /></el-icon> {{ ticket.created_at }}</span>
              </div>

              <div class="action-area" v-if="!executionResults[ticket.id]?.session_id">
                <span class="label">执行工程:</span>
                <el-select
                  v-model="selectedEngines[ticket.id]"
                  placeholder="选择工程"
                  style="width: 150px; margin-right: 10px;"
                  size="small"
                >
                  <el-option
                    v-for="engine in getEnginesByProject(ticket.project_name)"
                    :key="engine.id"
                    :label="engine.name"
                    :value="engine.id"
                  />
                </el-select>

                <el-button
                  type="primary"
                  size="small"
                  @click="handleGeneratePrompt(ticket)"
                  :disabled="!selectedEngines[ticket.id]"
                >
                  <el-icon><Check /></el-icon>
                  生成Prompt
                </el-button>
              </div>
            </div>

            <!-- 执行结果展示 - 单独一行 -->
            <div v-if="executionResults[ticket.id]?.session_id" class="execution-result">
              <el-divider content-position="left">执行结果</el-divider>
              <div class="result-info">
                <div class="result-item">
                  <span class="label">模式:</span>
                  <el-tag :type="executionResults[ticket.id].mode === 'server' ? 'primary' : 'success'" size="small">
                    {{ executionResults[ticket.id].mode === 'server' ? '服务器模式' : '本地模式' }}
                  </el-tag>
                </div>
                <div class="result-item">
                  <span class="label">Session ID:</span>
                  <span class="value">{{ executionResults[ticket.id].session_id }}</span>
                  <el-button type="primary" link size="small" @click="checkTaskStatus(ticket.id)">
                    <el-icon><Search /></el-icon>
                    查看状态
                  </el-button>
                </div>
                <div class="result-item">
                  <span class="label">Opencode URL:</span>
                  <el-link type="primary" :href="executionResults[ticket.id].web_url" target="_blank">
                    {{ executionResults[ticket.id].web_url }}
                  </el-link>
                </div>
              </div>
            </div>

            <!-- Prompt 编辑区域 - 内嵌到卡片中 -->
            <el-collapse v-model="expandedTickets[ticket.id]">
              <el-collapse-item :name="ticket.id">
                <template #title>
                  <span style="color: #409eff; font-weight: 600;">
                    <el-icon><Edit /></el-icon> 编辑 & 执行
                  </span>
                </template>
                <div class="inline-prompt-editor">
                  <!-- 模块1: 初始 Prompt 模块 -->
                  <div class="module-section">
                    <div class="module-header">
                      <span class="module-title">1. 初始 Prompt</span>
                      <el-tag v-if="executionResults[ticket.id]?.session_id" type="info" size="small">
                        Session: {{ executionResults[ticket.id].session_id }}
                      </el-tag>
                    </div>
                    
                    <el-descriptions :column="3" border size="small" style="margin-bottom: 15px;">
                      <el-descriptions-item label="工单">{{ ticket.id }}</el-descriptions-item>
                      <el-descriptions-item label="标题">{{ ticket.title }}</el-descriptions-item>
                      <el-descriptions-item label="工程">{{ selectedEngines[ticket.id] ? getEngineName(selectedEngines[ticket.id]) : '-' }}</el-descriptions-item>
                      <el-descriptions-item label="模式">
                        <el-select v-model="executeModes[ticket.id]" placeholder="选择模式" size="small" style="width: 100px" :disabled="!!executionResults[ticket.id]?.session_id">
                          <el-option label="服务器" value="server" />
                          <el-option label="本地" value="local" />
                        </el-select>
                      </el-descriptions-item>
                      <el-descriptions-item label="模型" :span="2">
                        <el-select v-model="selectedModels[ticket.id]" placeholder="选择模型" size="small" style="width: 200px" :disabled="!!executionResults[ticket.id]?.session_id">
                           <el-option label="Kimi 2.5 (kimi-for-coding/k2p5)" value="kimi-for-coding/k2p5" />
                          <el-option label="MiniMax2.5 (wisoft/MiniMax-M2.5)" value="wisoft/MiniMax-M2.5" />
                          <el-option label="GLM-4.7 (wisoft/GLM-4.7)" value="wisoft/GLM-4.7" />
                        </el-select>
                      </el-descriptions-item>
                    </el-descriptions>

                    <div class="prompt-editor">
                      <div class="section-header">
                        <span class="label">Prompt（可编辑）:</span>
                        <el-button type="primary" link size="small" @click="resetPrompt(ticket.id)" :disabled="!!executionResults[ticket.id]?.session_id">
                          <el-icon><RefreshLeft /></el-icon>
                          重置
                        </el-button>
                      </div>
                      <el-input
                        v-model="editablePrompts[ticket.id]"
                        type="textarea"
                        :rows="8"
                        placeholder="请输入 Prompt..."
                        resize="vertical"
                        :disabled="!!executionResults[ticket.id]?.session_id"
                      />
                    </div>

                    <div class="execute-actions">
                      <el-button v-if="executionResults[ticket.id]?.session_id" @click="expandedTickets[ticket.id] = []">收起</el-button>
                      <el-button v-else @click="expandedTickets[ticket.id] = []">取消</el-button>
                      <el-button type="primary" @click="handleExecuteConfirmInline(ticket.id)" :loading="executingTickets[ticket.id]" :disabled="!!executionResults[ticket.id]?.session_id">
                        <el-icon><Check /></el-icon>
                        确认执行
                      </el-button>
                    </div>
                  </div>

                  <!-- 模块2: 回复内容模块 -->
                  <div v-if="executionResults[ticket.id]?.session_id" class="module-section">
                    <div class="module-header">
                      <span class="module-title">2. 回复内容</span>
                      <el-button type="primary" size="small" @click="queryTaskStatus(ticket.id)" :loading="queryingStatus[ticket.id]">
                        <el-icon><Search /></el-icon>
                        {{ taskStatus[ticket.id]?.is_completed ? '再次查询' : '查询状态' }}
                      </el-button>
                    </div>

                    <div v-if="taskStatus[ticket.id]" class="status-info">
                      <el-tag :type="taskStatus[ticket.id].is_completed ? 'success' : 'warning'" style="margin-right: 10px;">
                        {{ taskStatus[ticket.id].is_completed ? '已完成' : '进行中' }}
                      </el-tag>
                      <span v-if="taskStatus[ticket.id].full_response" class="last-message-text">
                        {{ taskStatus[ticket.id].full_response }}
                      </span>
                      <span v-else-if="taskStatus[ticket.id].last_message" class="last-message-text">
                        {{ taskStatus[ticket.id].last_message }}
                      </span>
                    </div>

                    <div v-else class="status-placeholder">
                      <el-text type="info">点击"查询状态"按钮查看 OpenCode 回复</el-text>
                    </div>
                  </div>

                  <!-- 模块3: 附加消息模块 -->
                  <div v-if="executionResults[ticket.id]?.session_id" class="module-section">
                    <div class="module-header">
                      <span class="module-title">3. 附加消息</span>
                    </div>
                    <div class="append-section">
                      <el-input
                        v-model="appendMessages[ticket.id]"
                        type="textarea"
                        :rows="4"
                        placeholder="如果对完成情况不满意或有附加需求，请在此输入..."
                        resize="vertical"
                      />
                      <div class="append-actions">
                        <el-button type="primary" @click="sendAppendMessage(ticket.id)" :loading="sendingAppend[ticket.id]" :disabled="!appendMessages[ticket.id]?.trim() || !taskStatus[ticket.id]?.is_completed">
                          <el-icon><Promotion /></el-icon>
                          发送附加消息
                        </el-button>
                      </div>
                    </div>
                  </div>
                </div>
              </el-collapse-item>
            </el-collapse>
          </el-card>
        </div>
      </div>
    </el-main>

    <!-- Prompt 弹框 -->
    <PromptModal
      :visible="promptModalVisible"
      @update:visible="promptModalVisible = $event"
      :ticket="currentTicket"
      :engine="currentEngine"
      :mode="executeMode"
      :prompt="generatedPrompt"
      @execute="handleExecuteConfirm"
    />

    <!-- OpenCode 独立弹框（用于外部工单系统调用） -->
    <OpenCodeDialog
      v-model="openCodeDialogVisible"
      :ticket-info="externalTicketInfo"
      :username="currentUser"
      @executed="handleExternalExecuted"
    />

    <!-- 结果弹框 -->
    <el-dialog
      v-model="resultDialogVisible"
      title="执行结果"
      width="500px"
    >
      <div v-if="executeResult">
        <el-result
          :icon="executeResult.success ? 'success' : 'error'"
          :title="executeResult.success ? '任务已提交' : '执行失败'"
          :sub-title="executeResult.message"
        >
          <template #extra>
            <div v-if="executeResult.success">
              <p><strong>Session ID:</strong> {{ executeResult.session_id }}</p>
              <el-button type="primary" @click="openWebUrl(executeResult.web_url)">
                在 OpenCode 中查看
              </el-button>
            </div>
            <div v-else>
              <el-button @click="resultDialogVisible = false">关闭</el-button>
              <el-button type="primary" @click="retryExecute">重试</el-button>
            </div>
          </template>
        </el-result>
      </div>
    </el-dialog>

    <!-- 任务状态弹框 -->
    <el-dialog
      v-model="taskStatusDialogVisible"
      title="任务状态"
      width="600px"
    >
      <div v-loading="taskStatusLoading">
        <template v-if="currentTaskStatus">
          <el-descriptions :column="2" border>
            <el-descriptions-item label="任务标题">{{ currentTaskStatus.title }}</el-descriptions-item>
            <el-descriptions-item label="Session ID">{{ currentTaskStatus.session_id }}</el-descriptions-item>
            <el-descriptions-item label="状态">
              <el-tag :type="currentTaskStatus.is_completed ? 'success' : 'warning'">
                {{ currentTaskStatus.is_completed ? '已完成' : '进行中' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="代码变更">
              <span v-if="currentTaskStatus.summary">
                +{{ currentTaskStatus.summary.additions }} / -{{ currentTaskStatus.summary.deletions }}
              </span>
              <span v-else>暂无</span>
            </el-descriptions-item>
          </el-descriptions>

          <div v-if="currentTaskStatus.last_message" class="last-message">
            <div class="label">最新回复:</div>
            <div class="content">{{ currentTaskStatus.last_message }}</div>
          </div>
        </template>
        <el-empty v-else description="暂无状态信息" />
      </div>
      <template #footer>
        <el-button @click="taskStatusDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="currentTicket && checkTaskStatus(currentTicket.id)">
          刷新
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import api from '../api'
import PromptModal from '../components/PromptModal.vue'
import OpenCodeDialog from '../components/OpenCodeDialog.vue'

// 获取路由实例
const route = useRoute()

const extractErrorMessage = (error, defaultMsg) => {
  return error.response?.data?.detail || error.message || defaultMsg
}

// 数据
const users = ref([])
const currentUser = ref('')

// 外部工单系统调用相关
const openCodeDialogVisible = ref(false)
const externalTicketInfo = ref({})
const testTaskId = ref('')
const testProjectId = ref('')
const tickets = ref([])
const projects = ref([])
const loading = ref(false)
const selectedEngines = reactive({})

// 执行结果（从后端 API 加载）
const executionResults = reactive({})

// 请求浏览器通知权限
const requestNotificationPermission = async () => {
  if ('Notification' in window) {
    const permission = await Notification.requestPermission()
    return permission === 'granted'
  }
  return false
}

// 发送浏览器通知
const sendNotification = (title, body) => {
  if ('Notification' in window && Notification.permission === 'granted') {
    new Notification(title, {
      body: body,
      icon: '/favicon.ico',
      badge: '/favicon.ico'
    })
  }
}

const loadExecutionResults = async (ticketId) => {
  // 检查缓存是否有效
  if (isCacheValid(ticketId)) {
    const cachedData = getExecutionResultsFromCache(ticketId)
    if (cachedData) {
      return cachedData.execution_results || []
    }
  }

  try {
    const data = await api.getExecutionResults(ticketId)
    // 缓存执行结果
    cacheExecutionResults(ticketId, data)
    return data.execution_results || []
  } catch (error) {
    console.error('加载执行结果失败:', error)
    return []
  }
}

const saveExecutionResult = async (ticketId, result) => {
  try {
    await api.addExecutionResult(ticketId, result)
  } catch (error) {
    console.error('保存执行结果失败:', error)
  }
}

// 弹框相关
const promptModalVisible = ref(false)
const resultDialogVisible = ref(false)
const taskStatusDialogVisible = ref(false)
const currentTicket = ref(null)
const currentEngine = ref(null)
const executeMode = ref('server')
const generatedPrompt = ref('')
const executeResult = ref(null)
const currentTaskStatus = ref(null)
const taskStatusLoading = ref(false)

// 内嵌编辑器相关
const expandedTickets = reactive({})
const editablePrompts = ref({})
const originalPrompts = ref({})
const selectedModels = ref({})
const executeModes = ref({})
const executingTickets = ref({})
const taskStatus = ref({})
const queryingStatus = ref({})
const appendMessages = ref({})
const sendingAppend = ref({})

// 查看任务状态
const checkTaskStatus = async (ticketId) => {
  const result = executionResults[ticketId]
  if (!result?.session_id) return

  currentTicket.value = tickets.value.find(t => t.id === ticketId)
  taskStatusLoading.value = true
  taskStatusDialogVisible.value = true
  currentTaskStatus.value = null

  try {
    const data = await api.getTaskStatus(result.session_id, result.mode)
    currentTaskStatus.value = data
  } catch (error) {
    ElMessage.error('查询任务状态失败: ' + extractErrorMessage(error, '未知错误'))
    taskStatusDialogVisible.value = false
  } finally {
    taskStatusLoading.value = false
  }
}

// 计算属性：根据项目名称获取工程列表
const getEnginesByProject = (projectName) => {
  const project = projects.value.find(p => p.name === projectName)
  return project ? project.engines : []
}

// 获取状态标签类型
const getStatusType = (status) => {
  const map = {
    '待处理': 'info',
    '处理中': 'warning',
    '已完成': 'success'
  }
  return map[status] || 'info'
}

// 获取 OpenCode 状态标签类型
const getOpencodeStatusType = (opencode_status) => {
  const status = opencode_status?.status || 'unknown'
  const map = {
    'pending': 'info',
    'running': 'warning',
    'success': 'success',
    'failed': 'danger',
    'unknown': 'info'
  }
  return map[status] || 'info'
}

// 获取 OpenCode 状态文本
const getOpencodeStatusText = (opencode_status) => {
  const status = opencode_status?.status || 'unknown'
  const map = {
    'pending': '等待中',
    'running': '运行中',
    'success': '已完成',
    'failed': '失败',
    'unknown': '未知'
  }
  return map[status] || '未知'
}

// 加载用户列表
const loadUsers = async () => {
  loading.value = true
  try {
    const data = await api.getUsers()
    users.value = data.users || []
    if (users.value.length > 0 && !currentUser.value) {
      currentUser.value = users.value[0].username
      // 只有在非embed页面时才自动加载工单列表
      if (route.path !== '/embed') {
        await loadTickets()
      }
    }
  } catch (error) {
    ElMessage.error('加载用户列表失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    loading.value = false
  }
}

// 解析 URL 参数，用于外部工单系统调用
const parseUrlParams = () => {
  const query = route.query

  if (query.ticket_id || query.id) {
    externalTicketInfo.value = {
      id: query.ticket_id || query.id,
      title: query.title || '',
      project_name: query.project_name || query.project || '',
      content: query.content || query.description || ''
    }

    // 如果有用户名参数，自动设置
    if (query.username) {
      currentUser.value = query.username
    }

    // 自动打开弹框
    if (externalTicketInfo.value.id) {
      openCodeDialogVisible.value = true
    }
  }
}

// 处理外部工单执行完成
const handleExternalExecuted = (result) => {
  console.log('外部工单执行完成:', result)
}

// 加载项目列表
const loadProjects = async () => {
  loading.value = true
  try {
    const data = await api.getProjects()
    projects.value = data.projects || []
  } catch (error) {
    ElMessage.error('加载项目列表失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    loading.value = false
  }
}

// 加载工单列表
const loadTickets = async () => {
  if (!currentUser.value) {
    ElMessage.warning('请先选择用户')
    return
  }

  loading.value = true
  try {
    const data = await api.getTickets(currentUser.value)
    tickets.value = data.tickets || []

    // 默认选中每个工单的第一个工程
    tickets.value.forEach(ticket => {
      const engines = getEnginesByProject(ticket.project_name)
      if (engines.length > 0 && !selectedEngines[ticket.id]) {
        selectedEngines[ticket.id] = engines[0].id
      }
      // 加载每个工单的执行结果
      loadExecutionResults(ticket.id).then(results => {
        if (results.length > 0) {
          executionResults[ticket.id] = results[0]
        }
      })
    })
  } catch (error) {
    ElMessage.error('加载工单列表失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    loading.value = false
  }
}

// 自动刷新工单列表（每 30 分钟）
const startAutoRefresh = () => {
  setInterval(() => {
    if (currentUser.value && !loading.value) {
      loadTickets()
    }
  }, 1800000) // 30 分钟
}

// 执行结果缓存
const executionResultsCache = reactive({})

// 检查缓存是否有效（10分钟内）
const isCacheValid = (ticketId) => {
  const cache = executionResultsCache[ticketId]
  if (!cache) return false
  const cacheTime = new Date(cache.timestamp)
  const now = new Date()
  return (now - cacheTime) < 600000 // 10分钟
}

// 从缓存获取执行结果
const getExecutionResultsFromCache = (ticketId) => {
  return executionResultsCache[ticketId]?.data
}

// 缓存执行结果
const cacheExecutionResults = (ticketId, data) => {
  executionResultsCache[ticketId] = {
    data: data,
    timestamp: new Date().toISOString()
  }
}

// 用户切换
const handleUserChange = () => {
  loadTickets()
}

// 点击生成Prompt按钮
const handleGeneratePrompt = async (ticket) => {
  const engineId = selectedEngines[ticket.id]
  if (!engineId) {
    ElMessage.warning('请选择执行工程')
    return
  }

  const engine = getEnginesByProject(ticket.project_name).find(e => e.id === engineId)

  currentTicket.value = ticket
  currentEngine.value = engine

  const mode = "server"

  // 检查是否已经在处理中，如果是则直接展开编辑区域
  const existingResult = executionResults[ticket.id]
  if (existingResult && existingResult.session_id) {
    ElMessage.info('该工单已在处理中')
    return
  }

  // 构建 Prompt
  loading.value = true
  try {
    const data = await api.buildPrompt({
      ticket_id: ticket.id,
      project_name: ticket.project_name,
      engine_id: engineId,
      mode: mode,
      title: ticket.title,
      content: ticket.content
    })

    // 保存到内嵌编辑器状态中
    executeModes.value[ticket.id] = mode
    originalPrompts.value[ticket.id] = data.prompt
    editablePrompts.value[ticket.id] = data.prompt
    selectedModels.value[ticket.id] = 'kimi-for-coding/k2p5'

    // 展开卡片
    expandedTickets[ticket.id] = [ticket.id]
  } catch (error) {
    ElMessage.error('构建 Prompt 失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    loading.value = false
  }
}

// 内嵌编辑器确认执行
const handleExecuteConfirmInline = async (ticketId) => {
  const prompt = editablePrompts.value[ticketId]
  const modelStr = selectedModels.value[ticketId]
  const mode = executeModes.value[ticketId]

  if (!prompt?.trim()) {
    ElMessage.warning('Prompt 不能为空')
    return
  }

  // 解析模型
  const [providerID, modelID] = modelStr.split('/')
  const model = { providerID, modelID }

  executingTickets.value[ticketId] = true
  loading.value = true

  try {
    const ticket = tickets.value.find(t => t.id === ticketId)
    const result = await api.execute({
      ticket_id: ticketId,
      project_name: ticket?.project_name || '',
      prompt: prompt,
      engine_id: selectedEngines[ticketId],
      model: model,
      username: currentUser.value,
      mode: mode
    })

    // 保存执行结果
    executionResults[ticketId] = {
      session_id: result.session_id,
      web_url: result.web_url,
      mode: mode,
      executed_at: new Date().toISOString()
    }

    // 保存到配置文件
    await api.addExecutionResult(ticketId, {
      session_id: result.session_id,
      web_url: result.web_url,
      mode: mode,
      executed_at: new Date().toISOString()
    })

    // 收起编辑器
    expandedTickets[ticketId] = []

    ElMessage.success('任务已提交')
  } catch (error) {
    ElMessage.error('执行失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    executingTickets.value[ticketId] = false
    loading.value = false
  }
}

// 重置 Prompt
const resetPrompt = (ticketId) => {
  editablePrompts.value[ticketId] = originalPrompts.value[ticketId]
}

// 获取工程名称
const getEngineName = (engineId) => {
  for (const project of projects.value) {
    const engine = project.engines?.find(e => e.id === engineId)
    if (engine) return engine.name
  }
  return engineId
}

// 查询任务状态
const queryTaskStatus = async (ticketId) => {
  const result = executionResults[ticketId]
  if (!result?.session_id) return

  queryingStatus.value[ticketId] = true

  try {
    const data = await api.getTaskStatus(result.session_id, result.mode)
    
    console.log('[queryTaskStatus] 返回数据:', data)
    
    if (data.is_completed) {
      if (data.last_message) {
        taskStatus.value[ticketId] = {
          ...data,
          full_response: data.last_message
        }
      } else {
        taskStatus.value[ticketId] = data
      }
      
      console.log('[queryTaskStatus] last_question:', data.last_question)
      
      if (data.last_question) {
        editablePrompts.value[ticketId] = data.last_question
        console.log('[queryTaskStatus] 已填充到 Prompt textarea')
      } else {
        console.log('[queryTaskStatus] last_question 为空，无法填充')
      }
      
      ElMessage.success('任务已完成')
      
      // 发送浏览器通知
      await requestNotificationPermission()
      sendNotification('OpenCode 任务完成', `工单 ${ticketId} 的代码修改任务已完成`)
    } else {
      taskStatus.value[ticketId] = data
    }
  } catch (error) {
    ElMessage.error('查询状态失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    queryingStatus.value[ticketId] = false
  }
}

// 发送附加消息
const sendAppendMessage = async (ticketId) => {
  const message = appendMessages.value[ticketId]
  const result = executionResults[ticketId]
  const status = taskStatus.value[ticketId]
  
  if (!message?.trim() || !result?.session_id) return
  
  if (!status?.is_completed) {
    ElMessage.warning('OpenCode 任务正在执行中，请等待任务完成后再发送附加消息')
    return
  }

  sendingAppend.value[ticketId] = true

  try {
    await api.sendAppendMessage(result.session_id, message)
    appendMessages.value[ticketId] = ''

    ElMessage.success('附加消息已发送，请稍候查询状态')

    setTimeout(() => {
      queryTaskStatus(ticketId)
    }, 2000)
  } catch (error) {
    ElMessage.error('发送附加消息失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    sendingAppend.value[ticketId] = false
  }
}

// 确认执行
const handleExecuteConfirm = async (data) => {
  const prompt = data.prompt
  const model = data.model

  promptModalVisible.value = false
  loading.value = true

  try {
    const modelObj = model ? {
      providerID: model.split('/')[0],
      modelID: model.split('/')[1]
    } : null

    const result = await api.execute({
      prompt: prompt,
      project_name: currentTicket.value.project_name || '',
      engine_id: currentEngine.value.id,
      ticket_id: currentTicket.value.id,
      model: modelObj,
      username: currentUser.value,
      mode: executeMode.value
    })

    executeResult.value = result
    resultDialogVisible.value = true

    if (result.success) {
      ElMessage.success('任务已提交')
      // 保存执行结果到后端
      const resultData = {
        session_id: result.session_id,
        web_url: result.web_url,
        mode: executeMode.value,
        executed_at: new Date().toISOString()
      }
      executionResults[currentTicket.value.id] = resultData
      await saveExecutionResult(currentTicket.value.id, resultData)
    }
  } catch (error) {
    const errorMsg = extractErrorMessage(error, '执行失败')
    ElMessage.error(errorMsg)
    executeResult.value = {
      success: false,
      message: errorMsg
    }
    resultDialogVisible.value = true
  } finally {
    loading.value = false
  }
}

// 打开 Web URL
const openWebUrl = (url) => {
  window.open(url, '_blank')
}

// 重试执行
const retryExecute = () => {
  resultDialogVisible.value = false
  promptModalVisible.value = true
}

// 测试嵌入页面
const testEmbedPage = () => {
  if (!testTaskId.value || !testProjectId.value) {
    ElMessage.warning('请输入 WIMS Task ID 和 Project ID')
    return
  }

  const params = new URLSearchParams({
    taskId: testTaskId.value,
    projectId: testProjectId.value
  })
  const url = `/embed?${params.toString()}`
  window.open(url, '_blank', 'width=1000,height=800,scrollbars=yes,resizable=yes')
}

// 初始化
onMounted(async () => {
  // 在页面加载时就请求通知权限
  await requestNotificationPermission()
  loadUsers()
  loadProjects()
  startAutoRefresh()
  parseUrlParams()
})
</script>

<style scoped>
.home-container {
  min-height: 100vh;
}

.header {
  background-color: #fff;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 60px;
  padding: 0 20px;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.main-content {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

.toolbar-card {
  margin-bottom: 20px;
}

.user-selector {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-selector .label {
  font-weight: 500;
  color: #606266;
}

.text-right {
  text-align: right;
}

.tickets-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.ticket-card {
  border-radius: 8px;
  margin-bottom: 20px;
}

.ticket-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 15px;
}

.ticket-info {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.project-name {
  font-size: 14px;
  color: #909399;
}

.ticket-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
  width: 100%;
  margin-top: 8px;
}

.opencode-status {
  margin: 15px 0;
  padding: 12px;
  background-color: #f0f9ff;
  border-left: 4px solid #3b82f6;
  border-radius: 4px;
}

.opencode-status .status-row,
.opencode-status .progress-row,
.opencode-status .result-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.opencode-status .status-row:last-child,
.opencode-status .progress-row:last-child,
.opencode-status .result-row:last-child {
  margin-bottom: 0;
}

.opencode-status .label {
  color: #606266;
  font-size: 13px;
  min-width: 80px;
}

.opencode-status .result-text {
  color: #303133;
  font-size: 13px;
  font-family: monospace;
}

.ticket-content {
  margin-bottom: 15px;
  padding: 10px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.content-text {
  color: #606266;
  line-height: 1.6;
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.ticket-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 15px;
  border-top: 1px solid #ebeef5;
  flex-wrap: wrap;
  gap: 10px;
}

.meta-info {
  display: flex;
  gap: 20px;
  color: #909399;
  font-size: 13px;
}

.meta-info span {
  display: flex;
  align-items: center;
  gap: 5px;
}

.action-area {
  display: flex;
  align-items: center;
  gap: 10px;
}

.action-area .label {
  color: #606266;
  font-size: 14px;
}

.execution-result {
  width: 100%;
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px dashed #ebeef5;
}

.result-info {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.result-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.result-item .label {
  color: #909399;
  min-width: 60px;
}

.result-item .value {
  color: #606266;
  font-family: monospace;
}

.last-message {
  margin-top: 15px;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 4px;
}

.last-message .label {
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.last-message .content {
  font-size: 13px;
  color: #606266;
  white-space: pre-wrap;
  word-break: breakall;
  max-height: 200px;
  overflow-y: auto;
}

.inline-prompt-editor {
  padding: 10px 0;
}

.inline-prompt-editor .module-section {
  margin-bottom: 20px;
  padding: 15px;
  background: #fafafa;
  border-radius: 8px;
}

.inline-prompt-editor .module-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.inline-prompt-editor .module-title {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.inline-prompt-editor .prompt-editor {
  margin-bottom: 15px;
}

.inline-prompt-editor .section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.inline-prompt-editor .section-header .label {
  font-weight: 600;
  color: #303133;
}

.inline-prompt-editor .execute-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px dashed #ebeef5;
}

.inline-prompt-editor .status-info {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px;
  background: #fff;
  border-radius: 4px;
  border: 1px solid #ebeef5;
}

.inline-prompt-editor .last-message-text {
  flex: 1;
  font-size: 13px;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 200px;
  overflow-y: auto;
}

.inline-prompt-editor .status-placeholder {
  padding: 20px;
  text-align: center;
  background: #fff;
  border-radius: 4px;
  border: 1px dashed #dcdfe6;
}

.inline-prompt-editor .append-section {
  background: #fff;
  padding: 15px;
  border-radius: 4px;
  border: 1px solid #ebeef5;
}

.inline-prompt-editor .append-actions {
  margin-top: 10px;
  display: flex;
  justify-content: flex-end;
}
</style>
