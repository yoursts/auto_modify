<template>
  <el-dialog
    v-model="visible"
    title="OpenCode 自动修改"
    width="800px"
    :close-on-click-modal="false"
    :show-close="showClose"
    destroy-on-close
    @closed="handleClose"
  >
    <div class="opencode-dialog-content">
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

      <!-- 模块1: 初始 Prompt -->
      <div class="module-section">
        <div class="module-header">
          <span class="module-title">1. 初始 Prompt</span>
          <el-tag v-if="sessionId" type="info" size="small">
            Session: {{ sessionId }}
          </el-tag>
        </div>

        <el-form :model="formData" label-width="80px" size="small">
          <el-form-item label="执行工程">
            <el-select v-model="formData.engine_id" placeholder="选择工程" style="width: 100%" :disabled="!!sessionId" @change="handleEngineChange">
              <el-option
                v-for="engine in engines"
                :key="engine.id"
                :label="engine.name"
                :value="engine.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="执行模式">
            <el-radio-group v-model="formData.mode" :disabled="!!sessionId">
              <el-radio label="server">服务器模式</el-radio>
              <el-radio label="local">本地模式</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="模型">
            <el-select v-model="formData.model" placeholder="选择模型" style="width: 100%" :disabled="!!sessionId">
              <el-option label="Kimi 2.5 (kimi-for-coding/k2p5)" value="kimi-for-coding/k2p5" />
              <el-option label="MiniMax2.5 (wisoft/MiniMax-M2.5)" value="wisoft/MiniMax-M2.5" />
              <el-option label="GLM-4.7 (wisoft/GLM-4.7)" value="wisoft/GLM-4.7" />
            </el-select>
          </el-form-item>
        </el-form>

        <div class="prompt-editor">
          <div class="section-header">
            <span class="label">Prompt（可编辑）:</span>
            <el-button type="primary" link size="small" @click="resetPrompt" :disabled="!!sessionId">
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
            :disabled="!!sessionId"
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
          <el-button type="primary" @click="handleExecute" :loading="executing" :disabled="!!sessionId">
            <el-icon><Check /></el-icon>
            确认执行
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

      <!-- Opencode URL -->
      <div v-if="webUrl" class="web-url-section">
        <el-text type="primary">
          <el-link :href="webUrl" target="_blank">
            <el-icon><Link /></el-icon>
            在 OpenCode 中查看
          </el-link>
        </el-text>
      </div>
    </div>

    <template #footer v-if="showClose">
      <el-button @click="visible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'
import { RefreshLeft, Check, Search, Promotion, Link } from '@element-plus/icons-vue'

export default {
  name: 'OpenCodeDialog',
  props: {
    value: Boolean,
    ticketInfo: {
      type: Object,
      default: () => ({})
    },
    username: {
      type: String,
      default: ''
    },
    showClose: {
      type: Boolean,
      default: true
    }
  },
  emits: ['input', 'executed'],
  setup(props, { emit }) {
    const visible = computed({
      get: () => props.value,
      set: (val) => emit('input', val)
    })

const engines = ref([])
const executing = ref(false)
const querying = ref(false)
const sendingAppend = ref(false)
const sessionId = ref('')
const webUrl = ref('')
const taskStatus = ref(null)
const appendMessage = ref('')
const originalPrompt = ref('')

const formData = reactive({
  engine_id: '',
  mode: 'server',
  model: 'kimi-for-coding/k2p5',
  prompt: ''
})

watch(() => props.modelValue, (val) => {
  if (val && props.ticketInfo) {
    loadEngines()
    initForm()
  }
})

const initForm = () => {
  formData.engine_id = ''
  formData.mode = 'server'
  formData.model = 'kimi-for-coding/k2p5'
  formData.prompt = ''
  sessionId.value = ''
  webUrl.value = ''
  taskStatus.value = null
  appendMessage.value = ''
}

const loadEngines = async () => {
  try {
    const projectName = props.ticketInfo.project_name
    const response = await api.getProjects()
    const project = response.projects?.find(p => p.name === projectName)
    if (project) {
      engines.value = project.engines || []
    }
  } catch (error) {
    console.error('加载工程列表失败:', error)
  }
}

const handleEngineChange = () => {
  buildPrompt()
}

const buildPrompt = async () => {
  if (!formData.engine_id || !props.ticketInfo.id && !props.ticketInfo.ticket_id) return

  try {
    const ticketId = props.ticketInfo.id || props.ticketInfo.ticket_id
    const response = await api.buildPrompt({
      ticket_id: ticketId,
      project_name: props.ticketInfo.project_name,
      engine_id: formData.engine_id,
      mode: formData.mode,
      title: props.ticketInfo.title,
      content: props.ticketInfo.content
    })
    formData.prompt = response.prompt
    originalPrompt.value = response.prompt
  } catch (error) {
    ElMessage.error('构建 Prompt 失败')
  }
}

const resetPrompt = () => {
  formData.prompt = originalPrompt.value
}

const handleExecute = async () => {
  if (!formData.prompt?.trim()) {
    ElMessage.warning('Prompt 不能为空')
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
      ticket_id: props.ticketInfo.id || props.ticketInfo.ticket_id,
      project_name: props.ticketInfo.project_name || '',
      prompt: formData.prompt,
      engine_id: formData.engine_id,
      model: model,
      mode: formData.mode
    }

    if (props.username) {
      requestData.username = props.username
    }

    const result = await api.execute(requestData)

    sessionId.value = result.session_id
    webUrl.value = result.web_url

    ElMessage.success('任务已提交')

    emit('executed', {
      session_id: result.session_id,
      web_url: result.web_url,
      mode: formData.mode
    })
  } catch (error) {
    ElMessage.error('执行失败: ' + (error.message || error))
  } finally {
    executing.value = false
  }
}

const queryStatus = async () => {
  if (!sessionId.value) return

  querying.value = true

  try {
    const data = await api.getTaskStatus(sessionId.value)
    taskStatus.value = data

    if (data.is_completed) {
      try {
        const responseData = await api.getSessionResponse(sessionId.value)
        if (responseData.response) {
          taskStatus.value.full_response = responseData.response
        }
      } catch (e) {
        console.error('获取完整回复失败:', e)
      }
      ElMessage.success('任务已完成')
    }
  } catch (error) {
    ElMessage.error('查询状态失败: ' + (error.message || error))
  } finally {
    querying.value = false
  }
}

const sendAppendMessage = async () => {
  if (!appendMessage.value?.trim() || !sessionId.value) return

  sendingAppend.value = true

  try {
    await api.sendAppendMessage(sessionId.value, appendMessage.value)
    appendMessage.value = ''

    ElMessage.success('附加消息已发送，请稍候查询状态')

    setTimeout(() => {
      queryStatus()
    }, 2000)
  } catch (error) {
    ElMessage.error('发送附加消息失败: ' + (error.message || error))
  } finally {
    sendingAppend.value = false
  }
}

const handleClose = () => {
  initForm()
}

onMounted(() => {
  if (props.value && props.ticketInfo) {
    loadEngines()
    initForm()
  }
})

return {
  visible,
  engines,
  executing,
  querying,
  sendingAppend,
  sessionId,
  webUrl,
  taskStatus,
  appendMessage,
  originalPrompt,
  formData,
  handleEngineChange,
  resetPrompt,
  handleExecute,
  queryStatus,
  sendAppendMessage,
  handleClose
}
  }
}
</script>

<style scoped>
.opencode-dialog-content {
  max-height: 70vh;
  overflow-y: auto;
}

.task-info {
  margin-bottom: 20px;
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
  padding: 15px;
  background: #fafafa;
  border-radius: 8px;
}

.module-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.module-title {
  font-weight: 600;
  color: #303133;
  font-size: 14px;
}

.prompt-editor {
  margin-bottom: 15px;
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
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px dashed #ebeef5;
}

.status-info {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px;
  background: #fff;
  border-radius: 4px;
  border: 1px solid #ebeef5;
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
  padding: 20px;
  text-align: center;
  background: #fff;
  border-radius: 4px;
  border: 1px dashed #dcdfe6;
}

.append-section {
  background: #fff;
  padding: 15px;
  border-radius: 4px;
  border: 1px solid #ebeef5;
}

.append-actions {
  margin-top: 10px;
  display: flex;
  justify-content: flex-end;
}

.web-url-section {
  margin-top: 15px;
  text-align: center;
}
</style>
