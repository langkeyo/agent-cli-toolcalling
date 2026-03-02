"""
FastMCP (Model Context Protocol) 集成模块
简化版集成，直接使用Python函数作为工具
"""
import asyncio
import subprocess
import sys
import json
from typing import Dict, Any, List, Optional
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup


class FastMCPClient:
    """FastMCP 客户端，简化实现直接调用本地函数"""

    def __init__(self, server_config: Dict[str, Any]):
        self.server_config = server_config
        self.initialized = False

    async def initialize(self):
        """初始化 FastMCP 客户端"""
        try:
            self.initialized = True
            return True
        except Exception as e:
            print(f"FastMCP 初始化失败: {e}")
            return False

    def get_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表 - 与fastmcp_tools.py中定义的工具一致"""
        return [
            {
                "name": "execute_command",
                "description": "Execute system command",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string", "description": "Command to execute"}
                    },
                    "required": ["command"]
                }
            },
            {
                "name": "read_file",
                "description": "Read file content",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "Name of the file to read"}
                    },
                    "required": ["filename"]
                }
            },
            {
                "name": "write_file",
                "description": "Write to file",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "Name of the file to write"},
                        "content": {"type": "string", "description": "Content to write"}
                    },
                    "required": ["filename", "content"]
                }
            },
            {
                "name": "test_python_script",
                "description": "Test Python script, check syntax errors and runtime errors",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "Python script filename"}
                    },
                    "required": ["filename"]
                }
            },
            {
                "name": "list_available_tools",
                "description": "List all available tools and their functions",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "search_web",
                "description": "Web search",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Search query"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "get_current_time",
                "description": "Get current time",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        ]

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具 - 使用本地实现"""
        try:
            # 直接调用本地工具实现
            result = self._execute_builtin_tool(tool_name, arguments)
            return {
                "success": True,
                "result": result,
                "tool": tool_name
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tool": tool_name
            }

    def _execute_builtin_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """本地执行工具实现"""
        if tool_name == "execute_command":
            command = arguments.get('command', '')
            return self._execute_command(command)
        elif tool_name == "read_file":
            filename = arguments.get('filename', '')
            return self._read_file(filename)
        elif tool_name == "write_file":
            filename = arguments.get('filename', '')
            content = arguments.get('content', '')
            return self._write_file(filename, content)
        elif tool_name == "test_python_script":
            filename = arguments.get('filename', '')
            return self._test_python_script(filename)
        elif tool_name == "list_available_tools":
            return self._list_available_tools()
        elif tool_name == "search_web":
            query = arguments.get('query', '')
            return self._search_web(query)
        elif tool_name == "get_current_time":
            return self._get_current_time()
        else:
            raise ValueError(f"Unknown tool: {tool_name}")

    def _execute_command(self, command: str) -> str:
        """执行系统命令"""
        try:
            # 检测是否为交互式命令
            interactive_commands = ['vue create', 'npm init', 'ssh ', 'login', 'python -i', 'node -i', 'cmd', 'bash', 'zsh', 'git clone']
            if any(cmd in command for cmd in interactive_commands):
                return f"Detected interactive command '{command}', not executing to avoid hanging. Please execute manually or provide non-interactive parameters."

            # Windows兼容性处理
            if command.strip() == 'ls' and sys.platform == 'win32':
                command = 'dir'

            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                if result.stdout:
                    return result.stdout
                else:
                    return "Command executed successfully (no output)"
            else:
                return f"Command execution failed: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Command execution timeout"
        except Exception as e:
            return f"Command execution error: {str(e)}"

    def _read_file(self, filename: str) -> str:
        """读取文件"""
        try:
            if not os.path.exists(filename):
                # 尝试查找相似文件
                similar_files = self._find_similar_files(filename)
                if similar_files:
                    return f"File does not exist. Did you mean: {'，'.join(similar_files)}"
                else:
                    return f"File does not exist: {filename}"

            with open(filename, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"Failed to read file: {str(e)}"

    def _write_file(self, filename: str, content: str) -> str:
        """写入文件"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            return f"Successfully wrote file: {filename}"
        except Exception as e:
            return f"Failed to write file: {str(e)}"

    def _test_python_script(self, filename: str) -> str:
        """测试Python脚本"""
        try:
            # 检查文件是否存在
            if not os.path.exists(filename):
                return f"File does not exist: {filename}"

            # 读取文件内容
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()

            # 尝试编译以检查语法错误
            try:
                compile(content, filename, 'exec')
            except SyntaxError as e:
                return f"Python script syntax error:\nFile: {e.filename}\nLine: {e.lineno}\nError: {e.msg}\nCode: {e.text.strip() if e.text else 'N/A'}"

            # 检查是否包含可能触发交互的代码（如input函数）
            if 'input(' in content:
                return f"Python script syntax is correct, but contains interactive function (input), cannot execute non-interactively.\nFile content preview:\n{content[:500]}..."

            # 如果没有交互式函数，尝试导入和执行（安全模式）
            import io
            from contextlib import redirect_stdout, redirect_stderr

            # 创建临时环境执行脚本
            old_stdout = sys.stdout
            old_stderr = sys.stderr

            try:
                # 捕获输出
                stdout_capture = io.StringIO()
                stderr_capture = io.StringIO()

                with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                    # 在安全环境中执行脚本
                    local_vars = {"__name__": "__main__"}
                    exec(compile(content, filename, 'exec'), local_vars)

                # 获取输出
                stdout_output = stdout_capture.getvalue()
                stderr_output = stderr_capture.getvalue()

                result = "Python script syntax and basic execution test completed."
                if stderr_output:
                    result += f"\nStandard error output:\n{stderr_output}"
                elif stdout_output:
                    result += f"\nStandard output:\n{stdout_output}"
                else:
                    result += "\nNo output."

                return result

            except Exception as e:
                return f"Python script runtime error:\n{str(e)}"
            finally:
                # 确保恢复原始输出
                sys.stdout = old_stdout
                sys.stderr = old_stderr

        except FileNotFoundError:
            return f"File does not exist: {filename}"
        except SyntaxError as e:
            return f"Python script syntax error:\nFile: {e.filename}\nLine: {e.lineno}\nError: {e.msg}\nCode: {e.text.strip() if e.text else 'N/A'}"
        except Exception as e:
            return f"Test Python script error: {str(e)}"

    def _list_available_tools(self) -> str:
        """列出所有可用的工具"""
        tools = self.get_tools()
        tool_list = "Available tools list:\n"
        for tool in tools:
            tool_list += f"- {tool['name']}: {tool['description']}\n"
        return tool_list.strip()

    def _search_web(self, query: str) -> str:
        """网络搜索"""
        # 这里可以集成真正的搜索API
        return f"Search query: {query}\n (This is a simulated search result)"

    def _get_current_time(self) -> str:
        """获取当前时间"""
        from datetime import datetime
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"Current time: {current_time}"

    def _find_similar_files(self, filename: str):
        """查找相似文件"""
        try:
            name_only = os.path.splitext(filename)[0]
            files = os.listdir('.')
            similar = [f for f in files if name_only in f and f and os.path.isfile(f)]
            return similar
        except:
            return []


class FastMCPManager:
    """FastMCP 管理器，协调多个 FastMCP 客户端"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.clients = {}
        self.initialized = False

    async def initialize(self):
        """初始化所有 FastMCP 客户端"""
        try:
            servers = self.config.get('mcpServers', {})

            for server_name, server_config in servers.items():
                client = FastMCPClient(server_config)
                if await client.initialize():
                    self.clients[server_name] = client
                    print(f"[OK] FastMCP 客户端 '{server_name}' 初始化成功")
                else:
                    print(f"[FAIL] FastMCP 客户端 '{server_name}' 初始化失败")

            self.initialized = True
            return True
        except Exception as e:
            print(f"FastMCP 管理器初始化失败: {e}")
            return False

    def get_all_tools(self) -> List[Dict[str, Any]]:
        """获取所有可用工具"""
        all_tools = []
        for client in self.clients.values():
            all_tools.extend(client.get_tools())
        return all_tools

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具 (在所有客户端中查找)"""
        for client_name, client in self.clients.items():
            tools = client.get_tools()
            if any(tool['name'] == tool_name for tool in tools):
                result = await client.call_tool(tool_name, arguments)
                result['client'] = client_name
                return result

        return {
            "success": False,
            "error": f"Tool not found: {tool_name}",
            "client": None
        }


# 全局 FastMCP 管理器实例
_fastmcp_manager: Optional[FastMCPManager] = None


async def get_fastmcp_manager(config: Dict[str, Any]) -> FastMCPManager:
    """获取全局 FastMCP 管理器实例"""
    global _fastmcp_manager
    if _fastmcp_manager is None:
        _fastmcp_manager = FastMCPManager(config)
        await _fastmcp_manager.initialize()
    return _fastmcp_manager


async def initialize_fastmcp_system(config: Dict[str, Any]) -> bool:
    """初始化 FastMCP 系统"""
    global _fastmcp_manager
    try:
        _fastmcp_manager = FastMCPManager(config)
        return await _fastmcp_manager.initialize()
    except Exception as e:
        print(f"FastMCP 系统初始化失败: {e}")
        return False


def get_available_tools() -> List[Dict[str, Any]]:
    """获取所有可用工具 (同步版本)"""
    global _fastmcp_manager
    if _fastmcp_manager and _fastmcp_manager.initialized:
        return _fastmcp_manager.get_all_tools()
    else:
        # 返回默认工具集
        default_client = FastMCPClient({})
        return default_client.get_tools()


async def call_fastmcp_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """调用 FastMCP 工具"""
    global _fastmcp_manager
    if _fastmcp_manager and _fastmcp_manager.initialized:
        return await _fastmcp_manager.call_tool(tool_name, arguments)
    else:
        # 回退到直接调用
        default_client = FastMCPClient({})
        try:
            result = await default_client.call_tool(tool_name, arguments)
            result['client'] = tool_name
            return result
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "client": "default"
            }


# 简化同步接口 （用于集成到现有代码）
class SimpleFastMCPIntegration:
    """简化的 FastMCP 集成类，提供同步接口"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self._manager = None
        self._loop = None

    def initialize(self):
        """同步初始化"""
        try:
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._manager = self._loop.run_until_complete(get_fastmcp_manager(self.config))
            return True
        except Exception as e:
            print(f"FastMCP 集成初始化失败: {e}")
            return False

    def get_tools(self) -> List[Dict[str, Any]]:
        """获取工具列表"""
        if self._manager:
            return self._manager.get_all_tools()
        else:
            return get_available_tools()

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """同步调用工具"""
        try:
            if self._loop and self._manager:
                result = self._loop.run_until_complete(
                    self._manager.call_tool(tool_name, arguments)
                )
            else:
                result = self._loop.run_until_complete(
                    call_fastmcp_tool(tool_name, arguments)
                )

            if result.get('success', False):
                return result['result']
            else:
                return f"Tool call failed: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Tool call exception: {str(e)}"


# 使用示例
if __name__ == '__main__':
    # 示例配置
    sample_config = {
        "mcpServers": {
            "fastmcp-tools": {
                "command": "python",
                "args": ["-m", "fastmcp_tools"]
            },
        },
        "model": "qwen3:8b"
    }

    # 测试 FastMCP 集成
    integration = SimpleFastMCPIntegration(sample_config)
    if integration.initialize():
        print("✔ FastMCP 集成初始化成功")

        # 获取工具列表
        tools = integration.get_tools()
        print(f"🔨 Available tools ({len(tools)})个:")
        for tool in tools:
            print(f"   • {tool['name']}: {tool['description']}")

        # 测试工具调用
        print("\n flashlight Testing tool calls:")

        # 测试获取时间
        time_result = integration.call_tool("get_current_time", {})
        print(f"Time test: {time_result}")

        # 测试执行命令
        cmd_result = integration.call_tool("execute_command", {"command": "echo Hello FastMCP"})
        print(f"Command test: {cmd_result}")
    else:
        print("❌ FastMCP 集成初始化失败")