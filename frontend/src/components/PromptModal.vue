<template>
  <el-dialog
    v-model="visible"
    title="确认执行任务"
    width="700px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <div v-if="ticket && engine" class="modal-content">
      <!-- 任务信息 -->
      <div class="task-info">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="工单">{{ ticket.id }}</el-descriptions-item>
          <el-descriptions-item label="标题">{{ ticket.title }}</el-descriptions-item>
          <el-descriptions-item label="工程">{{ engine.name }}</el-descriptions-item>
          <el-descriptions-item label="模式" :span="3">
            <el-tag :type="mode === 'server' ? 'primary' : 'success'">
              {{ mode === 'server' ? '服务器执行' : '本地执行' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="模型" :span="3">
            <el-select v-model="selectedModel" placeholder="选择模型" size="small" style="width: 200px">
               <el-option label="Kimi 2.5 (kimi-for-coding/k2p5)" value="kimi-for-coding/k2p5" />
              <el-option label="MiniMax2.5 (wisoft/MiniMax-M2.5)" value="wisoft/MiniMax-M2.5" />
              <el-option label="GLM-4.7 (wisoft/GLM-4.7)" value="wisoft/GLM-4.7" />
            </el-select>
          </el-descriptions-item>
        </el-descriptions>
      </div>

      <!-- Prompt 编辑区 -->
      <div class="prompt-section">
        <div class="section-header">
          <span class="label">Prompt（可编辑）:</span>
          <el-button type="primary" link @click="resetPrompt">
            <el-icon><RefreshLeft /></el-icon>
            重置
          </el-button>
        </div>
        <el-input
          v-model="editablePrompt"
          type="textarea"
          :rows="12"
          placeholder="请输入 Prompt..."
          resize="vertical"
        />
      </div>

      <!-- 提示信息 -->
      <el-alert
        v-if="mode === 'local'"
        title="本地执行说明"
        type="info"
        :closable="false"
        show-icon
      >
        <template #default>
          将调用您本地的 OpenCode 服务 (http://127.0.0.1:8880)，请确保服务已启动
        </template>
      </el-alert>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="handleExecute" :loading="loading">
          <el-icon><Check /></el-icon>
          确认执行
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'

export default {
  name: 'PromptModal',
  props: {
    visible: Boolean,
    ticket: Object,
    engine: Object,
    mode: String,
    prompt: String
  },
  emits: ['update:visible', 'execute'],
  setup(props, { emit }) {
    const loading = ref(false)
    const editablePrompt = ref('')
    const originalPrompt = ref('')
    const selectedModel = ref('kimi-for-coding/k2p5')

    // 双向绑定 visible
    const visible = computed({
      get: () => props.visible,
      set: (val) => emit('update:visible', val)
    })

    // 监听 prompt 变化
    watch(() => props.prompt, (newVal) => {
      editablePrompt.value = newVal
      originalPrompt.value = newVal
    }, { immediate: true })

    // 重置 Prompt
    const resetPrompt = () => {
      editablePrompt.value = originalPrompt.value
    }

    // 执行
    const handleExecute = () => {
      if (!editablePrompt.value.trim()) {
        ElMessage.warning('Prompt 不能为空')
        return
      }
      emit('execute', {
        prompt: editablePrompt.value,
        model: selectedModel.value
      })
    }

    return {
      visible,
      loading,
      editablePrompt,
      originalPrompt,
      selectedModel,
      resetPrompt,
      handleExecute
    }
  }
}
</script>

<style scoped>
.modal-content {
  padding: 10px 0;
}

.task-info {
  margin-bottom: 20px;
}

.prompt-section {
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

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
