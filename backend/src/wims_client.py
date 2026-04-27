"""
WIMS 工作流管理系统 HTTP API Python 客户端
"""

import os
import sys
import requests
from typing import Dict, Any, Optional
from urllib.parse import urljoin


class WIMSClient:
    """WIMS HTTP API 客户端"""

    def __init__(self, base_url: str = None):
        """
        初始化 WIMS 客户端

        Args:
            base_url: WIMS 基础 URL，默认从环境变量 WIMS_BASE_URL 读取
        """
        default_url = os.environ.get('WIMS_BASE_URL', 'https://wims.wisoft.com.cn/bpm/api')
        self.base_url = (base_url or default_url)
        self.session = requests.Session()
        self.session.headers.update({
            'Accept': 'application/json'
        })

    def _request(self, method: str, path: str, params: dict = None, json_data: dict = None, form_data: dict = None, timeout: int = 30) -> Dict[str, Any]:
        """
        发送 HTTP 请求

        Args:
            method: HTTP 方法 (GET, POST, PUT, DELETE)
            path: 请求路径
            params: URL 查询参数
            json_data: JSON 请求体
            form_data: form-data 格式的请求体
            timeout: 超时时间（秒）

        Returns:
            响应数据
        """
        url = self.base_url + path
        try:
            response = self.session.request(
                method,
                url,
                params=params,
                json=json_data,
                data=form_data,
                timeout=timeout
            )
            response.raise_for_status()
            return response.json() if response.text else {}
        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"无法连接到 WIMS Server: {self.base_url}\n请确认服务器已启动")
        except requests.exceptions.HTTPError as e:
            try:
                error_detail = e.response.json()
            except:
                error_detail = e.response.text
            raise requests.exceptions.HTTPError(
                f"{e.response.status_code} Error: {error_detail}",
                response=e.response
            )

    def get_task_by_id(self, task_id: str) -> Dict[str, Any]:
        """
        根据 taskId 获取任务详情

        Args:
            task_id: 任务 ID

        Returns:
            {
                "success": bool,
                "msg": str,
                "data": {
                    "taskId": str,
                    "taskCode": str,
                    "taskSrc": int,
                    "taskPid": str | None,
                    "projectId": str,
                    "projectCname": str,
                    "taskName": str,
                    "taskDesc": str,
                    "taskType": str | None,
                    "taskFids": str,
                    "personId": str,
                    "personName": str,
                    "taskStatus": int,
                    "createdId": str,
                    "createdName": str,
                    "createdTime": str,
                    "updatedBy": str,
                    "updatedTime": str,
                    "planStartTime": str | None,
                    "taskLevel": int,
                    "aboutHours": float,
                    "realHours": float,
                    "deadline": str,
                    "stime": str,
                    "etime": str | None,
                    "delayCount": int,
                    "noCheckdelayId": str | None,
                    "chatCount": int,
                    "flag": str | None,
                    "version": int,
                    "ops": bool,
                    "opsStatus": str | None,
                    "opsTime": str | None,
                    "opsPicId": str,
                    "aboutStatus": int,
                    "groupName": str | None,
                    "groupId": str | None,
                    "milestones": str | None,
                    "hour4day": str | None,
                    "doneHours": float | None
                },
                "code": str | None
            }
        """
        print(f"[WIMS] 获取任务详情: {task_id}")
        result = self._request('POST', '/getTaskById', form_data={'taskId': task_id})

        if result.get('success'):
            print(f"[WIMS] 成功获取任务: {result.get('data', {}).get('taskName', 'Unknown')}")
        else:
            print(f"[WIMS] 获取任务失败: {result.get('msg', 'Unknown error')}")

        return result

    def get_project_by_id(self, project_id: str) -> Dict[str, Any]:
        """
        根据 projectId 获取项目的源代码仓库列表

        Args:
            project_id: 项目 ID

        Returns:
            {
                "success": bool,
                "msg": str,
                "srcs": [
                    {
                        "remarks": str,
                        "createdBy": str | None,
                        "createdTime": str | None,
                        "updatedBy": str | None,
                        "updatedTime": str | None,
                        "id": str,
                        "code": str,
                        "src": str,
                        "revision": str
                    },
                    ...
                ],
                "code": str | None
            }
        """
        print(f"[WIMS] 获取项目源代码仓库: {project_id}")
        result = self._request('POST', '/getProjectById', form_data={'projectId': project_id})

        if result.get('success'):
            srcs = result.get('data', {}).get('srcs', [])
            print(f"[WIMS] 成功获取项目，找到 {len(srcs)} 个源代码仓库")
            return {
                "success": True,
                "msg": result.get('msg', ''),
                "srcs": srcs,
                "code": result.get('code')
            }
        else:
            print(f"[WIMS] 获取项目失败: {result.get('msg', 'Unknown error')}")
            return {
                "success": False,
                "msg": result.get('msg', 'Unknown error'),
                "srcs": [],
                "code": result.get('code')
            }


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("""
WIMS Python Client

Usage:
  python wims_client.py get-task <task_id>          # 根据 taskId 获取任务详情
  python wims_client.py get-project <project_id>    # 根据 projectId 获取项目的源代码仓库列表

Environment:
  WIMS_BASE_URL=https://wims.wisoft.com.cn/bpm/api  # 服务器地址
        """)
        sys.exit(1)

    client = WIMSClient()
    command = sys.argv[1]

    if command == "get-task":
        if len(sys.argv) < 3:
            print("❌ Usage: python wims_client.py get-task <task_id>")
            sys.exit(1)
        result = client.get_task_by_id(sys.argv[2])
        print(f"\n=== 任务详情 ===")
        if result.get('success') and result.get('data'):
            data = result['data']
            print(f"任务编号: {data.get('taskCode')}")
            print(f"任务名称: {data.get('taskName')}")
            print(f"任务描述: {data.get('taskDesc')}")
            print(f"项目名称: {data.get('projectCname')}")
            print(f"负责人: {data.get('personName')}")
            print(f"状态: {data.get('taskStatus')}")
            print(f"预计工时: {data.get('aboutHours')}h")
            print(f"创建时间: {data.get('createdTime')}")
        else:
            print(f"❌ {result.get('msg', 'Unknown error')}")
    elif command == "get-project":
        if len(sys.argv) < 3:
            print("❌ Usage: python wims_client.py get-project <project_id>")
            sys.exit(1)
        result = client.get_project_by_id(sys.argv[2])
        print(f"\n=== 项目源代码仓库 ===")
        if result.get('success') and result.get('srcs'):
            srcs = result['srcs']
            print(f"共找到 {len(srcs)} 个源代码仓库:")
            for idx, src in enumerate(srcs, 1):
                print(f"\n{idx}. {src.get('remarks', 'Unknown')} ({src.get('code', 'Unknown')})")
                print(f"   Git 地址: {src.get('src', 'Unknown')}")
                print(f"   版本分支: {src.get('revision', 'Unknown')}")
        else:
            print(f"❌ {result.get('msg', 'Unknown error')}")
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)