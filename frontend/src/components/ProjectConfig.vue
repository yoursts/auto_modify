<template>
  <div class="project-config" v-loading="loading">
    <div class="toolbar">
      <el-button type="primary" @click="showAddDialog">
        <el-icon><Plus /></el-icon>
        添加项目
      </el-button>
    </div>

    <el-collapse v-model="activeProjects">
      <el-collapse-item
        v-for="project in projects"
        :key="project.id"
        :title="project.name"
        :name="project.id"
      >
        <div class="project-detail">
          <p class="description">{{ project.description || '暂无描述' }}</p>

          <h4>工程列表</h4>
          <el-table :data="project.engines" style="width: 100%" size="small">
            <el-table-column prop="name" label="工程名称" />
            <el-table-column prop="type" label="类型" width="100">
              <template #default="{ row }">
                <el-tag size="small">{{ row.type }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="server_path" label="服务器路径" show-overflow-tooltip />
            <el-table-column label="前后端分离" width="100">
              <template #default="{ row }">
                <el-tag v-if="row.is_separated" type="warning" size="small">是</el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
          </el-table>

          <div class="project-actions">
            <el-button type="primary" link @click="editProject(project)">
              编辑
            </el-button>
            <el-button type="danger" link @click="deleteProject(project)">
              删除
            </el-button>
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>

    <el-empty v-if="projects.length === 0" description="暂无项目配置" />

    <!-- 添加/编辑项目弹框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑项目' : '添加项目'"
      width="600px"
    >
      <el-form :model="projectForm" label-width="100px">
        <el-form-item label="项目ID">
          <el-input v-model="projectForm.id" placeholder="唯一标识，如：projectA" />
        </el-form-item>
        <el-form-item label="项目名称">
          <el-input v-model="projectForm.name" placeholder="显示名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="projectForm.description" type="textarea" rows="2" />
        </el-form-item>

        <el-divider>工程配置</el-divider>

        <div v-for="(engine, index) in projectForm.engines" :key="index" class="engine-item">
          <el-card shadow="never">
            <template #header>
              <div class="engine-header">
                <span>工程 {{ index + 1 }}</span>
                <el-button type="danger" link @click="removeEngine(index)">删除</el-button>
              </div>
            </template>

            <el-form-item label="工程ID">
              <el-input v-model="engine.id" placeholder="如：projectA-backend" />
            </el-form-item>
            <el-form-item label="工程名称">
              <el-input v-model="engine.name" placeholder="如：后端服务" />
            </el-form-item>
            <el-form-item label="类型">
              <el-select v-model="engine.type" style="width: 100%">
                <el-option label="后端" value="backend" />
                <el-option label="前端" value="frontend" />
                <el-option label="全栈" value="fullstack" />
              </el-select>
            </el-form-item>
            <el-form-item label="服务器路径">
              <el-input v-model="engine.server_path" placeholder="如：//server/projects/xxx" />
            </el-form-item>
            <el-form-item label="前后端分离">
              <el-switch v-model="engine.is_separated" />
            </el-form-item>
          </el-card>
        </div>

        <el-button type="primary" link @click="addEngine">
          <el-icon><Plus /></el-icon>
          添加工程
        </el-button>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveProject" :loading="saving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'

const projects = ref([])
const activeProjects = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const loading = ref(false)
const saving = ref(false)

const defaultEngine = {
  id: '',
  name: '',
  type: 'backend',
  server_path: '',
  is_separated: false
}

const projectForm = ref({
  id: '',
  name: '',
  description: '',
  engines: []
})

const loadProjects = async () => {
  loading.value = true
  try {
    const data = await api.getProjects()
    projects.value = data.projects || []
  } catch (error) {
    ElMessage.error('加载项目配置失败')
  } finally {
    loading.value = false
  }
}

const showAddDialog = () => {
  isEdit.value = false
  projectForm.value = {
    id: '',
    name: '',
    description: '',
    engines: [{ ...defaultEngine }]
  }
  dialogVisible.value = true
}

const editProject = (project) => {
  isEdit.value = true
  projectForm.value = JSON.parse(JSON.stringify(project))
  dialogVisible.value = true
}

const deleteProject = async (project) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除项目 "${project.name}" 吗？`,
      '确认删除',
      { type: 'warning' }
    )
    loading.value = true
    await api.deleteProject(project.id)
    ElMessage.success('删除成功')
    await loadProjects()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  } finally {
    loading.value = false
  }
}

const addEngine = () => {
  projectForm.value.engines.push({ ...defaultEngine })
}

const removeEngine = (index) => {
  projectForm.value.engines.splice(index, 1)
}

const saveProject = async () => {
  saving.value = true
  try {
    const projectData = {
      id: projectForm.value.id,
      name: projectForm.value.name,
      description: projectForm.value.description,
      engines: projectForm.value.engines.filter(e => e.id && e.name) // 过滤掉空工程
    }

    if (isEdit.value) {
      await api.updateProject(projectForm.value.id, projectData)
    } else {
      await api.addProject(projectData)
    }

    ElMessage.success(isEdit.value ? '修改成功' : '添加成功')
    dialogVisible.value = false
    await loadProjects()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadProjects()
})
</script>

<style scoped>
.project-config {
  padding: 20px;
}

.toolbar {
  margin-bottom: 20px;
}

.project-detail {
  padding: 10px;
}

.description {
  color: #606266;
  margin-bottom: 15px;
}

.project-actions {
  margin-top: 15px;
  display: flex;
  gap: 10px;
}

.engine-item {
  margin-bottom: 15px;
}

.engine-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
</style>
