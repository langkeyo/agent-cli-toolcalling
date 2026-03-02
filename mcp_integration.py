# mcp_integration.py MCP 协议集成
""""
FastMCP (Model Context Protocol) 集成模块
提供标准化的工具调用接口
"""
import asyncio
import subprocess
import sys
from typing import Dict, Any, List, Optional
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup


class MCPClient:
    """MCP 客户端，用于与 MCP 服务器通信"""

    def __init__(self, server_config: Dict[str, Any]):
        self.server_config = server_config
        self.tools = []
        self.initialized = False

    async def initialize(self):
        """初始化 MCP 客户端，互殴去可用工具列表"""
        try:
            # 这里可以实现与 MCP 服务器的实际通信
            # 目前我们先返回内置工具
            self.tools = self.get_builtin_tools()
            self.initialized = True
            return True
        except Exception as e:
            print(f"MCP 初始化失败: {e}")
            return False

    def get_builtin_tools(self) -> List[Dict[str, Any]]:
        """返回内置工具列表"""
        return [
            {
                "name": "execute_command",
                "description": "执行系统命令",
                "parameters": {
                    "type": "object",
                    "properties": {"type": "string", "description": "要执行的命令"}
                },
                "required": ["command"]
            },
            {
                "name": "read_file",
                "description": "读取文件内容",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "文件名"},
                    },
                    "required": ["filename"]
                }
            },
            {
                "name": "write_file",
                "description": "写入文件",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "文件名"},
                        "content": {"type": "string", "description": "内容"}
                    }
                }
            },
            {
                "name": "search_web",
                "description": "网络搜索",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "搜索查询"},
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "get_current_time",
                "description": "获取当前时间",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            }
        ]

    def get_tools(self) -> List[Dict[str, Any]]:
        """获取可用工具列表"""
        if not self.initialized:
            # 同步初始化（简化版本）
            self.tools = self.get_builtin_tools()
            self.initialized = True
        return self.tools

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具"""
        try:
            # 在实际的 MCP 实现中，这里会通过协议与服务器通信
            # 目前我们直接调用本地实现
            result = await self._execute_builtin_tool(tool_name, arguments)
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

    async def _execute_builtin_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """执行内置工具"""
        if tool_name == "execute_command":
            return self._execute_command(arguments['command'])
        elif tool_name == "read_file":
            return self._read_file(arguments['filename'])
        elif tool_name == "write_file":
            return self._write_file(arguments['filename'], arguments['content'])
        elif tool_name == "search_web":
            return self._search_web(arguments['query'])
        elif tool_name == "get_current_time":
            return self._get_current_time()
        else:
            raise ValueError(f"未知工具: {tool_name}")

    def _execute_command(self, command: str) -> str:
        """执行系统命令"""
        try:
            # Windows/Linux 兼容性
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
                return f"命令执行成功:\n{result.stdout}"
            else:
                return f"命令执行失败:\n{result.stderr}"
        except subprocess.TimeoutExpired:
            return "命令执行超时"
        except Exception as e:
            return f"执行命令时出错: {str(e)}"

    def _read_file(self, filename: str) -> str:
        """读取文件"""
        try:
            with open(filename, "r", encoding="utf-8") as f:
                content = f.read()
            return f"文件 {filename} 的内容:\n{content}"
        except Exception as e:
            return f"读取文件失败: {str(e)}"

    def _write_file(self, filename: str, content: str) -> str:
        """写入文件"""
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)
            return f"成功写入文件: {filename}"
        except Exception as e:
            return f"写入文件失败: {str(e)}"

    def _search_web(self, query: str) -> str:
        """网络搜索"""
        try:
            # 设置请求头
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }

            # 编码关键词，构造搜索URL
            encoded_query = quote(query)
            url = f'https://www.baidu.coms?wd={encoded_query}'

            # 发送请求
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = 'utf-8'

            if response.status_code == 200:
                # 解析搜索结果
                soup = BeautifulSoup(response.text, 'html.parser')
                title = soup.find('title')
                page_title = title.get_text() if title else '搜索结果'

                return f"搜索 '{query}' 完成 - 页面标题: {page_title}\n完整结果请查看:{url}"
            else:
                return f"搜索失败，状态码: {response.status_code}"

        except Exception as e:
            return f"搜索过程中出现错误: {str(e)}"

    def _get_current_time(self) -> str:
        """获取当前时间"""
        from datetime import datetime
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"当前时间: {current_time}"


class MCPServer:
    """MCP 服务器基类"""

    def __init__(self, name: str):
        self.name = name
        self.tools = []

    def register_tool(self, tool_config: Dict[str, Any]):
        """"注册工具"""
        self.tools.append(tool_config)

    async def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """处理 MCP 请求"""

        method = request.get('method', '')

        if method == 'tools/list':
            return {
                'jsonrpc': '2.0',
                'id': request.get('id', 1),
                'result': {
                    'tools': self.tools
                }
            }
        elif method == 'tools/call':
            tool_name = request.get('params', {}).get('name', '')
            arguments = request.get('params', {}).get('arguments', {})

            # 在实际实现中，这里会调用相应的工具
            result = await self._call_tool(tool_name, arguments)

            return {
                'jsonrpc': '2.0',
                'id': request.get('id', 1),
                'result': result
            }

        else:
            return {
                'jsonrpc': '2.0',
                'id': request.get('id', 1),
                'error': {
                    'code': -32601,
                    'message': f'方法不存在: {method}'
                }
            }

    async def _call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """调用工具 (子类实现)"""
        raise NotImplementedError("子类必须实现此方法")

class MCPManager:
    """MCP 管理器，协调多个 MCP 客户端"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.clients = {}
        self.initialized = False

    async def initialize(self):
        """初始化所有 MCP 客户端"""
        try:
            servers = self.config.get('mcpServers', {})

            for server_name, server_config in servers.items():
                client = MCPClient(server_config)
                if await client.initialize():
                    self.clients[server_name] = client
                    print(f"[OK] MCP 客户端 '{server_name}' 初始化成功")
                else:
                    print(f"[FAIL] MCP 客户端 '{server_name}' 初始化失败")

            self.initialized = True
            return True
        except Exception as e:
            print(f"MCP 管理器初始化失败: {e}")
            return False

    def get_all_tools(self) -> List[Dict[str, Any]]:
        """"获取所有可用工具"""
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
            "error": f"未找到工具: {tool_name}",
            "client": None
        }

# 全局 MCP 管理器实例
_mcp_manager: Optional[MCPManager] = None

async def get_mcp_manager(config: Dict[str, Any]) -> MCPManager:
    """获取全局 MCP 管理器实例"""
    global _mcp_manager
    if _mcp_manager is None:
        _mcp_manager = MCPManager(config)
        await _mcp_manager.initialize()
    return _mcp_manager

async def initialize_mcp_system(config: Dict[str, Any]) -> bool:
    """初始化 MCP 系统"""
    global _mcp_manager
    try:
        _mcp_manager = MCPManager(config)
        return await _mcp_manager.initialize()
    except Exception as e:
        print(f"MCP 系统初始化失败: {e}")
        return False

def get_available_tools() -> List[Dict[str, Any]]:
    """获取所有可用工具 (同步版本)"""
    global _mcp_manager
    if _mcp_manager and _mcp_manager.initialized:
        return _mcp_manager.get_all_tools()
    else:
        # 返回默认工具集
        default_client = MCPClient({})
        return default_client.get_builtin_tools()

async def call_mcp_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """调用 MCP 工具"""
    global _mcp_manager
    if _mcp_manager and _mcp_manager.initialized:
        return await _mcp_manager.call_tool(tool_name, arguments)
    else:
        # 回退到直接调用
        default_client = MCPClient({})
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
class SimpleMCPIntegration:
    """嘉华的 MCP 集成类，提供同步接口"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self._manager = None
        self._loop = None

    def initialize(self):
        """同步初始化"""
        try:
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._manager = self._loop.run_until_complete(get_mcp_manager(self.config))
            return True
        except Exception as e:
            print(f"MCP 集成初始化失败 (e")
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
                    call_mcp_tool(tool_name, arguments)
                )

            if result.get('success', False):
                return result['result']
            else:
                return f"工具调用失败: {result.get('error', '未知错误')}"
        except Exception as e:
            return f"工具调用异常: {str(e)}"

# 使用示例
if __name__ == '__main__':
    # 示例配置
    sample_config = {
        "mcpServers": {
            "builtin_tools": {
                "command": "python",
                "args": ["-m", "mcp_integration"]
            },
        },
        "model": "qwen3:8b"
    }

    # 测试 MCP 集成
    integration = SimpleMCPIntegration(sample_config)
    if integration.initialize():
        print("✔ MCP 集成初始化成功")

        # 获取工具列表
        tools = integration.get_tools()
        print(f"🔨 可用工具 ({len(tools)}) 个:")
        for tool in tools:
            print(f"   •{tool['name']}: {tool['description']}")

        # 测试工具调用
        print("\n🔦 测试工具调用:")

        # 测试获取时间
        time_result = integration.call_tool("get_current_time", {})
        print(f"时间测试: {time_result}")

        # 测试执行命令
        cmd_result = integration.call_tool("execute_command", {"command": "echo Hello MCP"})
        print(f"命令测试: {cmd_result}")
    else:
        print("❌ MCP 集成初始化失败")