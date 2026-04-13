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
                  @click="handleExecute(ticket, 'server')"
                  :disabled="!selectedEngines[ticket.id]"
                >
                  <el-icon><OfficeBuilding /></el-icon>
                  服务器修改
                </el-button>
                <el-button
                  type="success"
                  size="small"
                  @click="handleExecute(ticket, 'local')"
                  :disabled="!selectedEngines[ticket.id]"
                >
                  <el-icon><HomeFilled /></el-icon>
                  本地修改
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
                  <span class="label">Web URL:</span>
                  <el-link type="primary" :href="executionResults[ticket.id].web_url" target="_blank">
                    {{ executionResults[ticket.id].web_url }}
                  </el-link>
                </div>
              </div>
            </div>
          </el-card>
        </div>
      </div>
    </el-main>

    <!-- Prompt 弹框 -->
    <PromptModal
      v-model:visible="promptModalVisible"
      :ticket="currentTicket"
      :engine="currentEngine"
      :mode="executeMode"
      :prompt="generatedPrompt"
      @execute="handleExecuteConfirm"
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
import { ElMessage } from 'element-plus'
import api from '../api'
import PromptModal from '../components/PromptModal.vue'

// 数据
const users = ref([])
const currentUser = ref('')
const tickets = ref([])
const projects = ref([])
const loading = ref(false)
const selectedEngines = reactive({})

// 执行结果（从后端 API 加载）
const executionResults = reactive({})

const loadExecutionResults = async (ticketId) => {
  try {
    const data = await api.getExecutionResults(ticketId)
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

// 查看任务状态
const checkTaskStatus = async (ticketId) => {
  const result = executionResults[ticketId]
  if (!result?.session_id) return

  currentTicket.value = tickets.value.find(t => t.id === ticketId)
  taskStatusLoading.value = true
  taskStatusDialogVisible.value = true
  currentTaskStatus.value = null

  try {
    const data = await api.getTaskStatus(result.session_id)
    currentTaskStatus.value = data
  } catch (error) {
    ElMessage.error('查询任务状态失败')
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

// 加载用户列表
const loadUsers = async () => {
  loading.value = true
  try {
    const data = await api.getUsers()
    users.value = data.users || []
    if (users.value.length > 0 && !currentUser.value) {
      currentUser.value = users.value[0].username
      await loadTickets()
    }
  } catch (error) {
    ElMessage.error('加载用户列表失败')
  } finally {
    loading.value = false
  }
}

// 加载项目列表
const loadProjects = async () => {
  loading.value = true
  try {
    const data = await api.getProjects()
    projects.value = data.projects || []
  } catch (error) {
    ElMessage.error('加载项目列表失败')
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
    ElMessage.error('加载工单列表失败')
  } finally {
    loading.value = false
  }
}

// 用户切换
const handleUserChange = () => {
  loadTickets()
}

// 点击执行按钮
const handleExecute = async (ticket, mode) => {
  const engineId = selectedEngines[ticket.id]
  if (!engineId) {
    ElMessage.warning('请选择执行工程')
    return
  }

  const engine = getEnginesByProject(ticket.project_name).find(e => e.id === engineId)

  currentTicket.value = ticket
  currentEngine.value = engine
  executeMode.value = mode

  // 检查是否已经在处理中，如果是则直接执行，不弹框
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
      mode: mode
    })
    generatedPrompt.value = data.prompt
    promptModalVisible.value = true
  } catch (error) {
    ElMessage.error('构建 Prompt 失败')
  } finally {
    loading.value = false
  }
}

// 确认执行
const handleExecuteConfirm = async (data) => {
  const prompt = data.prompt
  const model = data.model

  promptModalVisible.value = false
  loading.value = true

  try {
    let result
    if (executeMode.value === 'server') {
      result = await api.executeServer({
        prompt: prompt,
        engine_id: currentEngine.value.id,
        ticket_id: currentTicket.value.id,
        model: model ? {
          providerID: model.split('/')[0],
          modelID: model.split('/')[1]
        } : null
      })
    } else {
      result = await api.executeLocal({
        prompt: prompt,
        engine_id: currentEngine.value.id,
        username: currentUser.value,
        ticket_id: currentTicket.value.id,
        model: model ? {
          providerID: model.split('/')[0],
          modelID: model.split('/')[1]
        } : null
      })
    }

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
    ElMessage.error(error.response?.data?.detail || '执行失败')
    executeResult.value = {
      success: false,
      message: error.response?.data?.detail || '执行失败'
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

// 初始化
onMounted(() => {
  loadUsers()
  loadProjects()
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
  word-break: break-all;
  max-height: 200px;
  overflow-y: auto;
}
</style>
