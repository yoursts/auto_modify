# 开发计划

## 项目：OpenCode 工单自动代码修改系统

### 目录
- `D:\temp\auto_modify\`
  - `backend/` - Python FastAPI 后端
  - `frontend/` - Vue 3 前端
  - `DESIGN.md` - 设计文档
  - `README.md` - 项目说明
  - `PLAN.md` - 本开发计划

---

## Phase 1: 基础架构 (1-2 天)

### 后端
- [ ] 创建 `backend/` 目录结构
- [ ] 创建 `requirements.txt` (fastapi, uvicorn, httpx, pydantic)
- [ ] 创建 `src/main.py` FastAPI 主入口
- [ ] 创建 `src/config_manager.py` JSON 配置读写
- [ ] 创建默认配置 `config/projects.json` 和 `config/users/user1.json`
- [ ] 实现 `/api/users` 和 `/api/projects` 接口

### 前端
- [ ] 使用 Vite 创建 Vue 3 项目 `frontend/`
- [ ] 安装 Element Plus 或 Ant Design Vue
- [ ] 配置 Vue Router
- [ ] 创建基础布局组件
- [ ] 创建 `api/index.js` 封装后端调用

---

## Phase 2: 核心功能 (3-4 天)

### 后端
- [ ] 实现 `/api/tickets` 拉取工单列表（先用 mock 数据）
- [ ] 实现 `/api/build-prompt` 构建 Prompt
- [ ] 实现 `/api/execute-server` 服务器模式执行
- [ ] 实现 `/api/execute-local` 本地模式代理执行
- [ ] 复制并适配 `opencode_client.py`
- [ ] 创建 `prompt_builder.py` 组装 Prompt
- [ ] 创建 `ticket_service.py` 工单服务对接

### 前端
- [ ] 创建 `UserSelector.vue` 用户选择器
- [ ] 创建 `TicketList.vue` 工单列表
- [ ] 创建 `TicketCard.vue` 工单卡片（含工程选择下拉框）
- [ ] 创建 `PromptModal.vue` Prompt 编辑弹框
- [ ] 实现主页面 Home.vue 布局和交互
- [ ] 实现服务器模式调用流程
- [ ] 实现本地模式调用流程

---

## Phase 3: 配置管理 (1-2 天)

### 后端
- [ ] 实现 `/api/users/{username}/config` 更新接口
- [ ] 实现项目配置的增删改查接口

### 前端
- [ ] 创建 `Settings.vue` 配置页面
- [ ] 创建 `ProjectConfig.vue` 项目配置组件
- [ ] 实现项目列表展示
- [ ] 实现添加/编辑/删除项目
- [ ] 实现用户配置编辑

---

## Phase 4: 对接与测试 (2-3 天)

### 对接工单系统
- [ ] 替换 mock 数据，对接真实工单系统接口
- [ ] 测试工单拉取功能

### 对接知识库
- [ ] 参考现有 `api/auto-code-modify` 实现知识库调用
- [ ] 测试 Prompt 构建

### 集成测试
- [ ] 测试服务器模式完整流程
- [ ] 测试本地模式完整流程
- [ ] 测试配置管理功能
- [ ] 处理边界情况和错误

---

## 关键文件清单

### 后端
| 文件 | 说明 |
|------|------|
| `src/main.py` | FastAPI 主入口，路由定义 |
| `src/config_manager.py` | JSON 配置读写管理 |
| `src/opencode_client.py` | OpenCode HTTP 客户端 |
| `src/prompt_builder.py` | Prompt 组装逻辑 |
| `src/ticket_service.py` | 工单系统对接 |

### 前端
| 文件 | 说明 |
|------|------|
| `src/views/Home.vue` | 主页面（工单列表） |
| `src/views/Settings.vue` | 配置页面 |
| `src/components/TicketCard.vue` | 工单卡片组件 |
| `src/components/PromptModal.vue` | Prompt 弹框 |
| `src/api/index.js` | API 封装 |

---

## 注意事项

1. **本地模式代理**：通过后端 `/api/execute-local` 代理调用用户本地 OpenCode，避免前端 CORS 问题
2. **路径处理**：支持 Windows 路径 (`D:/xxx`) 和 UNC 路径 (`//server/xxx`)
3. **Prompt 保留**：本地模式失败时要保留 Prompt，允许用户重试
4. **知识库调用**：参考 `http://localhost:8001/api/auto-code-modify` 实现
