"""
配置管理模块 - 读写 JSON 配置文件
"""

import json
import os
from typing import Dict, List, Any, Optional
from pathlib import Path


class ConfigManager:
    """管理项目配置和用户配置的 JSON 文件"""

    def __init__(self, config_dir: str = None):
        """
        初始化配置管理器

        Args:
            config_dir: 配置目录路径，默认使用 backend/config
        """
        if config_dir is None:
            # 默认在 backend/config 目录
            current_file = Path(__file__).resolve()
            self.config_dir = current_file.parent.parent / "config"
        else:
            self.config_dir = Path(config_dir)

        self.projects_file = self.config_dir / "projects.json"
        self.users_dir = self.config_dir / "users"
        self.mock_tickets_file = self.config_dir / "mock_tickets.json"

        # 确保目录存在
        self.users_dir.mkdir(parents=True, exist_ok=True)

    # ==================== 项目配置 ====================

    def load_projects(self) -> Dict[str, Any]:
        """加载所有项目配置"""
        if not self.projects_file.exists():
            return {"projects": []}

        with open(self.projects_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def save_projects(self, data: Dict[str, Any]) -> None:
        """保存项目配置"""
        with open(self.projects_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        """获取指定项目"""
        data = self.load_projects()
        for project in data.get("projects", []):
            if project["id"] == project_id:
                return project
        return None

    def get_project_by_name(self, project_name: str) -> Optional[Dict[str, Any]]:
        """根据项目名称获取项目"""
        data = self.load_projects()
        for project in data.get("projects", []):
            if project["name"] == project_name:
                return project
        return None

    def get_engines_by_project(self, project_id: str) -> List[Dict[str, Any]]:
        """获取项目下的所有工程"""
        project = self.get_project(project_id)
        if project:
            return project.get("engines", [])
        return []

    def get_engine(self, engine_id: str) -> Optional[Dict[str, Any]]:
        """获取指定工程"""
        data = self.load_projects()
        for project in data.get("projects", []):
            for engine in project.get("engines", []):
                if engine["id"] == engine_id:
                    return engine
        return None

    def add_project(self, project: Dict[str, Any]) -> bool:
        """添加新项目"""
        data = self.load_projects()
        # 检查ID是否已存在
        for p in data.get("projects", []):
            if p["id"] == project["id"]:
                return False
        data["projects"].append(project)
        self.save_projects(data)
        return True

    def update_project(self, project_id: str, project: Dict[str, Any]) -> bool:
        """更新项目"""
        data = self.load_projects()
        for i, p in enumerate(data.get("projects", [])):
            if p["id"] == project_id:
                data["projects"][i] = project
                self.save_projects(data)
                return True
        return False

    def delete_project(self, project_id: str) -> bool:
        """删除项目"""
        data = self.load_projects()
        for i, p in enumerate(data.get("projects", [])):
            if p["id"] == project_id:
                data["projects"].pop(i)
                self.save_projects(data)
                return True
        return False

    # ==================== 用户配置 ====================

    def _get_user_file(self, username: str) -> Path:
        """获取用户配置文件路径"""
        return self.users_dir / f"{username}.json"

    def load_user(self, username: str) -> Optional[Dict[str, Any]]:
        """加载用户配置"""
        user_file = self._get_user_file(username)
        if not user_file.exists():
            return None

        with open(user_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def save_user(self, username: str, data: Dict[str, Any]) -> None:
        """保存用户配置"""
        user_file = self._get_user_file(username)
        with open(user_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def list_users(self) -> List[Dict[str, str]]:
        """列出所有用户（仅基本信息）"""
        users = []
        if self.users_dir.exists():
            for user_file in self.users_dir.glob("*.json"):
                username = user_file.stem
                user_data = self.load_user(username)
                if user_data:
                    users.append({
                        "username": username,
                        "display_name": user_data.get("display_name", username)
                    })
        return users

    def get_user_local_path(self, username: str, engine_id: str) -> Optional[str]:
        """获取用户的本地工程路径"""
        user = self.load_user(username)
        if user:
            return user.get("local_paths", {}).get(engine_id)
        return None

    def get_user_opencode_server(self, username: str) -> str:
        """获取用户的 OpenCode 服务地址"""
        user = self.load_user(username)
        if user:
            return user.get("opencode_server", "http://127.0.0.1:8880")
        return "http://127.0.0.1:8880"

    # ==================== Mock 工单数据 ====================

    def load_mock_tickets(self) -> Dict[str, Any]:
        """加载 Mock 工单数据"""
        if not self.mock_tickets_file.exists():
            return {"tickets": []}

        with open(self.mock_tickets_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def save_mock_tickets(self, data: Dict[str, Any]) -> None:
        """保存 Mock 工单数据"""
        with open(self.mock_tickets_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def update_ticket_status(self, ticket_id: str, status: str) -> bool:
        """更新工单状态"""
        data = self.load_mock_tickets()
        for ticket in data.get("tickets", []):
            if ticket["id"] == ticket_id:
                ticket["status"] = status
                self.save_mock_tickets(data)
                return True
        return False

    def update_ticket_opencode_status(self, ticket_id: str, opencode_status: Dict[str, Any]) -> bool:
        """
        更新工单的 OpenCode 状态

        Args:
            ticket_id: 工单ID
            opencode_status: OpenCode 状态字典
                {
                    'status': 'running' | 'success' | 'failed',
                    'progress': 0-100,
                    'result': '...',
                    'error': '...',
                    'updated_at': '...'
                }
        """
        data = self.load_mock_tickets()
        for ticket in data.get("tickets", []):
            if ticket["id"] == ticket_id:
                ticket["opencode_status"] = opencode_status
                self.save_mock_tickets(data)
                return True
        return False

    def get_tickets_by_user(self, username: str) -> List[Dict[str, Any]]:
        """获取用户的工单列表（目前从 mock 数据筛选）"""
        data = self.load_mock_tickets()
        tickets = data.get("tickets", [])
        user = self.load_user(username)
        display_name = user.get("display_name", username) if user else username
        # 既匹配用户名，也匹配显示名
        returnable = []
        for t in tickets:
            assignee = t.get("assignee", "")
            if assignee == username or assignee == display_name:
                returnable.append(t)
        return returnable

    # ==================== 执行结果 ====================

    def get_execution_results(self, ticket_id: str) -> List[Dict[str, Any]]:
        """获取工单的执行结果列表"""
        data = self.load_mock_tickets()
        for ticket in data.get("tickets", []):
            if ticket["id"] == ticket_id:
                return ticket.get("execution_results", [])
        return []

    def add_execution_result(self, ticket_id: str, result: Dict[str, Any]) -> bool:
        """添加执行结果到工单"""
        data = self.load_mock_tickets()
        for ticket in data.get("tickets", []):
            if ticket["id"] == ticket_id:
                if "execution_results" not in ticket:
                    ticket["execution_results"] = []
                ticket["execution_results"].append(result)
                self.save_mock_tickets(data)
                return True
        return False

    def update_execution_result(self, ticket_id: str, session_id: str, updates: Dict[str, Any]) -> bool:
        """更新执行结果（根据 session_id 匹配）"""
        data = self.load_mock_tickets()
        for ticket in data.get("tickets", []):
            if ticket["id"] == ticket_id:
                results = ticket.get("execution_results", [])
                for result in results:
                    if result.get("session_id") == session_id:
                        result.update(updates)
                        self.save_mock_tickets(data)
                        return True
        return False


# 全局配置管理器实例
config_manager = ConfigManager()
