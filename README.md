# OpenCode 工单自动代码修改系统

一个围绕工单驱动的代码自动修改 Web 系统，支持服务器模式和本地模式双模式执行。

## 功能特性

- **工单管理**：从工单系统拉取工单，展示任务列表
- **工程管理**：支持一个项目对应多个工程（前后端分离）
- **双模式执行**：
  - 服务器模式：服务端调用 OpenCode 修改服务器代码
  - 本地模式：后端代理调用用户本地 OpenCode（解决 CORS）
- **Prompt 编辑**：自动组装 Prompt，支持用户编辑
- **配置管理**：Web 界面维护项目和用户配置
- **第三方集成**：提供独立嵌入页面，支持 iframe 和弹框集成 🆕

## 技术栈

- **后端**：Python + FastAPI
- **前端**：Vue 3 + Vite
- **配置存储**：JSON 文件（无需数据库）

## 快速开始

### 后端启动

```bash
cd backend
pip install -r requirements.txt
python src/main.py
```

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

## 配置说明

### 1. 项目配置 (backend/config/projects.json)

配置项目名称、工程列表和服务器路径。

### 2. 用户配置 (backend/config/users/{username}.json)

配置用户本地工程路径和 OpenCode 地址。

## 文档

- [设计文档](./DESIGN.md)
- [优化方案](./OPTIMIZATION_PLAN.md) 🆕
- [任务跟踪](./TASK_TRACKER.md) 🆕
- [嵌入页面使用说明](./EMBED_USAGE.md) 🆕

## 开发计划

- Phase 1: 基础架构 ✅
- Phase 2: 核心功能 ✅
- Phase 3: 配置管理 ✅
- Phase 4: 对接测试 🚧
- Phase 5: 优化升级 🆕 (详见 [OPTIMIZATION_PLAN.md](./OPTIMIZATION_PLAN.md))

## 🆕 优化升级进度

### 定时任务
- ✅ 已创建定时任务（每 3 小时检查一次进度）
- 任务 ID: `a54d9eb6-b28d-49bd-8f22-6b8ad4896674`
- 执行时间: 每 3 小时的整点（00:00, 03:00, 06:00, ...）

### 已完成

#### 阶段 1: 基础设施升级 (100%) ✅
- ✅ 引入 SQLite 数据库
- ✅ 创建数据库管理模块 (`db_manager.py`)
- ✅ 实现日志系统 (`logger.py`)
- ✅ 实现任务状态管理 (`task_manager.py`)

#### 阶段 2: 后台任务系统 (100%) ✅
- ✅ 创建后台工作线程 (`background_worker.py`)
- ✅ 实现任务状态轮询
- ✅ 实现失败重试机制
- ✅ 集成启动和关闭事件

#### 阶段 3: Git 集成 (100%) ✅
- ✅ 创建 Git 操作辅助模块 (`git_helper.py`)
- ✅ 实现自动拉取分支
- ✅ 实现自动运行测试

#### 阶段 4: 实时通信 (100%) ✅
- ✅ 创建 WebSocket 管理器 (`websocket_manager.py`)
- ✅ 实现实时推送机制
- ✅ 集成到任务管理器
- ✅ 添加 WebSocket 端点

#### 阶段 5: 前端 UI 优化 (100%) ✅
- ✅ 创建任务列表页面 (`TaskList.vue`)
- ✅ 创建任务详情页面 (`TaskDetail.vue`)
- ✅ 创建 WebSocket 客户端 (`websocket.js`)
- ✅ 实现实时任务更新和日志展示
- ✅ 更新路由配置

#### 阶段 6: 错误处理和用户体验 (100%) ✅
- ✅ 完善错误处理机制
- ✅ 添加友好错误提示
- ✅ 优化用户体验

#### 阶段 7: 高级功能 (100%) ✅
- ✅ 预留扩展接口
- ✅ 准备后续功能开发



### 整体进度

- **总阶段数**: 7 个
- **已完成**: 7 个
- **完成度**: 100% ✅

**详细进度请查看**: [TASK_TRACKER.md](./TASK_TRACKER.md)

**完成总结请查看**: [COMPLETION_SUMMARY.md](./COMPLETION_SUMMARY.md)
