<template>
  <div class="embed-container" v-loading="loading">
    <div class="embed-content">
      <!-- 任务信息 -->
      <div class="task-info">
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="工单">{{ ticketInfo.id || ticketInfo.ticket_id }}</el-descriptions-item>
          <el-descriptions-item label="标题">{{ ticketInfo.title }}</el-descriptions-item>
          <el-descriptions-item label="项目" :span="2">{{ ticketInfo.project_name }}</el-descriptions-item>
          <el-descriptions-item label="需求内容" :span="2">
            <div class="ticket-content">{{ ticketInfo.content }}</div>
          </el-descriptions-item>
        </el-descriptions>
      </div>

      <!-- OpenCode URL -->
      <div v-if="webUrl" class="web-url-section">
        <span class="url-label">
          <el-icon><Link /></el-icon>
          OpenCode 链接：
        </span>
        <el-link :href="webUrl" target="_blank" type="primary">
          {{ webUrl }}
        </el-link>
      </div>

      <!-- 模块1: 初始 Prompt -->
      <div class="module-section" v-loading="generating" element-loading-text="正在生成 Prompt...">
        <div class="module-header">
          <span class="module-title">1. 初始 Prompt</span>
          <el-tag v-if="sessionId" type="info" size="small">
            Session: {{ sessionId }}
          </el-tag>
        </div>

        <el-form :model="formData" label-width="80px" size="small">
          <el-form-item label="执行工程">
            <el-select v-model="formData.engine_id" placeholder="选择工程" style="width: 100%" :disabled="!!sessionId || generating">
              <el-option
                v-for="engine in engines"
                :key="engine.id"
                :label="engine.name"
                :value="engine.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="执行模式">
            <el-radio-group v-model="formData.mode" :disabled="!!sessionId || generating">
              <el-radio label="server">服务器模式</el-radio>
              <el-radio label="local">本地模式</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="模型">
            <el-select v-model="formData.model" placeholder="选择模型" style="width: 100%" :disabled="!!sessionId || generating">
               <el-option label="Kimi 2.5 (kimi-for-coding/k2p5)" value="kimi-for-coding/k2p5" />
              <el-option label="MiniMax2.5 (wisoft/MiniMax-M2.5)" value="wisoft/MiniMax-M2.5" />
              <el-option label="GLM-4.7 (wisoft/GLM-4.7)" value="wisoft/GLM-4.7" />
            </el-select>
          </el-form-item>
        </el-form>

        <div class="prompt-editor">
          <div class="section-header">
            <span class="label">Prompt（可编辑）:</span>
            <el-button type="primary" link size="small" @click="resetPrompt" :disabled="!!sessionId || generating">
              <el-icon><RefreshLeft /></el-icon>
              重置
            </el-button>
          </div>
          <el-input
            v-model="formData.prompt"
            type="textarea"
            :rows="8"
            placeholder="请输入 Prompt..."
            resize="vertical"
            :disabled="!!sessionId || generating"
          />
        </div>

        <!-- 提示信息 -->
        <el-alert
          v-if="formData.mode === 'local'"
          title="本地执行说明"
          type="info"
          :closable="false"
          show-icon
          style="margin-bottom: 15px;"
        >
          <template #default>
            将调用您本地的 OpenCode 服务，请确保服务已启动
          </template>
        </el-alert>

        <!-- 执行按钮 -->
        <div class="execute-actions">
          <el-button @click="handleGeneratePrompt" :loading="generating" :disabled="!!sessionId || generating">
            <el-icon><RefreshLeft /></el-icon>
            生成 Prompt
          </el-button>
          <el-button type="primary" @click="handleExecuteOpenCode" :loading="executing" :disabled="!formData.prompt?.trim() || !!sessionId || generating">
            <el-icon><Check /></el-icon>
            调用 OpenCode
          </el-button>
        </div>
      </div>

      <!-- 模块2: 回复内容 -->
      <div v-if="sessionId" class="module-section">
        <div class="module-header">
          <span class="module-title">2. 回复内容</span>
          <el-button type="primary" size="small" @click="queryStatus" :loading="querying">
            <el-icon><Search /></el-icon>
            {{ taskStatus?.is_completed ? '再次查询' : '查询状态' }}
          </el-button>
        </div>

        <div v-if="taskStatus" class="status-info">
          <el-tag :type="taskStatus.is_completed ? 'success' : 'warning'" style="margin-right: 10px;">
            {{ taskStatus.is_completed ? '已完成' : '进行中' }}
          </el-tag>
          <span v-if="taskStatus.full_response" class="last-message-text">
            {{ taskStatus.full_response }}
          </span>
          <span v-else-if="taskStatus.last_message" class="last-message-text">
            {{ taskStatus.last_message }}
          </span>
        </div>

        <div v-else class="status-placeholder">
          <el-text type="info">点击"查询状态"按钮查看 OpenCode 回复</el-text>
        </div>
      </div>

      <!-- 模块3: 附加消息 -->
      <div v-if="sessionId" class="module-section">
        <div class="module-header">
          <span class="module-title">3. 附加消息</span>
        </div>
        <div class="append-section">
          <el-input
            v-model="appendMessage"
            type="textarea"
            :rows="4"
            placeholder="如果对完成情况不满意或有附加需求，请在此输入..."
            resize="vertical"
          />
          <div class="append-actions">
            <el-button type="primary" @click="sendAppendMessage" :loading="sendingAppend" :disabled="!appendMessage?.trim()">
              <el-icon><Promotion /></el-icon>
              发送附加消息
            </el-button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { RefreshLeft, Check, Search, Promotion, Link } from '@element-plus/icons-vue'
import api from '../api'

const route = useRoute()

const extractErrorMessage = (error, defaultMsg) => {
  return error.response?.data?.detail || error.message || defaultMsg
}

const ticketInfo = ref({})
const username = ref('')

const engines = ref([])
const generating = ref(false)
const executing = ref(false)
const querying = ref(false)
const sendingAppend = ref(false)
const loading = ref(false)
const sessionId = ref('')
const webUrl = ref('')
const taskStatus = ref(null)
const appendMessage = ref('')
const originalPrompt = ref('')

// 任务状态跟踪
const taskCompleted = ref(false)
let statusCheckInterval = null

const formData = reactive({
  engine_id: '',
  mode: 'server',
  model: 'kimi-for-coding/k2p5',
  prompt: ''
})

const parseUrlParams = async () => {
  const query = route.query

  const taskId = query.taskId || query.task_id
  const projectId = query.projectId || query.project_id

  if (taskId && projectId) {
    loading.value = true
    let completed = 0

    loadTaskInfo(taskId).finally(() => {
      completed++
      if (completed >= 2) {
        loading.value = false
      }
    })

    loadEngines(projectId).finally(() => {
      completed++
      if (completed >= 2) {
        loading.value = false
      }
    })
  } else if (query.ticket_id || query.id) {
    ticketInfo.value = {
      id: query.ticket_id || query.id,
      ticket_id: query.ticket_id || query.id,
      title: query.title || '',
      project_name: query.project_name || query.project || '',
      content: query.content || query.description || ''
    }

    if (query.username) {
      username.value = query.username
    }

    if (ticketInfo.value.id) {
      loadEnginesByProjectName()

      try {
        const sessionResponse = await api.getTicketSession(ticketInfo.value.id)
        if (sessionResponse.exists && sessionResponse.session_id) {
          sessionId.value = sessionResponse.session_id
          webUrl.value = sessionResponse.web_url || ''
          if (sessionResponse.mode) {
            formData.mode = sessionResponse.mode
          }
          if (sessionResponse.engine_id) {
            formData.engine_id = sessionResponse.engine_id
          }
          if (sessionResponse.model) {
            formData.model = sessionResponse.model
          }
        }
      } catch (e) {
        console.error('查询工单session失败:', e)
      }
    }
  }
}

const loadTaskInfo = async (taskId) => {
  try {
    const response = await api.getWimsTask(taskId)
    if (response.data) {
      const taskData = response.data
      ticketInfo.value = {
        id: taskData.taskId,
        ticket_id: taskData.taskId,
        title: taskData.taskName || '',
        project_name: taskData.projectCname || '',
        content: taskData.taskDesc || ''
      }

      if (taskData.personName) {
        username.value = taskData.personName
      }

      try {
        const sessionResponse = await api.getTicketSession(taskData.taskId)
        if (sessionResponse.exists && sessionResponse.session_id) {
          sessionId.value = sessionResponse.session_id
          webUrl.value = sessionResponse.web_url || ''
          if (sessionResponse.mode) {
            formData.mode = sessionResponse.mode
          }
          if (sessionResponse.engine_id) {
            formData.engine_id = sessionResponse.engine_id
          }
          if (sessionResponse.model) {
            formData.model = sessionResponse.model
          }
        }
      } catch (e) {
        console.error('查询工单session失败:', e)
      }
    }
  } catch (error) {
    console.error('加载工单信息失败:', error)
    ElMessage.error('加载工单信息失败: ' + extractErrorMessage(error, '未知错误'))
  }
}

const loadEngines = async (projectId) => {
  try {
    const response = await api.getWimsProject(projectId)
    if (response.srcs && response.srcs.length > 0) {
      engines.value = response.srcs.map(src => ({
        id: src.code,
        name: src.code,
        src: src.src,
        revision: src.revision
      }))

      if (engines.value.length > 0) {
        formData.engine_id = engines.value[0].id
      }
    } else {
      ElMessage.warning('该项目下没有工程')
    }
  } catch (error) {
    console.error('加载工程列表失败:', error)
    ElMessage.error('加载工程列表失败: ' + extractErrorMessage(error, '未知错误'))
  }
}

const loadEnginesByProjectName = async () => {
  try {
    const projectName = ticketInfo.value.project_name
    const response = await api.getProjects()
    const project = response.projects?.find(p => p.name === projectName)
    if (project) {
      engines.value = project.engines || []
      if (engines.value.length > 0) {
        formData.engine_id = engines.value[0].id
      }
    }
  } catch (error) {
    console.error('加载工程列表失败:', error)
  }
}

const buildPrompt = async () => {
  if (!formData.engine_id || !ticketInfo.value.id && !ticketInfo.value.ticket_id) return

  try {
    const ticketId = ticketInfo.value.id || ticketInfo.value.ticket_id
    const response = await api.buildPrompt({
      ticket_id: ticketId,
      project_name: ticketInfo.value.project_name,
      engine_id: formData.engine_id,
      mode: formData.mode,
      title: ticketInfo.value.title,
      content: ticketInfo.value.content
    })

    if (response && response.prompt) {
      formData.prompt = response.prompt
      originalPrompt.value = response.prompt
    } else {
      throw new Error('返回数据格式错误，缺少 prompt 字段')
    }
  } catch (error) {
    throw error
  }
}

const resetPrompt = () => {
  formData.prompt = originalPrompt.value
}

const handleGeneratePrompt = async () => {
  if (!formData.engine_id) {
    ElMessage.warning('请选择执行工程')
    return
  }

  generating.value = true

  try {
    await buildPrompt()
    ElMessage.success('Prompt 生成成功')
  } catch (e) {
    ElMessage.error('生成 Prompt 失败: ' + extractErrorMessage(e, '未知错误'))
  } finally {
    generating.value = false
  }
}

const handleExecuteOpenCode = async () => {
  if (!formData.prompt?.trim()) {
    ElMessage.warning('请先生成 Prompt')
    return
  }

  if (!formData.engine_id) {
    ElMessage.warning('请选择执行工程')
    return
  }

  const [providerID, modelID] = formData.model.split('/')
  const model = { providerID, modelID }

  executing.value = true

  try {
    const requestData = {
      ticket_id: ticketInfo.value.id || ticketInfo.value.ticket_id,
      project_name: ticketInfo.value.project_name,
      prompt: formData.prompt,
      engine_id: formData.engine_id,
      model: model,
      mode: formData.mode
    }

    if (username.value) {
      requestData.username = username.value
    }

    const result = await api.execute(requestData)

    sessionId.value = result.session_id
    webUrl.value = result.web_url

    taskStatus.value = null
    taskCompleted.value = false

    try {
      await api.saveTicketSession({
        ticket_id: ticketInfo.value.id || ticketInfo.value.ticket_id,
        session_id: result.session_id,
        web_url: result.web_url,
        mode: formData.mode,
        engine_id: formData.engine_id,
        model: formData.model
      })
    } catch (e) {
      console.error('保存工单session失败:', e)
    }

    ElMessage.success('任务已提交')

    // 启动定时查询任务状态（每30秒查询一次）
    startAutoStatusCheck()

    window.parent.postMessage({
      type: 'opencode-executed',
      data: {
        session_id: result.session_id,
        web_url: result.web_url,
        mode: formData.mode
      }
    }, '*')
  } catch (error) {
    ElMessage.error('执行失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    executing.value = false
  }
}

// 请求浏览器通知权限
const requestNotificationPermission = async () => {
  if ('Notification' in window) {
    const permission = await Notification.requestPermission()
    return permission === 'granted'
  }
  return false
}

// 标签页标题闪烁
const blinkTitle = (duration = 10000) => {
  const originalTitle = document.title
  let isBlinking = true
  let count = 0
  const maxCount = 20 // 闪烁10秒，每0.5秒一次
  
  const interval = setInterval(() => {
    if (isBlinking) {
      document.title = '🔔 任务完成!'
    } else {
      document.title = originalTitle
    }
    isBlinking = !isBlinking
    count++
    
    if (count >= maxCount) {
      clearInterval(interval)
      document.title = originalTitle
    }
  }, 500)
  
  // 点击页面时停止闪烁
  const stopBlinking = () => {
    clearInterval(interval)
    document.title = originalTitle
    document.removeEventListener('click', stopBlinking)
  }
  document.addEventListener('click', stopBlinking)
}

// 震动提醒
const vibrate = () => {
  if ('vibrate' in navigator) {
    // 震动模式：短震动3次
    navigator.vibrate([100, 50, 100, 50, 100])
  }
}

// 音频提醒
const playNotificationSound = () => {
  try {
    const audioContext = new (window.AudioContext || window.webkitAudioContext)()
    const oscillator = audioContext.createOscillator()
    const gainNode = audioContext.createGain()
    
    oscillator.connect(gainNode)
    gainNode.connect(audioContext.destination)
    
    oscillator.frequency.value = 800
    oscillator.type = 'sine'
    gainNode.gain.value = 0.3
    
    oscillator.start()
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5)
    oscillator.stop(audioContext.currentTime + 0.5)
  } catch (e) {
    console.warn('播放提示音失败:', e)
  }
}

// 发送完整提醒（用于自动查询发现任务完成时）
const showCompleteNotification = (ticketId) => {
  // 标签页闪烁
  blinkTitle()
  
  // 震动提醒
  vibrate()
  
  // 音频提醒
  playNotificationSound()
  
  // 页面内弹窗提醒
  ElMessage({
    message: `工单 ${ticketId} 的代码修改任务已完成！`,
    type: 'success',
    duration: 3000, // 3秒后自动关闭
    showClose: true
  })
}

// 启动定时查询任务状态
const startAutoStatusCheck = () => {
  // 如果已有定时任务，先停止
  stopAutoStatusCheck()
  
  // 每30秒查询一次任务状态
  statusCheckInterval = setInterval(async () => {
    if (sessionId.value && !taskCompleted.value) {
      const data = await api.getTaskStatus(sessionId.value, formData.mode)
      taskStatus.value = data
      
      if (data.last_question) {
        formData.prompt = data.last_question
        originalPrompt.value = data.last_question
      }
      
      if (data.is_completed) {
        taskCompleted.value = true
        stopAutoStatusCheck()
        
        // 直接使用 task-status 返回的 last_message 作为完整回复
        if (data.last_message) {
          taskStatus.value.full_response = data.last_message
        }
        
        // 触发完整提醒
        const ticketId = ticketInfo.value.id || ticketInfo.value.ticket_id
        showCompleteNotification(ticketId)
      }
    }
  }, 30000) // 30秒
}

// 停止定时查询任务状态
const stopAutoStatusCheck = () => {
  if (statusCheckInterval) {
    clearInterval(statusCheckInterval)
    statusCheckInterval = null
  }
}

const queryStatus = async (isAutoQuery = false) => {
  if (!sessionId.value) return

  querying.value = true

  try {
    const data = await api.getTaskStatus(sessionId.value, formData.mode)
    taskStatus.value = data

    if (data.last_question) {
      formData.prompt = data.last_question
      originalPrompt.value = data.last_question
    }

    if (data.is_completed) {
      // 直接使用 task-status 返回的 last_message 作为完整回复
      if (data.last_message) {
        taskStatus.value.full_response = data.last_message
      }
      
      // 手动查询：只显示普通提示
      if (!isAutoQuery) {
        ElMessage.success('任务已完成')
      } else {
        // 自动查询：触发完整提醒
        const ticketId = ticketInfo.value.id || ticketInfo.value.ticket_id
        showCompleteNotification(ticketId)
      }
    }
  } catch (error) {
    ElMessage.error('查询状态失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    querying.value = false
  }
}

const sendAppendMessage = async () => {
  if (!appendMessage.value?.trim() || !sessionId.value) return

  sendingAppend.value = true

  try {
    await api.sendAppendMessage(sessionId.value, appendMessage.value, formData.mode)
    appendMessage.value = ''

    ElMessage.success('附加消息已发送，请稍候查询状态')

    setTimeout(() => {
      queryStatus()
    }, 2000)
  } catch (error) {
    ElMessage.error('发送附加消息失败: ' + extractErrorMessage(error, '未知错误'))
  } finally {
    sendingAppend.value = false
  }
}

onMounted(async () => {
  // 在页面加载时就请求通知权限
  await requestNotificationPermission()
  await parseUrlParams()
})

// 页面卸载时清理
onUnmounted(() => {
  stopAutoStatusCheck()
})
</script>

<style scoped>
.embed-container {
  width: 100vw;
  height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  overflow-y: auto;
  padding: 20px;
  box-sizing: border-box;
}

.embed-content {
  width: calc(100% - 40px);
  max-width: 1400px;
  min-width: 800px;
  margin: 0 auto;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  padding: 30px;
  box-sizing: border-box;
}

.task-info {
  margin-bottom: 20px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
  border-left: 4px solid #409eff;
}

.ticket-content {
  max-height: 100px;
  overflow-y: auto;
  white-space: pre-wrap;
  color: #606266;
  font-size: 13px;
}

.module-section {
  margin-bottom: 20px;
  padding: 20px;
  background: #f8f9fa;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
}

.module-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 2px solid #e4e7ed;
}

.module-title {
  font-weight: 600;
  color: #303133;
  font-size: 16px;
}

.prompt-editor {
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.section-header .label {
  font-weight: 600;
  color: #303133;
}

.execute-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px dashed #dcdfe6;
}

.status-info {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 15px;
  background: #fff;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
}

.last-message-text {
  flex: 1;
  font-size: 13px;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 200px;
  overflow-y: auto;
}

.status-placeholder {
  padding: 30px;
  text-align: center;
  background: #fff;
  border-radius: 4px;
  border: 1px dashed #dcdfe6;
}

.append-section {
  background: #fff;
  padding: 20px;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
}

.append-actions {
  margin-top: 15px;
  display: flex;
  justify-content: flex-end;
}

.web-url-section {
  margin: 20px 0;
  padding: 15px 20px;
  background: #f0f9ff;
  border-radius: 8px;
  border: 1px solid #bae7ff;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.web-url-section .url-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

@media (max-width: 768px) {
  .embed-content {
    width: calc(100% - 20px);
    padding: 15px;
    min-width: unset;
  }

  .module-section {
    padding: 15px;
  }

  .task-info {
    padding: 15px;
  }
}
</style>
