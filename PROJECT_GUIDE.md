# OpenCode 工单自动代码修改系统 - 项目指南

> **下次开新窗口时，请直接阅读此文档（D:\temp\auto_modify\PROJECT_GUIDE.md），即可了解整个工程设计和当前进度。**

## 1. 项目概述

### 1.1 项目目标
一个围绕**工单驱动的代码自动修改**的 Web 系统，用户从工单系统拉取工单，选择工程后，系统自动查询知识库文档，组装成 OpenCode Prompt 执行代码修改。

### 1.2 核心功能
- **工单管理**：从工单系统拉取工单，展示任务列表
- **工程管理**：维护项目与工程的对应关系，支持前后端分离
- **双模式执行**：
  - **服务器模式**：服务端调用 OpenCode 修改服务器代码
  - **本地模式**：后端代理调用用户本地 OpenCode（解决 CORS）
- **Prompt 编辑**：自动组装 Prompt，支持用户编辑
- **知识库集成**：自动查询企业知识库，获取相关设计文档

### 1.3 用户场景
1. 用户（开发人员）进入系统，选择自己的账号
2. 系统自动拉取该用户的工单列表
3. 选择一个工单，选择要修改的工程
4. 点击"服务器修改"或"本地修改"
5. 系统查询知识库 → 组装 Prompt → 调用 OpenCode
6. 返回 Session ID 和 Web URL，用户可在浏览器查看执行过程

---

## 2. 技术架构

### 2.1 技术栈
| 层次 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Element Plus |
| 后端 | Python + FastAPI |
| 配置存储 | JSON 文件（无需数据库） |
| 外部依赖 | OpenCode HTTP API、知识库 API |

### 2.2 目录结构
```
auto_modify/
├── backend/                        # Python FastAPI 后端
│   ├── config/                     # 配置文件目录
│   │   ├── projects.json          # 项目-工程映射配置
│   │   └── users/                 # 用户配置目录
│   │       ├── user1.json         # 用户1配置（张三）
│   │       └── user2.json         # 用户2配置（李四）
│   ├── src/
│   │   ├── main.py                # FastAPI 主入口
│   │   ├── config_manager.py      # JSON 配置读写管理
│   │   ├── opencode_client.py     # OpenCode HTTP 客户端
│   │   ├── knowledge_service.py   # 知识库服务调用
│   │   └── prompt_builder.py      # Prompt 组装逻辑
│   ├── .env.example               # 环境变量示例
│   └── requirements.txt
├── frontend/                       # Vue 3 前端
│   ├── src/
│   │   ├── components/
│   │   │   ├── PromptModal.vue    # Prompt 编辑弹框
│   │   │   ├── ProjectConfig.vue  # 项目配置页面
│   │   │   └── UserConfig.vue     # 用户配置页面
│   │   ├── views/
│   │   │   ├── Home.vue           # 主页面（工单列表）
│   │   │   └── Settings.vue       # 设置页面
│   │   ├── api/index.js           # API 接口封装
│   │   ├── router/index.js        # Vue Router
│   │   ├── App.vue
│   │   └── main.js
│   ├── package.json
│   ├── vite.config.js
│   └── index.html
├── DESIGN.md                       # 详细设计文档
├── PROJECT_GUIDE.md                # 本文件（项目指南）
└── README.md                       # 项目说明
```

---

## 3. 核心流程

### 3.1 服务器模式流程
```
用户点击"在服务器修改"
    ↓
前端: POST /api/build-prompt
    {ticket_id, project_name, engine_id, mode: "server"}
    ↓
后端:
  1. 获取工程信息
  2. 调用知识库查询相关文档
  3. 组装 Prompt（包含参考文档）
    ↓
前端: 展示 PromptModal，用户可编辑 Prompt
    ↓
用户点击"确认执行"
    ↓
前端: POST /api/execute-server
    {prompt, engine_id, ticket_id}
    ↓
后端:
  1. 获取工程的 server_path
  2. 调用 OpenCodeClient.create_task(prompt, server_path)
  3. 返回 {session_id, web_url}
    ↓
前端: 显示结果，点击 web_url 打开浏览器查看
```

### 3.2 本地模式流程
```
用户点击"在本地修改"
    ↓
前端: POST /api/build-prompt
    {ticket_id, project_name, engine_id, mode: "local"}
    ↓
后端: 同上，组装 Prompt
    ↓
前端: 展示 PromptModal
    ↓
用户点击"确认执行"
    ↓
前端: POST /api/execute-local
    {prompt, engine_id, username}
    ↓
后端:
  1. 根据 username 获取用户配置
  2. 获取 local_paths[engine_id] 和 opencode_server
  3. 后端直接调用用户的本地 OpenCode
  4. 返回 {session_id, web_url}
    ↓
前端: 显示结果
```

---

## 4. 配置文件格式

### 4.1 项目配置 (backend/config/projects.json)
```json
{
  "projects": [
    {
      "id": "projectA",
      "name": "项目A名称",
      "description": "项目描述",
      "engines": [
        {
          "id": "projectA-backend",
          "name": "后端服务",
          "type": "backend",
          "server_path": "//server/projects/projectA/backend",
          "is_separated": false
        }
      ]
    }
  ]
}
```

### 4.2 用户配置 (backend/config/users/{username}.json)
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

---

## 5. 环境变量配置

创建 `backend/.env` 文件：

```bash
# 知识库配置（改成你自己的地址）
KNOWLEDGE_BASE_URL=http://your-knowledge-server:port
DATASET_CODES=your_dataset_code

# 服务器 OpenCode 地址（用于服务器模式）
SERVER_OPENCODE_URL=http://127.0.0.1:8880

# 服务端口号
PORT=8003
```

---

## 6. 开发进度

### ✅ 已完成

#### Phase 1: 基础架构 (100%)
- [x] 后端 FastAPI 项目结构
- [x] 前端 Vue 3 + Element Plus 项目
- [x] JSON 配置管理（ConfigManager）
- [x] OpenCode HTTP 客户端封装
- [x] API 接口封装（前端 api/index.js）

#### Phase 2: 核心功能 (90%)
- [x] 用户选择器和工单列表
- [x] Prompt 编辑弹框（PromptModal）
- [x] 项目配置管理（增删改查）
- [x] 用户配置管理（增删改查）
- [x] 服务器模式执行
- [x] 本地模式执行（后端代理）
- [x] 知识库服务集成（knowledge_service.py）
- [x] Prompt 组装（包含参考文档）

### 🚧 待完善

#### Phase 3: 对接与优化 (进行中)
- [ ] **对接真实工单系统**：当前使用 mock_tickets.json，需替换为真实 API
- [ ] **对接真实知识库**：当前配置了示例地址，需改为真实地址
- [ ] **LLM 智能筛选文档**：可选，使用 LLM 判断文档匹配度
- [ ] **任务状态轮询**：执行后可轮询查询任务完成状态
- [ ] **执行历史记录**：记录每次执行的历史

#### Phase 4: 扩展功能 (可选)
- [ ] 用户登录认证
- [ ] 权限管理
- [ ] 日志记录
- [ ] 统计报表

---

## 7. 关键 API 接口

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

### 前端页面 (http://127.0.0.1:5173)

| 路由 | 说明 |
|------|------|
| / | 主页面（工单列表） |
| /settings | 设置页面（项目配置、用户配置） |

---

## 8. 启动方式

### 后端启动
```bash
cd D:/temp/auto_modify/backend
pip install -r requirements.txt
python src/main.py
# 服务运行在 http://127.0.0.1:8003
```

### 前端启动
```bash
cd D:/temp/auto_modify/frontend
npm install
npm run dev
# 服务运行在 http://127.0.0.1:5173
```

---

## 9. 注意事项

### 9.1 知识库配置
- 当前知识库地址默认是 `http://192.10.111.61:8082`，这是示例地址
- 如需使用，请在 `backend/.env` 中配置真实的 `KNOWLEDGE_BASE_URL`
- 不配置知识库也能用，只是 Prompt 中不会有参考文档部分

### 9.2 OpenCode 服务
- **服务器模式**：需要服务器上运行 OpenCode，配置 `SERVER_OPENCODE_URL`
- **本地模式**：用户需要自己电脑上运行 `opencode web`，默认端口 8880

### 9.3 CORS 问题
- 本地模式通过后端代理解决 CORS，前端 → 后端 → 用户本地 OpenCode
- 如果用户本地 OpenCode 没启动，会返回错误提示

### 9.4 数据存储
- 所有配置都存储在 JSON 文件中，没有数据库
- 文件位置：`backend/config/projects.json` 和 `backend/config/users/*.json`

### 9.5 工单系统
- 当前使用 mock 数据，真实工单系统对接需要修改 `config_manager.py` 中的 `get_tickets_by_user` 方法

---

## 10. 常见问题

### Q: 为什么点击"服务器修改"/"本地修改"后没有调用知识库？
A: 检查 `backend/.env` 中的 `KNOWLEDGE_BASE_URL` 是否配置正确。如果没配置或配置错误，会跳过知识库查询，直接生成简单 Prompt。

### Q: 项目配置保存后界面不更新？
A: 已修复。现在添加/编辑/删除项目后会自动刷新列表。

### Q: 如何添加更多用户？
A: 进入"设置" → "用户配置" → "添加用户"，填写用户名、显示名称、本地工程路径等信息。

### Q: 如何配置一个项目的多个工程（前后端分离）？
A: 在项目配置中，添加多个工程，前端的工程设置 `is_separated: true` 和 `parent_id` 指向后端工程。

---

## 11. 下一步开发建议

1. **优先对接工单系统**：替换 `config_manager.py` 中的 `get_tickets_by_user` 方法，调用真实工单 API
2. **配置知识库地址**：在 `backend/.env` 中配置正确的 `KNOWLEDGE_BASE_URL` 和 `DATASET_CODES`
3. **测试完整流程**：从前端选择工单 → 选择工程 → 点击执行 → 查看 OpenCode 执行结果
4. **添加错误处理**：完善各接口的错误处理和用户提示

---

## 12. 参考文档

- **详细设计文档**：`DESIGN.md`
- **项目说明**：`README.md`
- **开发计划**：`PLAN.md`

---

**最后更新：2026-04-10**

**状态**：Phase 1 & 2 基本完成，Phase 3 待对接真实系统
