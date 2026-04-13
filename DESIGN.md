# OpenCode 工单自动代码修改系统 - 设计文档

> 创建日期: 2026-04-10
> 最后更新: 2026-04-10

## 1. 项目概述

一个围绕**工单驱动的代码自动修改**的 Web 系统。用户从工单系统拉取工单，选择工程后，系统自动从知识库查询文档，组装成 OpenCode Prompt 执行代码修改。

### 核心功能
1. **拉取工单**：从工单系统接口获取用户工单列表
2. **工程管理**：维护项目与工程的对应关系，支持前后端分离
3. **双模式执行**：
   - 服务器模式：服务端调用 OpenCode 修改服务器代码
   - 本地模式：后端代理调用用户本地 OpenCode 修改本地代码（解决 CORS）
4. **Prompt 编辑**：弹框展示自动组装的 Prompt，用户可编辑

---

## 2. 目录结构

```
auto_modify/
├── backend/                        # Python FastAPI 后端
│   ├── config/                     # 配置文件目录
│   │   ├── projects.json          # 项目-工程映射配置
│   │   └── users/                 # 用户配置目录
│   │       ├── user1.json         # 用户1配置
│   │       └── user2.json         # 用户2配置
│   ├── src/
│   │   ├── main.py                # FastAPI 主入口
│   │   ├── config_manager.py      # 配置管理模块
│   │   ├── ticket_service.py      # 工单服务对接
│   │   ├── prompt_builder.py      # Prompt 组装
│   │   └── opencode_client.py     # OpenCode 客户端
│   ├── requirements.txt
│   └── README.md
├── frontend/                       # Vue 3 前端
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   └── src/
│       ├── main.js
│       ├── App.vue
│       ├── components/
│       │   ├── TicketList.vue     # 工单列表
│       │   ├── TicketCard.vue     # 单个工单卡片
│       │   ├── PromptModal.vue    # Prompt 编辑弹框
│       │   ├── ProjectConfig.vue  # 项目配置页面
│       │   └── UserSelector.vue   # 用户选择器
│       ├── views/
│       │   ├── Home.vue           # 主页面（工单列表）
│       │   └── Settings.vue       # 配置页面
│       ├── api/
│       │   └── index.js           # API 调用封装
│       └── utils/
│           └── opencode.js        # 本地 OpenCode 调用（如有需要）
├── DESIGN.md                       # 本设计文档
└── README.md                       # 项目说明
```

---

## 3. 配置文件格式

### 3.1 项目-工程配置 (backend/config/projects.json)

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
        },
        {
          "id": "projectA-frontend",
          "name": "前端应用",
          "type": "frontend",
          "server_path": "//server/projects/projectA/frontend",
          "is_separated": true,
          "parent_id": "projectA-backend"
        }
      ]
    }
  ]
}
```

**字段说明**:
- `engines`: 一个项目下的多个工程
- `type`: `backend` | `frontend` | `fullstack`
- `server_path`: 服务器上的工程路径（用于服务器模式）
- `is_separated`: 是否前后端分离
- `parent_id`: 如果是分离的前端，关联的后端工程 ID

### 3.2 用户配置 (backend/config/users/{username}.json)

```json
{
  "username": "user1",
  "display_name": "张三",
  "local_paths": {
    "projectA-backend": "D:/projects/projectA/backend",
    "projectA-frontend": "D:/projects/projectA/frontend"
  },
  "opencode_server": "http://127.0.0.1:8880",
  "default_mode": "local"
}
```

**字段说明**:
- `local_paths`: 每个工程在本地的路径，key 对应 projects.json 中的 engine id
- `opencode_server`: 本地 OpenCode 服务地址
- `default_mode`: 默认执行模式 `local` | `server`

---

## 4. 后端 API 设计 (FastAPI)

### 4.1 用户相关

```python
# GET /api/users
# 获取所有用户列表（用于下拉框选择）
Response: {
    "users": [
        {"username": "user1", "display_name": "张三"},
        {"username": "user2", "display_name": "李四"}
    ]
}

# GET /api/users/{username}/config
# 获取用户配置
Response: UserConfig

# PUT /api/users/{username}/config
# 更新用户配置（本地路径等）
Request: UserConfig
Response: {"success": true}
```

### 4.2 项目-工程相关

```python
# GET /api/projects
# 获取所有项目列表
Response: {
    "projects": [
        {
            "id": "projectA",
            "name": "项目A名称",
            "engines": [...]
        }
    ]
}

# GET /api/projects/{project_id}/engines
# 获取项目下的所有工程
Response: {
    "engines": [...]
}
```

### 4.3 工单相关

```python
# GET /api/tickets?user={username}
# 从工单系统拉取用户的工单列表
Response: {
    "tickets": [
        {
            "id": "TKT-001",
            "project_name": "项目A名称",
            "title": "需求标题",
            "content": "详细需求描述...",
            "assignee": "张三",
            "status": "待处理",
            "created_at": "2024-01-01"
        }
    ]
}
```

### 4.4 Prompt 构建

```python
# POST /api/build-prompt
# 根据工单和工程构建 Prompt（不执行）
Request: {
    "ticket_id": "TKT-001",
    "project_name": "项目A名称",
    "engine_id": "projectA-backend",
    "mode": "local" | "server"
}
Response: {
    "prompt": "完整的 OpenCode Prompt...",
    "engine_name": "后端服务",
    "work_directory": "D:/projects/projectA/backend" | "//server/projects/projectA/backend"
}
```

### 4.5 执行任务（服务器模式）

```python
# POST /api/execute-server
# 在服务器上执行代码修改
Request: {
    "prompt": "用户编辑后的 Prompt",
    "engine_id": "projectA-backend",
    "ticket_id": "TKT-001"
}
Response: {
    "success": true,
    "session_id": "ses_xxx",
    "web_url": "http://server:8880/.../session/ses_xxx"
}
```

### 4.6 执行任务（本地模式 - 代理）

```python
# POST /api/execute-local
# 代理调用用户本地 OpenCode（解决 CORS）
Request: {
    "prompt": "用户编辑后的 Prompt",
    "engine_id": "projectA-backend",
    "username": "user1"
}
Response: {
    "success": true,
    "session_id": "ses_xxx",
    "web_url": "http://127.0.0.1:8880/.../session/ses_xxx"
}
```

**执行流程**:
1. 根据 username 获取用户的 local_paths[engine_id]
2. 根据 username 获取用户的 opencode_server（默认 http://127.0.0.1:8880）
3. 后端直接调用用户的本地 OpenCode:
   - POST {opencode_server}/session?directory={local_path}
   - POST {opencode_server}/session/{id}/prompt_async
4. 返回 session_id 和 web_url

---

## 5. 前端设计 (Vue 3)

### 5.1 页面路由

```javascript
const routes = [
    { path: '/', component: Home },           // 主页面（工单列表）
    { path: '/settings', component: Settings } // 配置页面
]
```

### 5.2 主页面 (Home.vue)

**布局**:
```
┌─────────────────────────────────────────────────────────┐
│  OpenCode 工单助手                              [设置]  │
├─────────────────────────────────────────────────────────┤
│  当前用户: [张三 ▼]          [刷新工单]  [打开配置页面]   │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │ TKT-001  项目A - 新增用户管理功能                 │  │
│  │ 负责人: 张三  状态: 待处理                        │  │
│  │                                                  │  │
│  │ 需求内容摘要...                                   │  │
│  │                                                  │  │
│  │ 执行工程: [后端服务 ▼]                           │
│  │                                                  │  │
│  │ [在服务器修改]  [在本地修改]                     │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │ TKT-002  项目B - 修复登录Bug                      │  │
│  │ ...                                              │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**交互逻辑**:
1. 选择用户后，拉取该用户的工单列表
2. 每个工单卡片显示：
   - 工单基本信息（ID、项目、标题、内容摘要）
   - 工程选择下拉框（根据项目名称筛选出对应工程的工程列表）
   - 两个按钮：服务器修改 / 本地修改
3. 点击按钮弹出 PromptModal

### 5.3 Prompt 弹框 (PromptModal.vue)

```
┌─────────────────────────────────────────────────────────┐
│  确认执行任务                                [X]       │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  工单: TKT-001 - 新增用户管理功能                       │
│  工程: 项目A / 后端服务                                 │
│  模式: 本地执行 / 服务器执行                           │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │ Prompt (可编辑):                                  │  │
│  │                                                  │  │
│  │ 请帮我修改代码实现以下需求:                        │  │
│  │                                                  │  │
│  │ 项目: 项目A                                      │  │
│  │ 工程: 后端服务                                    │  │
│  │                                                  │  │
│  │ 需求: 新增用户管理功能                            │  │
│  │ 详细描述: ...                                    │  │
│  │                                                  │  │
│  │ 参考文档:                                        │  │
│  │ 1. 用户模块设计文档 ...                          │  │
│  │ 2. API 接口规范 ...                              │  │
│  │                                                  │  │
│  │ 请在 /src/modules/user/ 目录下实现:               │  │
│  │ 1. 用户增删改查接口                              │  │
│  │ 2. 用户权限验证逻辑                              │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│        [取消]  [确认执行]                              │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

**执行后结果展示**:

服务器模式:
```
✅ 任务已提交到服务器
Session ID: ses_xxx

[查看执行过程]  ← 点击打开 web_url
```

本地模式:
```
✅ 已发送到本地 OpenCode
Session ID: ses_xxx

[在 OpenCode 中查看]

⚠️ 如果未打开，请确认本地 OpenCode 已启动
   地址: http://127.0.0.1:8880

[重新发送]  ← 保留 Prompt，点击重新调用
```

### 5.4 配置页面 (Settings.vue)

**标签页设计**:
```
┌─────────────────────────────────────────────────────────┐
│  系统配置                                       [返回]  │
├─────────────────────────────────────────────────────────┤
│  [项目配置]  [用户配置]                                 │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  项目配置:                                              │
│  ┌──────────────────────────────────────────────────┐  │
│  │ 项目A                                             │  │
│  │   ├─ 后端服务  → //server/projects/projectA/backend│ │
│  │   └─ 前端应用  → //server/projects/projectA/frontend││
│  │                                                   │  │
│  │ 项目B                                             │  │
│  │   └─ 完整项目  → //server/projects/projectB        │ │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  [添加项目]  [编辑]  [删除]                             │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

---

## 6. 关键流程

### 6.1 服务器模式完整流程

```
用户点击"在服务器修改"
    ↓
前端: POST /api/build-prompt
    {ticket_id, project_name, engine_id, mode: "server"}
    ↓
后端:
  1. 根据 project_name 匹配 projects.json 中的项目
  2. 根据 engine_id 找到对应工程
  3. 获取 server_path
  4. 调用知识库接口查询相关文档
  5. 组装 Prompt
    ↓
前端: 展示 PromptModal，显示 Prompt（可编辑）
    ↓
用户点击"确认执行"
    ↓
前端: POST /api/execute-server
    {prompt, engine_id}
    ↓
后端:
  1. 获取 engine 的 server_path
  2. opencode_client.create_task(prompt, server_path)
  3. 返回 {session_id, web_url}
    ↓
前端: 显示结果，提供 web_url 链接
```

### 6.2 本地模式完整流程（代理方案）

```
用户点击"在本地修改"
    ↓
前端: POST /api/build-prompt
    {ticket_id, project_name, engine_id, mode: "local"}
    ↓
后端:
  1. 根据 engine_id 找到对应工程
  2. 根据当前用户，从 users/{username}.json 获取 local_paths[engine_id]
  3. 调用知识库接口查询相关文档
  4. 组装 Prompt
    ↓
前端: 展示 PromptModal，显示 Prompt（可编辑）
    ↓
用户点击"确认执行"
    ↓
前端: POST /api/execute-local
    {prompt, engine_id, username}
    ↓
后端代理:
  1. 获取用户的 local_paths[engine_id] 和 opencode_server
  2. 后端直接调用用户的本地 OpenCode:
     - POST {opencode_server}/session?directory={local_path}
     - POST {opencode_server}/session/{id}/prompt_async
  3. 生成 web_url
    ↓
后端: 返回 {session_id, web_url}
    ↓
前端: 显示结果，提供 web_url 链接
    ↓
如果调用失败:
  显示错误信息，保留 Prompt，显示 [重新发送] 按钮
```

---

## 7. 数据存储

使用本地 JSON 文件，无需数据库：

```
backend/config/
├── projects.json          # 项目-工程配置
└── users/
    ├── user1.json         # 用户1配置
    └── user2.json         # 用户2配置
```

后端启动时读取，修改时写入。

---

## 8. 开发计划

### Phase 1: 基础架构 (1-2 天)
- [ ] 创建 Vue 项目骨架
- [ ] 创建 FastAPI 后端项目结构
- [ ] 创建 config_manager.py 读写 JSON 配置

### Phase 2: 核心功能 (3-4 天)
- [ ] 实现用户选择器和工单列表
- [ ] 实现 PromptModal 弹框
- [ ] 实现服务器模式执行
- [ ] 实现本地模式执行（后端代理）

### Phase 3: 配置管理 (1-2 天)
- [ ] 实现项目配置页面
- [ ] 实现用户配置页面
- [ ] JSON 配置的增删改查

### Phase 4: 对接与测试 (2-3 天)
- [ ] 对接工单系统接口
- [ ] 对接知识库接口（参考现有 auto-code-modify）
- [ ] 集成测试

---

## 9. 注意事项

1. **本地模式代理**：通过后端代理调用用户本地 OpenCode，避免 CORS 问题
2. **路径格式**：Windows 路径 `D:/xxx` 和 UNC 路径 `//server/xxx` 都要支持
3. **错误处理**：本地 OpenCode 未启动时要友好提示，保留 Prompt 允许重试
4. **Prompt 编辑**：用户编辑后的 Prompt 需要保留，支持重新发送
5. **工程选择**：根据工单的项目名称自动筛选对应的工程列表
6. **知识库调用**：参考现有 `api/auto-code-modify` 接口实现

---

## 10. 参考

- 现有知识库接口: `http://localhost:8001/api/auto-code-modify`
- OpenCode API: `http://127.0.0.1:8880`
- Web UI 格式: `http://127.0.0.1:8880/{base64_dir}/session/{session_id}`
