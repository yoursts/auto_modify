<template>
  <div class="user-config">
    <!-- 用户列表 -->
    <div class="section">
      <div class="section-header">
        <h3>用户列表</h3>
        <el-button type="primary" @click="showAddDialog">
          <el-icon><Plus /></el-icon>
          添加用户
        </el-button>
      </div>

      <el-table :data="users" style="width: 100%" v-loading="loading">
        <el-table-column prop="display_name" label="显示名称" min-width="120" />
        <el-table-column prop="username" label="用户名" min-width="100" />
        <el-table-column label="默认模式" width="100">
          <template #default="{ row }">
            <el-tag :type="row.default_mode === 'local' ? 'success' : 'primary'">
              {{ row.default_mode === 'local' ? '本地' : '服务器' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="OpenCode地址" min-width="200">
          <template #default="{ row }">
            <span class="text-ellipsis">{{ row.opencode_server }}</span>
          </template>
        </el-table-column>
        <el-table-column label="配置工程数" width="100" align="center">
          <template #default="{ row }">
            {{ Object.keys(row.local_paths || {}).length }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="editUser(row)">编辑</el-button>
            <el-button type="danger" link @click="deleteUser(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 添加/编辑用户弹框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑用户配置' : '添加用户'"
      width="700px"
      destroy-on-close
    >
      <el-form :model="userForm" label-width="120px" :rules="rules" ref="formRef">
        <el-form-item label="用户名" prop="username">
          <el-input
            v-model="userForm.username"
            placeholder="唯一标识，如：zhangsan"
            :disabled="isEdit"
          />
        </el-form-item>

        <el-form-item label="显示名称" prop="display_name">
          <el-input v-model="userForm.display_name" placeholder="如：张三" />
        </el-form-item>

        <el-form-item label="OpenCode地址" prop="opencode_server">
          <el-input v-model="userForm.opencode_server" placeholder="http://127.0.0.1:8880" />
        </el-form-item>

        <el-form-item label="默认模式">
          <el-radio-group v-model="userForm.default_mode">
            <el-radio label="local">本地模式</el-radio>
            <el-radio label="server">服务器模式</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-divider />

        <div class="section-title">
          <span>本地工程路径配置</span>
          <el-button type="primary" link @click="addPath">
            <el-icon><Plus /></el-icon>
            添加路径
          </el-button>
        </div>

        <div v-for="(item, index) in localPathList" :key="index" class="path-item">
          <el-row :gutter="10">
            <el-col :span="10">
              <el-select v-model="item.engine_id" placeholder="选择工程" style="width: 100%">
                <el-option
                  v-for="engine in allEngines"
                  :key="engine.id"
                  :label="engine.projectName + ' / ' + engine.name"
                  :value="engine.id"
                />
              </el-select>
            </el-col>
            <el-col :span="12">
              <el-input
                v-model="item.path"
                placeholder="本地路径，如：D:/projects/demo/backend"
              />
            </el-col>
            <el-col :span="2">
              <el-button type="danger" link @click="removePath(index)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </el-col>
          </el-row>
        </div>

        <el-empty v-if="localPathList.length === 0" description="暂无路径配置" :image-size="60" />
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveUser" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'

const users = ref([])
const projects = ref([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref(null)

// 表单数据
const userForm = reactive({
  username: '',
  display_name: '',
  opencode_server: 'http://127.0.0.1:8880',
  default_mode: 'local',
  local_paths: {}
})

// 本地路径列表（用于编辑）
const localPathList = ref([])

// 表单校验规则
const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9_]+$/, message: '只能包含字母、数字、下划线', trigger: 'blur' }
  ],
  display_name: [
    { required: true, message: '请输入显示名称', trigger: 'blur' }
  ],
  opencode_server: [
    { required: true, message: '请输入OpenCode地址', trigger: 'blur' },
    { pattern: /^http:\/\/.+/, message: '格式如：http://127.0.0.1:8880', trigger: 'blur' }
  ]
}

// 所有工程列表（用于选择）
const allEngines = computed(() => {
  const list = []
  projects.value.forEach(project => {
    project.engines?.forEach(engine => {
      list.push({
        ...engine,
        projectName: project.name
      })
    })
  })
  return list
})

// 加载用户列表
const loadUsers = async () => {
  loading.value = true
  try {
    const data = await api.getUsers()
    // 获取每个用户的详细配置
    const userDetails = await Promise.all(
      data.users.map(async u => {
        try {
          const config = await api.getUserConfig(u.username)
          return config
        } catch {
          return null
        }
      })
    )
    users.value = userDetails.filter(Boolean)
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
    console.error('加载项目失败', error)
  } finally {
    loading.value = false
  }
}

// 显示添加弹框
const showAddDialog = () => {
  isEdit.value = false
  Object.assign(userForm, {
    username: '',
    display_name: '',
    opencode_server: 'http://127.0.0.1:8880',
    default_mode: 'local',
    local_paths: {}
  })
  localPathList.value = []
  dialogVisible.value = true
}

// 编辑用户
const editUser = (user) => {
  isEdit.value = true
  Object.assign(userForm, {
    username: user.username,
    display_name: user.display_name,
    opencode_server: user.opencode_server || 'http://127.0.0.1:8880',
    default_mode: user.default_mode || 'local',
    local_paths: { ...(user.local_paths || {}) }
  })
  // 转换为列表形式
  localPathList.value = Object.entries(user.local_paths || {}).map(([engine_id, path]) => ({
    engine_id,
    path
  }))
  dialogVisible.value = true
}

// 删除用户
const deleteUser = async (user) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除用户 "${user.display_name}" 吗？`,
      '确认删除',
      { type: 'warning' }
    )
    await api.deleteUser(user.username)
    ElMessage.success('删除成功')
    loadUsers()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 添加路径
const addPath = () => {
  localPathList.value.push({ engine_id: '', path: '' })
}

// 删除路径
const removePath = (index) => {
  localPathList.value.splice(index, 1)
}

// 保存用户
const saveUser = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return

  // 转换路径列表为对象
  const local_paths = {}
  localPathList.value.forEach(item => {
    if (item.engine_id && item.path) {
      local_paths[item.engine_id] = item.path
    }
  })

  saving.value = true
  try {
    const saveData = {
      username: userForm.username,
      display_name: userForm.display_name,
      opencode_server: userForm.opencode_server,
      default_mode: userForm.default_mode,
      local_paths
    }

    await api.updateUserConfig(userForm.username, saveData)
    ElMessage.success(isEdit.value ? '修改成功' : '添加成功')
    dialogVisible.value = false
    loadUsers()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadUsers()
  loadProjects()
})
</script>

<style scoped>
.user-config {
  padding: 20px 0;
}

.section {
  margin-bottom: 30px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.section-header h3 {
  margin: 0;
  color: #303133;
}

.section-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  font-weight: 600;
  color: #606266;
}

.path-item {
  margin-bottom: 15px;
  padding: 15px;
  background-color: #f5f7fa;
  border-radius: 4px;
}

.text-ellipsis {
  display: inline-block;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
