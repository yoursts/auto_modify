# 项目总结报告

## 项目概况

OpenCode 工单自动代码修改系统是一个围绕工单驱动的代码自动修改 Web 系统，支持服务器模式和本地模式双模式执行。

## 核心功能

### 1. 工单管理
- 从工单系统拉取工单，展示任务列表
- 支持工单状态显示，包括 OpenCode 执行状态和进度条
- 后端每 5 分钟自动轮询 OpenCode 状态
- 前端每 5 分钟自动刷新显示

### 2. 工程管理
- 支持一个项目对应多个工程（前后端分离）
- 工程服务管理功能：
  - 一键启动工程服务
  - 一键停止工程服务
  - 一键推送分支到远程
  - 端口自动分配
  - 健康检查
  - 服务自动停止（1 小时后）

### 3. 双模式执行
- **服务器模式**：服务端调用 OpenCode 修改服务器代码
- **本地模式**：后端代理调用用户本地 OpenCode（解决 CORS）

### 4. Prompt 编辑
- 自动组装 Prompt，支持用户编辑
- 集成知识库查询，自动获取相关设计文档

### 5. 配置管理
- Web 界面维护项目和用户配置
- 项目配置：工程信息、启动命令、端口配置等
- 用户配置：本地工程路径、OpenCode 服务地址等

### 6. 第三方集成
- 提供独立嵌入页面，支持 iframe 和弹框集成

## 技术栈

- **后端**：Python + FastAPI
- **前端**：Vue 3 + Vite + Element Plus
- **配置存储**：JSON 文件（无需数据库）
- **外部依赖**：OpenCode HTTP API、知识库 API

## 项目结构

```
auto_modify/
├── backend/                        # Python FastAPI 后端
│   ├── config/                     # 配置文件目录
│   │   ├── projects.json          # 项目-工程映射配置
│   │   ├── mock_tickets.json      # 模拟工单数据
│   │   └── users/                 # 用户配置目录
│   │       ├── user1.json         # 用户1配置
│   │       └── user2.json         # 用户2配置
│   ├── src/
│   │   ├── main.py                # FastAPI 主入口
│   │   ├── config_manager.py      # 配置管理模块
│   │   ├── knowledge_service.py   # 知识库服务调用
│   │   ├── opencode_client.py     # OpenCode HTTP 客户端
│   │   ├── prompt_builder.py      # Prompt 组装逻辑
│   │   ├── service_manager.py     # 服务管理模块
│   │   ├── git_helper.py          # Git 操作模块
│   │   └── wims_client.py         # WIMS 工单系统客户端
│   ├── .env                       # 环境变量配置
│   ├── requirements.txt           # Python 依赖
│   └── ticket_sessions.json       # 工单 Session 映射
├── frontend/                       # Vue 3 前端
│   ├── src/
│   │   ├── components/            # 组件目录
│   │   │   ├── OpenCodeDialog.vue    # OpenCode 执行对话框
│   │   │   ├── ProjectConfig.vue      # 项目配置组件
│   │   │   ├── PromptModal.vue        # Prompt 编辑弹框
│   │   │   └── UserConfig.vue         # 用户配置组件
│   │   ├── views/
│   │   │   ├── Home.vue           # 主页面（工单列表）
│   │   │   ├── OpenCodeEmbed.vue   # 嵌入页面
│   │   │   └── Settings.vue       # 设置页面
│   │   ├── api/index.js           # API 接口封装
│   │   ├── router/index.js        # Vue Router
│   │   ├── App.vue
│   │   ├── main.js
│   │   └── opencode-embed-sdk.js  # 嵌入 SDK
│   ├── package.json               # npm 依赖
│   ├── vite.config.js             # Vite 配置
│   └── index.html                 # 前端入口
├── EMBED_USAGE.md                 # 嵌入页面使用说明
├── README.md                       # 项目说明
└── redmi.md                       # 项目总结报告
```

## 关键 API 接口

### 后端 API (http://127.0.0.1:8003)

| 接口 | 方法 | 说明 |
|------|------|------|
| /api/health | GET | 健康检查 |
| /api/users | GET | 获取用户列表 |
| /api/users/{username}/config | GET/PUT | 获取/更新用户配置 |
| /api/users/{username} | DELETE | 删除用户 |
| /api/projects | GET/POST | 获取/添加项目 |
| /api/projects/{id} | PUT/DELETE | 更新/删除项目 |
| /api/tickets?user={username} | GET | 获取用户工单列表 |
| /api/build-prompt | POST | 构建 Prompt（自动查询知识库） |
| /api/execute-server | POST | 服务器模式执行 |
| /api/execute-local | POST | 本地模式执行 |
| /api/ticket-session | POST | 保存工单 Session 映射 |
| /api/ticket-session/{ticket_id} | GET | 获取工单 Session 信息 |
| /api/tickets/{ticket_id}/start-service | POST | 启动工程服务 |
| /api/tickets/{ticket_id}/stop-service | POST | 停止工程服务 |
| /api/tickets/{ticket_id}/push-branch | POST | 推送分支到远程 |

### 前端页面 (http://127.0.0.1:5173)

| 路由 | 说明 |
|------|------|
| / | 主页面（工单列表） |
| /settings | 设置页面（项目配置、用户配置） |
| /embed | 嵌入页面（用于第三方集成） |

## 配置说明

### 1. 环境变量配置 (backend/.env)

```bash
# 知识库配置
KNOWLEDGE_BASE_URL=http://your-knowledge-server:port
DATASET_CODES=your_dataset_code

# 服务器 OpenCode 地址
SERVER_OPENCODE_URL=http://127.0.0.1:8880

# 服务端口号
PORT=8003
```

### 2. 项目配置 (backend/config/projects.json)

```json
{
  "projects": [
    {
      "id": "projectA",
      "name": "项目A名称",
      "engines": [
        {
          "id": "projectA-backend",
          "name": "后端服务",
          "type": "backend",
          "server_path": "//server/projects/projectA/backend",
          "start_command": "mvn spring-boot:run",
          "default_port": 8080,
          "port_range": [8080, 9000],
          "health_check": {
            "enabled": true,
            "path": "/actuator/health",
            "timeout": 60
          },
          "service_timeout": 3600
        }
      ]
    }
  ]
}
```

### 3. 用户配置 (backend/config/users/{username}.json)

```json
{
  "username": "user1",
  "display_name": "张三",
  "local_paths": {
    "projectA-backend": "D:/projects/projectA/backend"
  },
  "opencode_server": "http://127.0.0.1:8880",
  "default_mode": "local"
}
```

## 启动方式

### 后端启动

```bash
cd backend
pip install -r requirements.txt
python src/main.py
# 服务运行在 http://127.0.0.1:8003
```

### 前端启动

```bash
cd frontend
npm install
npm run dev
# 服务运行在 http://127.0.0.1:5173
```

## 注意事项

1. **知识库配置**：需要在 `backend/.env` 中配置真实的 `KNOWLEDGE_BASE_URL`，否则会跳过知识库查询

2. **OpenCode 服务**：
   - **服务器模式**：需要服务器上运行 OpenCode，配置 `SERVER_OPENCODE_URL`
   - **本地模式**：用户需要自己电脑上运行 `opencode web`，默认端口 8880

3. **CORS 问题**：本地模式通过后端代理解决 CORS，前端 → 后端 → 用户本地 OpenCode

4. **数据存储**：所有配置都存储在 JSON 文件中，没有数据库

5. **工单系统**：当前使用 mock 数据，真实工单系统对接需要修改 `config_manager.py` 中的 `get_tickets_by_user` 方法

6. **服务管理**：启动服务功能需要配置正确的启动命令和端口信息

## 项目优势

1. **双模式执行**：支持服务器模式和本地模式，满足不同场景需求

2. **智能 Prompt 组装**：自动查询知识库，获取相关设计文档，生成高质量 Prompt

3. **服务管理**：集成工程服务的启动、停止和分支推送功能，提高开发效率

4. **实时状态追踪**：自动轮询 OpenCode 状态，实时显示执行进度

5. **第三方集成**：提供嵌入页面，支持 iframe 和弹框集成，方便与其他系统对接

6. **配置管理**：Web 界面维护项目和用户配置，操作简单直观

7. **无数据库设计**：使用 JSON 文件存储配置，部署简单，无需额外数据库

## 后续优化方向

1. **真实工单系统对接**：替换 mock 数据，调用真实工单 API

2. **知识库智能筛选**：使用 LLM 智能判断文档匹配度，提高 Prompt 质量

3. **用户认证系统**：添加用户登录认证和权限管理

4. **执行历史记录**：记录每次执行的历史，支持查看和管理

5. **代码审查功能**：集成代码审查工具，自动检查修改后的代码质量

6. **多语言支持**：添加多语言界面，支持国际化

7. **移动端适配**：优化前端界面，支持移动端访问

## 总结

OpenCode 工单自动代码修改系统是一个功能完整、架构清晰的 Web 应用，通过工单驱动的方式，结合 OpenCode 的代码修改能力，大大提高了开发效率。系统支持双模式执行、智能 Prompt 组装、服务管理等核心功能，同时提供了友好的 Web 界面和第三方集成能力。

项目采用了现代化的技术栈，后端使用 Python + FastAPI，前端使用 Vue 3 + Vite，配置存储使用 JSON 文件，部署简单，易于维护。系统设计考虑了实际开发场景的需求，提供了实用的功能和良好的用户体验。

通过本项目，开发人员可以更加高效地处理工单需求，减少手动代码修改的工作量，提高代码质量和开发效率。