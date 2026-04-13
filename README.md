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

## 开发计划

- Phase 1: 基础架构
- Phase 2: 核心功能
- Phase 3: 配置管理
- Phase 4: 对接测试
