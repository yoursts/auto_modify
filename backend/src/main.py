"""
OpenCode 工单自动代码修改系统 - FastAPI 后端
"""

import os
import sys
from dotenv import load_dotenv

# 加载环境变量
env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)
    print(f"[配置] 已加载环境变量: {env_path}")
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# 添加 src 目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config_manager import config_manager
from opencode_client import OpenCodeClient
from knowledge_service import search_knowledge_base
from prompt_builder import build_prompt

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


class ExecutionResult(BaseModel):
    session_id: str
    web_url: str
    mode: str
    executed_at: str


class ExecuteRequest(BaseModel):
    prompt: str
    engine_id: str
    username: Optional[str] = None
    ticket_id: Optional[str] = None
    model: Optional[Dict[str, str]] = None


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
async def get_task_status(session_id: str):
    """查询任务状态"""
    client = OpenCodeClient(SERVER_OPENCODE_URL)
    try:
        status = client.get_task_status(session_id)
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"查询任务状态失败: {str(e)}")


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
    engine = config_manager.get_engine(request.engine_id)
    if not engine:
        raise HTTPException(status_code=404, detail=f"工程 {request.engine_id} 不存在")

    # 2. 获取工作目录
    work_directory = engine.get("server_path", "")

    # 3. 从 mock 数据获取工单详情（后续对接真实工单系统）
    ticket = None
    mock_tickets = config_manager.load_mock_tickets()
    for t in mock_tickets.get("tickets", []):
        if t["id"] == request.ticket_id:
            ticket = t
            break

    if not ticket:
        raise HTTPException(status_code=404, detail=f"工单 {request.ticket_id} 不存在")

    # 4. 调用知识库查询相关文档
    # 使用工单标题+内容作为查询条件
    query = f"{ticket['title']} {ticket['content'][:200]}"
    matched_docs = await search_knowledge_base(query)

    print(f"[build-prompt] 工单: {ticket['title']}, 检索到 {len(matched_docs)} 个文档")

    # 5. 组装 Prompt
    from prompt_builder import build_prompt
    prompt = build_prompt(
        project_name=request.project_name,
        engine_name=engine["name"],
        ticket_title=ticket["title"],
        ticket_content=ticket["content"],
        work_directory=work_directory,
        matched_docs=matched_docs
    )

    return {
        "prompt": prompt,
        "engine_name": engine["name"],
        "work_directory": work_directory,
        "matched_docs_count": len(matched_docs)
    }


# ==================== 执行任务 ====================

# 服务器 OpenCode 配置
SERVER_OPENCODE_URL = os.environ.get("SERVER_OPENCODE_URL", "http://127.0.0.1:8880")


@app.post("/api/execute-server", response_model=ExecuteResponse)
async def execute_server(request: ExecuteRequest):
    """
    服务器模式执行 - 调用服务器上的 OpenCode
    """
    # 获取工程信息
    engine = config_manager.get_engine(request.engine_id)
    if not engine:
        raise HTTPException(status_code=404, detail=f"工程 {request.engine_id} 不存在")

    server_path = engine.get("server_path")
    if not server_path:
        raise HTTPException(status_code=400, detail="工程未配置服务器路径")

    try:
        # 调用服务器 OpenCode
        client = OpenCodeClient(SERVER_OPENCODE_URL)

        # 创建任务
        result = client.create_task(request.prompt, server_path, model=request.model)

        # 更新工单状态为处理中
        config_manager.update_ticket_status(request.ticket_id, "处理中")

        return ExecuteResponse(
            success=True,
            session_id=result["session_id"],
            web_url=result["web_url"],
            message="任务已提交到服务器"
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"执行失败: {str(e)}")


@app.post("/api/execute-local", response_model=ExecuteResponse)
async def execute_local(request: ExecuteRequest):
    """
    本地模式执行 - 后端代理调用用户本地 OpenCode
    """
    if not request.username:
        raise HTTPException(status_code=400, detail="本地模式需要提供 username")

    # 获取用户配置
    user = config_manager.load_user(request.username)
    if not user:
        raise HTTPException(status_code=404, detail=f"用户 {request.username} 不存在")

    # 获取本地路径
    local_path = user.get("local_paths", {}).get(request.engine_id)
    if not local_path:
        raise HTTPException(
            status_code=400,
            detail=f"用户 {request.username} 未配置工程 {request.engine_id} 的本地路径"
        )

    # 获取用户的 OpenCode 地址
    opencode_server = user.get("opencode_server", "http://127.0.0.1:8880")

    try:
        # 后端直接调用用户的本地 OpenCode
        client = OpenCodeClient(opencode_server)

        # 创建任务
        result = client.create_task(request.prompt, local_path, model=request.model)

        # 更新工单状态为处理中
        config_manager.update_ticket_status(request.ticket_id, "处理中")

        return ExecuteResponse(
            success=True,
            session_id=result["session_id"],
            web_url=result["web_url"],
            message="任务已发送到本地 OpenCode"
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"调用本地 OpenCode 失败: {str(e)}。请确认本地 OpenCode 已启动: {opencode_server}"
        )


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
