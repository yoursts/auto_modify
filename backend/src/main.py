"""
OpenCode 工单自动代码修改系统 - FastAPI 后端
"""

import os
import sys
import time
import requests
from dotenv import load_dotenv
import asyncio

# 加载环境变量
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)
    print(f"[配置] 已加载环境变量: {env_path}")
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from fastapi import Body

# 添加 src 目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_manager import config_manager
from opencode_client import OpenCodeClient
from wims_client import WIMSClient
from knowledge_service import search_knowledge_base_with_menu_extraction, build_dataset_codes
from prompt_builder import build_prompt, build_simple_prompt

app = FastAPI(
    title="OpenCode 工单自动代码修改系统",
    description="工单驱动的代码自动修改 API",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境需要限制域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== Pydantic 模型 ====================

class UserConfig(BaseModel):
    username: str
    display_name: str
    local_paths: Dict[str, str]
    opencode_server: str = "http://127.0.0.1:8880"
    default_mode: str = "local"


class BuildPromptRequest(BaseModel):
    ticket_id: str
    project_name: str
    engine_id: str
    mode: str  # "local" 或 "server"
    title: Optional[str] = None  # 工单标题
    content: Optional[str] = None  # 需求内容


class ExecutionResult(BaseModel):
    session_id: str
    web_url: str
    mode: str
    executed_at: str


class ExecuteRequest(BaseModel):
    prompt: str
    project_name: str
    engine_id: str
    username: Optional[str] = None
    ticket_id: Optional[str] = None
    model: Optional[Dict[str, str]] = None
    mode: Optional[str] = "server"


class ExecuteResponse(BaseModel):
    success: bool
    session_id: str
    web_url: str
    message: Optional[str] = None


class EngineConfig(BaseModel):
    id: str
    name: str
    type: str = "backend"
    server_path: str
    is_separated: bool = False
    parent_id: Optional[str] = None


class ProjectConfig(BaseModel):
    id: str
    name: str
    description: str = ""
    engines: List[EngineConfig] = []


class SaveTicketSessionRequest(BaseModel):
    ticket_id: str
    session_id: str
    web_url: str
    mode: str  # 'server' 或 'local'
    engine_id: Optional[str] = None
    model: Optional[str] = None


class TicketSessionResponse(BaseModel):
    ticket_id: str
    session_id: Optional[str] = None
    web_url: Optional[str] = None
    mode: Optional[str] = None  # 'server' 或 'local'
    engine_id: Optional[str] = None
    model: Optional[str] = None
    exists: bool


# ==================== 用户相关接口 ====================

@app.get("/api/users")
async def get_users():
    """获取所有用户列表"""
    users = config_manager.list_users()
    return {"users": users}


@app.get("/api/users/{username}/config")
async def get_user_config(username: str):
    """获取用户配置"""
    user = config_manager.load_user(username)
    if not user:
        raise HTTPException(status_code=404, detail=f"用户 {username} 不存在")
    return user


@app.put("/api/users/{username}/config")
async def update_user_config(username: str, config: UserConfig):
    """更新用户配置"""
    config_data = config.dict()
    config_manager.save_user(username, config_data)
    return {"success": True}


@app.delete("/api/users/{username}")
async def delete_user(username: str):
    """删除用户"""
    import os
    user_file = config_manager._get_user_file(username)
    if user_file.exists():
        os.remove(user_file)
        return {"success": True}
    raise HTTPException(status_code=404, detail=f"用户 {username} 不存在")


# ==================== 项目相关接口 ====================

@app.get("/api/projects")
async def get_projects():
    """获取所有项目列表"""
    data = config_manager.load_projects()
    return data


@app.get("/api/projects/{project_id}/engines")
async def get_project_engines(project_id: str):
    """获取项目下的所有工程"""
    project = config_manager.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    return {"engines": project.get("engines", [])}


@app.post("/api/projects")
async def add_project(request: ProjectConfig):
    """添加新项目"""
    project_data = request.dict()
    success = config_manager.add_project(project_data)
    if not success:
        raise HTTPException(status_code=400, detail="项目ID已存在")
    return {"success": True, "message": "添加成功"}


@app.put("/api/projects/{project_id}")
async def update_project(project_id: str, request: ProjectConfig):
    """更新项目"""
    project_data = request.dict()
    project_data["id"] = project_id
    success = config_manager.update_project(project_id, project_data)
    if not success:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    return {"success": True, "message": "更新成功"}


@app.delete("/api/projects/{project_id}")
async def delete_project(project_id: str):
    """删除项目"""
    success = config_manager.delete_project(project_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"项目 {project_id} 不存在")
    return {"success": True, "message": "删除成功"}


# ==================== 工单相关接口 ====================

@app.get("/api/tickets")
async def get_tickets(user: str):
    """获取用户的工单列表"""
    tickets = config_manager.get_tickets_by_user(user)
    return {"tickets": tickets}


@app.get("/api/tickets/{ticket_id}")
async def get_ticket(ticket_id: str):
    """获取工单详情"""
    mock_tickets = config_manager.load_mock_tickets()
    for t in mock_tickets.get("tickets", []):
        if t.get("id") == ticket_id or t.get("ticket_id") == ticket_id:
            return t
    raise HTTPException(status_code=404, detail=f"工单 {ticket_id} 不存在")


# ==================== 执行结果接口 ====================

@app.get("/api/tickets/{ticket_id}/execution-results")
async def get_execution_results(ticket_id: str):
    """获取工单的执行结果列表"""
    results = config_manager.get_execution_results(ticket_id)
    return {"execution_results": results}


@app.post("/api/tickets/{ticket_id}/execution-results")
async def add_execution_result(ticket_id: str, result: ExecutionResult):
    """添加执行结果到工单"""
    success = config_manager.add_execution_result(ticket_id, result.model_dump())
    if success:
        return {"success": True, "message": "执行结果已保存"}
    raise HTTPException(status_code=404, detail=f"工单 {ticket_id} 不存在")


@app.put("/api/tickets/{ticket_id}/execution-results/{session_id}")
async def update_execution_result(ticket_id: str, session_id: str, updates: dict):
    """更新执行结果"""
    success = config_manager.update_execution_result(ticket_id, session_id, updates)
    if success:
        return {"success": True, "message": "执行结果已更新"}
    raise HTTPException(status_code=404, detail=f"执行结果不存在")


# ==================== 任务状态查询 ====================

@app.get("/api/task-status/{session_id}")
async def get_task_status(session_id: str, mode: str = 'server'):
    """查询任务状态
    
    Args:
        session_id: Session ID
        mode: 执行模式，'server' 或 'local'
    """
    # 根据模式选择不同的 OpenCode URL
    if mode == 'local':
        # 本地模式：从请求头获取用户的 OpenCode URL
        # 这里需要从用户配置中获取，暂时使用默认值
        # TODO: 从用户配置中获取用户的 OpenCode URL
        opencode_url = "http://127.0.0.1:8880"
    else:
        opencode_url = SERVER_OPENCODE_URL
    
    client = OpenCodeClient(opencode_url)
    try:
        status = client.get_task_status(session_id)
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询任务状态失败: {str(e)}")


@app.get("/api/session-response/{session_id}")
async def get_session_response(session_id: str):
    """获取 Session 的完整回复内容"""
    client = OpenCodeClient(SERVER_OPENCODE_URL)
    try:
        response = client.get_latest_response(session_id)
        if response is None:
            return {"response": None, "message": "暂无回复"}
        return {"response": response}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取回复内容失败: {str(e)}")


@app.post("/api/session/{session_id}/append")
async def send_append_message(session_id: str, request: dict = Body(...)):
    """发送附加消息到已有 Session"""
    message = request.get('message', '')
    mode = request.get('mode', 'server')
    if not message:
        raise HTTPException(status_code=400, detail="消息不能为空")

    opencode_server = SERVER_OPENCODE_URL if mode == "server" else LOCAL_OPENCODE_URL
    client = OpenCodeClient(opencode_server)
    try:
        client.send_prompt_async(session_id, message)
        return {"success": True, "message": "附加消息已发送"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"发送附加消息失败: {str(e)}")


# ==================== WIMS 任务接口 ====================

@app.get("/api/wims/task/{task_id}")
async def get_wims_task(task_id: str):
    """
    根据 taskId 获取 WIMS 任务详情

    Args:
        task_id: WIMS 任务 ID

    Returns:
        WIMS 任务详细信息
    """
    try:
        client = WIMSClient()
        result = client.get_task_by_id(task_id)
        return result
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except requests.exceptions.HTTPError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取 WIMS 任务失败: {str(e)}")


@app.get("/api/wims/project/{project_id}")
async def get_wims_project(project_id: str):
    """
    根据 projectId 获取 WIMS 项目的源代码仓库列表

    Args:
        project_id: WIMS 项目 ID

    Returns:
        WIMS 项目的源代码仓库列表（只包含 srcs 字段）
    """
    try:
        client = WIMSClient()
        result = client.get_project_by_id(project_id)
        return result
    except ConnectionError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except requests.exceptions.HTTPError as e:
        raise HTTPException(status_code=e.response.status_code, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取 WIMS 项目失败: {str(e)}")


# ==================== 工单 Session 管理 ====================

TICKET_SESSIONS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "ticket_sessions.json")


def load_ticket_sessions() -> Dict[str, Dict[str, str]]:
    """加载工单sessionID映射"""
    if not os.path.exists(TICKET_SESSIONS_FILE):
        return {}
    try:
        import json
        with open(TICKET_SESSIONS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"加载工单session文件失败: {e}")
        return {}


def save_ticket_sessions(sessions: Dict[str, Dict[str, str]]):
    """保存工单sessionID映射"""
    try:
        import json
        with open(TICKET_SESSIONS_FILE, 'w', encoding='utf-8') as f:
            json.dump(sessions, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"保存工单session文件失败: {e}")
        raise HTTPException(status_code=500, detail=f"保存工单session失败: {str(e)}")


@app.post("/api/ticket-session")
async def save_ticket_session(request: SaveTicketSessionRequest):
    """
    保存工单ID与sessionID的映射关系

    Args:
        request: 包含 ticket_id, session_id, web_url, mode, engine_id 和 model

    Returns:
        操作结果
    """
    try:
        sessions = load_ticket_sessions()
        sessions[request.ticket_id] = {
            "session_id": request.session_id,
            "web_url": request.web_url,
            "mode": request.mode,
            "engine_id": request.engine_id,
            "model": request.model
        }
        save_ticket_sessions(sessions)
        return {"success": True, "message": "保存成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存失败: {str(e)}")


@app.get("/api/ticket-session/{ticket_id}")
async def get_ticket_session(ticket_id: str):
    """
    根据工单ID查询sessionID

    Args:
        ticket_id: 工单ID

    Returns:
        包含 session_id, web_url, mode, engine_id, model 和 exists 的响应
    """
    try:
        sessions = load_ticket_sessions()
        session_data = sessions.get(ticket_id)
        if session_data and isinstance(session_data, dict):
            return {
                "ticket_id": ticket_id,
                "session_id": session_data.get("session_id"),
                "web_url": session_data.get("web_url"),
                "mode": session_data.get("mode"),
                "engine_id": session_data.get("engine_id"),
                "model": session_data.get("model"),
                "exists": True
            }
        else:
            return {
                "ticket_id": ticket_id,
                "session_id": None,
                "web_url": None,
                "mode": None,
                "engine_id": None,
                "model": None,
                "exists": False
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询失败: {str(e)}")


# ==================== Prompt 构建 ====================

@app.post("/api/build-prompt")
async def build_prompt_endpoint(request: BuildPromptRequest):
    """
    根据工单和工程构建 Prompt

    流程:
    1. 获取工程信息和工单详情
    2. 调用知识库查询相关文档
    3. 组装 Prompt
    """
    # 1. 获取工程信息
    # 先通过项目名称找到项目
    project = config_manager.get_project_by_name(request.project_name)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目数据没有维护: {request.project_name}")

    # 在该项目的 engines 中找到对应的工程
    engine = None
    for eng in project.get("engines", []):
        if eng["id"] == request.engine_id:
            engine = eng
            break

    if not engine:
        raise HTTPException(status_code=404, detail=f"工程 {request.engine_id} 在项目 {request.project_name} 中没有维护工程地址")

    # 2. 获取工作目录
    work_directory = engine.get("server_path", "")

    # 3. 获取工单信息
    ticket_title = request.title or f"工单 {request.ticket_id}"
    ticket_content = request.content or ""

    if not ticket_content:
        raise HTTPException(status_code=400, detail="需求内容不能为空")

    # 4. 调用知识库查询相关文档
    # 使用工单标题+内容作为查询条件，先提取菜单名称
    query = f"{ticket_content}"
    menu_name, matched_docs = await search_knowledge_base_with_menu_extraction(query, engine["name"])

    print(f"[build-prompt] 工单: {ticket_title}, 提取菜单: {menu_name}, 检索到 {len(matched_docs)} 个文档")

    # 5. 组装 Prompt
    if menu_name and matched_docs:
        # 找到菜单，使用带知识库文档的 Prompt
        prompt = build_prompt(
            project_name=request.project_name,
            engine_name=engine["name"],
            ticket_title=ticket_title,
            ticket_content=ticket_content,
            work_directory=work_directory,
            matched_docs=matched_docs
        )
    else:
        # 未找到菜单，使用无知识库文档的 Prompt
        prompt = build_simple_prompt(
            project_name=request.project_name,
            engine_name=engine["name"],
            requirement=ticket_content,
            work_directory=work_directory
        )

    return {
        "prompt": prompt,
        "engine_name": engine["name"],
        "work_directory": work_directory,
        "matched_docs_count": len(matched_docs),
        "menu_name": menu_name
    }


# ==================== 执行任务 ====================

# 服务器 OpenCode 配置
SERVER_OPENCODE_URL = os.environ.get("SERVER_OPENCODE_URL", "http://192.168.1.36:8880")
LOCAL_OPENCODE_URL = os.environ.get("LOCAL_OPENCODE_URL", "http://127.0.0.1:8880")


@app.post("/api/execute-server", response_model=ExecuteResponse)
async def execute_server(request: ExecuteRequest):
    """
    统一执行接口 - 根据mode参数调用不同的OpenCode
    mode: "server" 使用服务器OpenCode，"local" 使用本地OpenCode
    """
    mode = request.mode or "server"
    
    opencode_server = SERVER_OPENCODE_URL if mode == "server" else LOCAL_OPENCODE_URL
    
    print(f"[execute-server] 模式: {mode}, OpenCode URL: {opencode_server}")

    # 先通过项目名称找到项目
    project = config_manager.get_project_by_name(request.project_name)
    if not project:
        raise HTTPException(status_code=404, detail=f"项目数据没有维护: {request.project_name}")

    # 在该项目的 engines 中找到对应的工程
    engine = None
    for eng in project.get("engines", []):
        if eng["id"] == request.engine_id:
            engine = eng
            break

    if not engine:
        raise HTTPException(status_code=404, detail=f"工程 {request.engine_id} 在项目 {request.project_name} 中没有维护工程地址")

    server_path = engine.get("server_path")
    if not server_path:
        raise HTTPException(status_code=400, detail="工程未配置服务器路径")

    try:
        client = OpenCodeClient(opencode_server)

        result = client.create_task(request.prompt, server_path, model=request.model)

        config_manager.update_ticket_status(request.ticket_id, "处理中")

        return ExecuteResponse(
            success=True,
            session_id=result["session_id"],
            web_url=result["web_url"],
            message=f"任务已提交到{'服务器' if mode == 'server' else '本地'}"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"执行失败: {str(e)}")


# ==================== 健康检查 ====================

@app.get("/api/health")
async def health_check():
    """健康检查接口"""
    return {
        "status": "ok",
        "version": "1.0.0",
        "projects_count": len(config_manager.load_projects().get("projects", [])),
        "users_count": len(config_manager.list_users())
    }


# ==================== 启动入口 ====================

if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8003))
    uvicorn.run(app, host="0.0.0.0", port=port)
