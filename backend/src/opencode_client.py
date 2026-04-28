"""
OpenCode HTTP API Python 客户端
与 Node.js Skill 功能等价的 Python 实现
"""

import os
import sys
import time
import requests
from typing import Optional, Dict, Any, List, Callable
from urllib.parse import quote


class OpenCodeClient:
    """OpenCode HTTP API 客户端"""

    def __init__(self, server_url: str = None):
        self.server_url = server_url or os.environ.get('OPENCODE_SERVER', 'http://127.0.0.1:8880')
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})

    def _request(self, method: str, path: str, timeout: int = 30, **kwargs) -> Dict[str, Any]:
        """发送 HTTP 请求"""
        url = f"{self.server_url}{path}"
        try:
            response = self.session.request(method, url, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response.json() if response.text else {}
        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"无法连接到 OpenCode Server: {self.server_url}\n请确认服务器已启动")
        except requests.exceptions.HTTPError as e:
            # 打印详细的错误响应
            try:
                error_detail = e.response.json()
            except:
                error_detail = e.response.text
            raise requests.exceptions.HTTPError(
                f"{e.response.status_code} Error: {error_detail}",
                response=e.response
            )

    def create_session(self, directory: str) -> Dict[str, Any]:
        """创建 Session"""
        print(f"📁 Creating session for: {directory}")
        # 保留 : 和 / 不被编码，Windows 路径 D:/xxx 需要保留冒号
        encoded_dir = quote(directory, safe=':/\\')
        # 必须发送空 JSON body，因为服务器要求 Content-Type: application/json
        session = self._request('POST', f'/session?directory={encoded_dir}', json={})
        print(f"✅ Session created: {session['id']}")
        return session

    def send_prompt_async(self, session_id: str, prompt: str,
                          model: Dict[str, str] = None) -> None:
        """异步发送 Prompt"""
        body = {
            "parts": [{"type": "text", "text": prompt}],
            "model": model or {
                "providerID": "kimi-for-coding",
                "modelID": "k2p5"
            }
        }
        print(f"📤 Sending prompt to session: {session_id}")
        self._request('POST', f'/session/{session_id}/prompt_async', json=body)
        print(f"✅ Prompt sent")

    def get_session_status(self, session_id: str) -> Dict[str, Any]:
        """获取 Session 状态"""
        return self._request('GET', f'/session/{session_id}')

    def get_session_messages(self, session_id: str, limit: int ) -> List[Dict]:
        """获取消息列表"""
        if limit is None or limit == 0:
             return self._request('GET', f'/session/{session_id}/message')
        
        return self._request('GET', f'/session/{session_id}/message?limit={limit}')

    def get_session_diff(self, session_id: str) -> Dict[str, Any]:
        """获取代码变更 Diff"""
        return self._request('GET', f'/session/{session_id}/diff')

    def abort_session(self, session_id: str) -> Dict[str, Any]:
        """终止 Session"""
        return self._request('POST', f'/session/{session_id}/abort')

    def get_permissions(self) -> List[Dict]:
        """获取待确认权限列表"""
        return self._request('GET', '/permission')

    def respond_permission(self, request_id: str, reply: str) -> Dict[str, Any]:
        """回复权限确认"""
        return self._request('POST', f'/permission/{request_id}/reply', json={"reply": reply})

    def get_questions(self) -> List[Dict]:
        """获取待回答问题列表"""
        return self._request('GET', '/question')

    def answer_question(self, request_id: str, answers: List[List[str]]) -> Dict[str, Any]:
        """回复问题"""
        return self._request('POST', f'/question/{request_id}/reply', json={"answers": answers})

    def reject_question(self, request_id: str) -> Dict[str, Any]:
        """拒绝回答问题"""
        return self._request('POST', f'/question/{request_id}/reject')

    def create_task(self, prompt: str, directory: str = None,
                    model: Dict[str, str] = None) -> Dict[str, str]:
        """
        创建任务，立即返回 Session ID 和 Web URL（不等待结果）

        Args:
            prompt: 任务描述
            directory: 工作目录，默认当前目录
            model: 模型配置，如 {"providerID": "kimi-for-coding", "modelID": "k2p5"}

        Returns:
            {
                "session_id": str,
                "web_url": str
            }
        """
        dir_path = directory or os.getcwd()

        session = self.create_session(dir_path)
        session_id = session['id']

        body = {
            "parts": [{"type": "text", "text": prompt}],
            "model": model or {
                "providerID": "kimi-for-coding",
                "modelID": "k2p5"
            }
        }
        self._request('POST', f'/session/{session_id}/prompt_async', json=body, timeout=10)
        
        import base64
        dir_base64 = base64.b64encode(dir_path.encode()).decode().replace('=', '')
        web_url = f"{self.server_url}/{dir_base64}/session/{session_id}"

        return {
            "session_id": session_id,
            "web_url": web_url
        }

    def ping(self) -> bool:
        """检查服务器是否可用"""
        try:
            response = self.session.get(self.server_url, timeout=5)
            print(f"Server response: {response.status_code}")
            if response.text:
                print(f"Response body: {response.text[:500]}")
            return response.status_code < 500
        except Exception as e:
            print(f"Connection error: {e}")
            return False

    def discover_api(self) -> None:
        """尝试发现可用的 API 端点"""
        endpoints = [
            "/",
            "/api",
            "/api/v1",
            "/session",
            "/api/session",
            "/v1/session",
            "/health",
            "/openapi.json",
            "/swagger.json",
        ]
        print(f"Discovering API endpoints on {self.server_url}...")
        for endpoint in endpoints:
            try:
                url = f"{self.server_url}{endpoint}"
                response = self.session.get(url, timeout=5)
                print(f"  {endpoint}: {response.status_code}")
            except Exception as e:
                print(f"  {endpoint}: Error - {e}")

    def wait_for_complete(self, session_id: str,
                          on_progress: Callable = None,
                          timeout_ms: int = 300000,
                          poll_interval: int = 3) -> Optional[Dict]:
        """
        轮询等待任务完成

        Args:
            session_id: Session ID
            on_progress: 进度回调函数(messages)
            timeout_ms: 超时时间（毫秒）
            poll_interval: 轮询间隔（秒）
        """
        start_time = time.time() * 1000
        last_message_count = 0
        last_assistant_text = ''

        print(f"🔄 Monitoring progress (polling every {poll_interval}s)...\n")

        while (time.time() * 1000 - start_time) < timeout_ms:
            try:
                session = self.get_session_status(session_id)
                messages = self.get_session_messages(session_id, 5)

                # 检查新消息
                if len(messages) > last_message_count:
                    last_message_count = len(messages)

                    # 获取最新 assistant 消息
                    assistant_msgs = [m for m in messages if m.get('info', {}).get('role') == 'assistant']
                    if assistant_msgs:
                        last_msg = assistant_msgs[-1]
                        parts = last_msg.get('parts', [])

                        text = next((p.get('text') for p in parts if p.get('type') == 'text'), None)
                        thinking = next((p.get('text') for p in parts if p.get('type') == 'reasoning'), None)
                        is_complete = last_msg.get('info', {}).get('finish') == 'stop'

                        if thinking and thinking != last_assistant_text:
                            print(f"💭 {thinking[:100]}...")
                            last_assistant_text = thinking

                        if text and text != last_assistant_text:
                            print(f"📝 {text[:100]}...")
                            last_assistant_text = text

                        if is_complete:
                            if text:
                                print(f"\n✅ 完成！回复: {text}")
                            return session

                    if on_progress:
                        on_progress(messages)

                # 检查 session 级别完成
                if session.get('summary'):
                    print(f"\n✅ Task completed! (session done)")
                    return session

                # 检查错误
                if session.get('error'):
                    print(f"\n❌ Session error: {session['error']}")
                    return session

            except Exception as e:
                print(f"⚠️ Polling error: {e}")

            time.sleep(poll_interval)

            elapsed = int((time.time() * 1000 - start_time) / 1000)
            if elapsed % 15 == 0:
                print(f"⏳ 工作中... ({elapsed}s)")

        print(f"\n⏱️ Timeout after {timeout_ms/1000}s")
        return None

    def start_task(self, prompt: str, directory: str = None) -> str:
        """
        启动任务（只发任务，立即返回 Session ID，不等待）

        Returns:
            Session ID
        """
        dir_path = directory or os.getcwd()
        print(f"🚀 Starting task: \"{prompt}\"")
        print(f"📁 Directory: {dir_path}")

        session = self.create_session(dir_path)
        self.send_prompt_async(session['id'], prompt)

        # 生成 Web UI 地址
        import base64
        dir_base64 = base64.b64encode(dir_path.encode()).decode().replace('=', '')
        web_url = f"{self.server_url}/{dir_base64}/session/{session['id']}"

        print(f"\n✅ 任务已发起！")
        print(f"📋 Session ID: {session['id']}")
        print(f"🌐 Web UI: {web_url}")
        return session['id']

    def get_result(self, session_id: str) -> Dict[str, Any]:
        """获取任务结果"""
        print(f"📋 Session results: {session_id}\n")

        session = self.get_session_status(session_id)
        messages = self.get_session_messages(session_id, 10)

        print('=== Session Info ===')
        print(f"Directory: {session.get('directory')}")
        print(f"Title: {session.get('title')}")
        print(f"Summary: {session.get('summary')}")
        print('')

        print('=== Messages ===')
        for msg in messages:
            parts = msg.get('parts', [])
            text = next((p.get('text') for p in parts if p.get('type') == 'text'), None)
            role = msg.get('info', {}).get('role')
            if text:
                print(f"\n[{role}]: {text[:500]}")

        return {"session": session, "messages": messages}

    def get_task_status(self, session_id: str) -> Dict[str, Any]:
        """获取任务状态摘要"""
        session = self.get_session_status(session_id)
        # 获取所有消息，不限制条数
        messages = self.get_session_messages(session_id,0)

        # 获取最后一条消息（通常是 assistant 的回复）
        last_message = messages[-1] if messages else {}
        info = last_message.get('info', {})
        parts = last_message.get('parts', [])

        is_completed = info.get('role') == 'assistant' and info.get('finish') == 'stop'

        last_text = next((p.get('text') for p in parts if p.get('type') == 'text'), None)
        last_reasoning = next((p.get('text') for p in parts if p.get('type') == 'reasoning'), None)

        # 循环查找最后一条 role='user' 的消息作为 last_question
        last_question = None
        for message in messages:
            message_info = message.get('info', {})
            if message_info.get('role') == 'user':
                message_parts = message.get('parts', [])
                question_text = next((p.get('text') for p in message_parts if p.get('type') == 'text'), None)
                if question_text:
                    last_question = question_text

        return {
            "session_id": session_id,
            "title": session.get('title'),
            "directory": session.get('directory'),
            "summary": session.get('summary'),
            "is_completed": is_completed,
            "last_message": last_text if last_text else None,
            "last_reasoning": last_reasoning if last_reasoning else None,
            "last_question": last_question if last_question else None,
            "role": info.get('role'),
            "finish": info.get('finish'),
            "updated_time": session.get('time', {}).get('updated')
        }

    def get_latest_response(self, session_id: str) -> Optional[str]:
        """
        获取最新的 assistant 回复文本

        Args:
            session_id: Session ID

        Returns:
            最新回复文本，如果无回复则返回 None
        """
        messages = self.get_session_messages(session_id, 1)

        if not messages:
            return None

        last_message = messages[0]
        info = last_message.get('info', {})

        if info.get('role') != 'assistant':
            return None

        parts = last_message.get('parts', [])
        text = next((p.get('text') for p in parts if p.get('type') == 'text'), None)

        return text

    def get_web_url(self, session_id: str) -> str:
        """获取 Web UI 地址"""
        session = self.get_session_status(session_id)
        directory = session.get('directory', '')
        import base64
        dir_base64 = base64.b64encode(directory.encode()).decode().replace('=', '')
        return f"{self.server_url}/{dir_base64}/session/{session_id}"


# ============== 使用示例 ==============

if __name__ == "__main__":
    import sys

    client = OpenCodeClient()

    if len(sys.argv) < 2:
        print("""
OpenCode Python Client

Usage:
  python opencode_client.py ping                           # 检查服务器连接
  python opencode_client.py discover                       # 发现 API 端点
  python opencode_client.py start "<prompt>" [directory]  # 启动任务
  python opencode_client.py wait <session_id>              # 等待完成
  python opencode_client.py result <session_id>            # 获取结果
  python opencode_client.py status <session_id>            # 查看状态
  python opencode_client.py abort <session_id>             # 终止任务
  python opencode_client.py test                           # 运行测试

Environment:
  OPENCODE_SERVER=http://127.0.0.1:8080  # 服务器地址
        """)
        sys.exit(1)

    command = sys.argv[1]

    if command == "start":
        if len(sys.argv) < 3:
            print("❌ Usage: python opencode_client.py start '<prompt>' [directory]")
            sys.exit(1)
        prompt = sys.argv[2]
        directory = sys.argv[3] if len(sys.argv) > 3 else None
        client.start_task(prompt, directory)

    elif command == "wait":
        if len(sys.argv) < 3:
            print("❌ Usage: python opencode_client.py wait <session_id>")
            sys.exit(1)
        client.wait_for_complete(sys.argv[2])

    elif command == "result":
        if len(sys.argv) < 3:
            print("❌ Usage: python opencode_client.py result <session_id>")
            sys.exit(1)
        client.get_result(sys.argv[2])

    elif command == "status":
        if len(sys.argv) < 3:
            print("❌ Usage: python opencode_client.py status <session_id>")
            sys.exit(1)
        status = client.get_session_status(sys.argv[2])
        print(status)

    elif command == "abort":
        if len(sys.argv) < 3:
            print("❌ Usage: python opencode_client.py abort <session_id>")
            sys.exit(1)
        client.abort_session(sys.argv[2])
        print("✅ Aborted")

    elif command == "ping":
        if client.ping():
            print(f"✅ OpenCode Server is reachable at {client.server_url}")
        else:
            print(f"❌ Cannot connect to OpenCode Server at {client.server_url}")
            sys.exit(1)

    elif command == "discover":
        client.discover_api()

    elif command == "test":
        # 先检查服务器
        if not client.ping():
            print(f"❌ Cannot connect to OpenCode Server at {client.server_url}")
            print("Please set OPENCODE_SERVER environment variable or check server status")
            sys.exit(1)

        # 测试流程
        print("🧪 Running OpenCode Test...\n")
        test_dir = os.getcwd()
        try:
            session = client.create_session(test_dir)
            client.send_prompt_async(session['id'], 'Hello, just say hi and tell me your model')
            client.wait_for_complete(session['id'])
            result = client.get_result(session['id'])
            print("\n✅ Test completed!")
        except Exception as e:
            print(f"\n❌ Test failed: {e}")
            sys.exit(1)
