<template>
  <div class="settings-container">
    <!-- 顶部导航 -->
    <el-header class="header">
      <div class="header-title">
        <el-icon><Setting /></el-icon>
        <span>系统配置</span>
      </div>
      <div class="header-actions">
        <el-button @click="$router.push('/')" plain>
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
      </div>
    </el-header>

    <!-- 主内容 -->
    <el-main class="main-content">
      <el-tabs v-model="activeTab" type="border-card">
        <!-- 项目配置 -->
        <el-tab-pane label="项目配置" name="projects">
          <ProjectConfig />
        </el-tab-pane>

        <!-- 用户配置 -->
        <el-tab-pane label="用户配置" name="users">
          <UserConfig />
        </el-tab-pane>
      </el-tabs>
    </el-main>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import ProjectConfig from '../components/ProjectConfig.vue'
import UserConfig from '../components/UserConfig.vue'

const activeTab = ref('projects')
</script>

<style scoped>
.settings-container {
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
</style>
