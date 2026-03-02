"""
工具管理模块
处理工具定义、执行和管理
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from typing import Dict, Any, List

from knowledge_base import KnowledgeBase


class ToolManager:
    """工具管理器，负责工具定义和执行"""

    def __init__(self, knowledge_base: KnowledgeBase):
        self.knowledge_base = knowledge_base
        self.tools = self.load_tools()

    def load_tools(self) -> List[Dict]:
        """从工具模块加载工具定义"""
        # 为了兼容 FastMCP 标准，同时保持内部简单访问，我们使用扁平结构
        return [
            {
                "name": "execute_command",
                "description": "执行系统命令",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "command": {"type": "string", "description": "要执行的命令"}
                    },
                    "required": ["command"]
                }
            },
            {
                "name": "read_file",
                "description": "读取文件内容",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "文件名"}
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
                    },
                    "required": ["filename", "content"]
                }
            },
            {
                "name": "test_python_script",
                "description": "测试Python脚本，检查语法错误和运行时错误",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "filename": {"type": "string", "description": "Python脚本文件名"}
                    },
                    "required": ["filename"]
                }
            },
            {
                "name": "list_available_tools",
                "description": "列出所有可用的工具及其功能",
                "parameters": {
                    "type": "object",
                    "properties": {}
                }
            },
            {
                "name": "search_web",
                "description": "网络搜索",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "搜索查询"}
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
            },
            {
                "name": "save_knowledge",
                "description": "保存重要知识到知识库",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "topic": {"type": "string", "description": "知识主题"},
                        "content": {"type": "string", "description": "知识内容"},
                        "feedback_type": {"type": "string", "description": "反馈类型:positive/negative"}
                    },
                    "required": ["topic", "content"]
                }
            },
            {
                "name": "search_knowledge",
                "description": "从知识库搜索相关知识",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "搜索查询"}
                    },
                    "required": ["query"]
                }
            }
        ]

    def get_available_tools(self) -> List[Dict]:
        """获取可用工具列表"""
        return self.tools

    def get_ollama_tools_format(self) -> List[Dict]:
        """获取用于 Ollama 的工具格式 (完全兼容ollama格式)"""
        ollama_tools = []
        for tool in self.tools:
            # 转换为 Ollama 官方兼容的格式
            ollama_tool = {
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": tool["description"],
                    "parameters": {
                        "type": tool["parameters"]["type"],
                        "properties": tool["parameters"]["properties"],
                        "required": tool["parameters"].get("required", [])
                    }
                }
            }
            ollama_tools.append(ollama_tool)
        return ollama_tools

    def execute_tool(self, tool_name: str, parameters: Dict) -> str:
        """执行具体工具"""
        try:
            if tool_name == "execute_command":
                return self._execute_command(parameters.get('command', ''))
            elif tool_name == "read_file":
                return self._read_file(parameters.get('filename', ''))
            elif tool_name == "write_file":
                return self._write_file(
                    parameters.get('filename', ''),
                    parameters.get('content', '')
                )
            elif tool_name == "test_python_script":
                return self._test_python_script(parameters.get('filename', ''))
            elif tool_name == "list_available_tools":
                return self._list_available_tools()
            elif tool_name == "search_web":
                return self._search_web(parameters.get('query', ''))
            elif tool_name == "get_current_time":
                return self._get_current_time()
            elif tool_name == "save_knowledge":
                topic = parameters.get('topic', '')
                content = parameters.get('content', '')
                feedback_type = parameters.get('feedback_type', 'positive')
                return self.knowledge_base.save_learning(topic, content, feedback_type)
            elif tool_name == "search_knowledge":
                return self.knowledge_base.search_knowledge(parameters.get('query', ''))
            else:
                return f"未知工具: {tool_name}"
        except Exception as e:
            return f"工具执行失败: {str(e)}"

    def _execute_command(self, command: str) -> str:
        """执行系统命令"""
        try:
            # 检测是否为交互式命令
            interactive_commands = ['vue create', 'npm init', 'ssh ', 'login', 'python -i', 'node -i', 'cmd', 'bash', 'zsh', 'git clone']
            if any(cmd in command for cmd in interactive_commands):
                return f"检测到交互式命令 '{command}'，为避免程序挂起，不执行此命令。请手动执行或提供非交互式参数。"

            # Windows兼容性处理
            if sys.platform == 'win32' and command.strip() == 'ls':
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
                    return "命令执行成功（无输出）"
            else:
                return f"命令执行失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "命令执行超时"
        except Exception as e:
            return f"执行命令出错: {str(e)}"

    def _read_file(self, filename: str) -> str:
        """读取文件"""
        try:
            if not os.path.exists(filename):
                # 尝试查找相似文件
                similar_files = self._find_similar_files(filename)
                if similar_files:
                    return f"文件不存在。您是要找这些文件吗: {'，'.join(similar_files)}"
                else:
                    return f"文件不存在: {filename}"

            with open(filename, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            return f"读取文件失败: {str(e)}"

    def _write_file(self, filename: str, content: str) -> str:
        """写入文件，先尝试从自定义标签中提取代码"""
        try:
            # 从file_tools导入代码提取功能
            from .file_tools import extract_code_from_tags
            # 提取代码内容
            actual_content = extract_code_from_tags(content)

            with open(filename, 'w', encoding='utf-8') as f:
                f.write(actual_content)
            return f"成功写入文件: {filename}"
        except Exception as e:
            return f"写入文件失败: {str(e)}"

    def _find_similar_files(self, filename: str):
        """查找相似文件"""
        try:
            name_only = os.path.splitext(filename)[0]
            files = os.listdir('.')
            similar = [f for f in files if name_only in f and f and os.path.isfile(f)]
            return similar
        except:
            return []

    def _test_python_script(self, filename: str) -> str:
        """测试Python脚本，检查语法错误，避免交互式运行"""
        try:
            # 检查文件是否存在
            if not os.path.exists(filename):
                return f"文件不存在: {filename}"
            
            # 读取文件内容
            with open(filename, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 尝试编译以检查语法错误
            try:
                compile(content, filename, 'exec')
            except SyntaxError as e:
                return f"Python脚本语法错误:\n文件: {e.filename}\n行: {e.lineno}\n错误: {e.msg}\n代码: {e.text.strip() if e.text else 'N/A'}"
            
            # 检查是否包含可能触发交互的代码（如input函数）
            if 'input(' in content:
                return f"Python脚本语法正确，但包含交互式函数(input)，无法非交互式执行。\n文件内容预览:\n{content[:500]}..."
            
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
                
                result = "Python脚本语法和基本执行测试完成。"
                if stderr_output:
                    result += f"\n标准错误输出:\n{stderr_output}"
                elif stdout_output:
                    result += f"\n标准输出:\n{stdout_output}"
                else:
                    result += "\n无输出。"
                    
                return result
                
            except Exception as e:
                return f"Python脚本运行时错误:\n{str(e)}"
            finally:
                # 确保恢复原始输出
                sys.stdout = old_stdout
                sys.stderr = old_stderr
                
        except FileNotFoundError:
            return f"文件不存在: {filename}"
        except SyntaxError as e:
            return f"Python脚本语法错误:\n文件: {e.filename}\n行: {e.lineno}\n错误: {e.msg}\n代码: {e.text.strip() if e.text else 'N/A'}"
        except Exception as e:
            return f"测试Python脚本时出错: {str(e)}"

    def _list_available_tools(self) -> str:
        """列出所有可用的工具"""
        tool_list = "可用工具列表:\n"
        for tool in self.tools:
            # 直接从工具对象获取名称和描述，因为工具是以扁平结构存储的
            name = tool.get('name', 'Unknown')
            description = tool.get('description', 'No description')
            tool_list += f"- {name}: {description}\n"
            if 'parameters' in tool:
                tool_list += f"  参数: {tool['parameters']}\n"
        return tool_list.strip()

    def _search_web(self, query: str) -> str:
        """网络搜索"""
        # 这里可以集成真正的搜索API
        return f"搜索查询: {query}\n (这是模拟搜索结果)"

    def _get_current_time(self) -> str:
        """获取当前时间"""
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"当前时间: {current_time}"