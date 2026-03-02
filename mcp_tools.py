"""
使用FastMCP定义的工具模块
"""
from typing import Any, Dict
from mcp.server.fastmcp import FastMCP
import subprocess
import sys
import os
from datetime import datetime
import json


# 初始化FastMCP服务器实例
mcp = FastMCP()

# 1. 执行系统命令工具
@mcp.tool()
def execute_command(command: str) -> str:
    """
    执行系统命令
    
    :param command: 要执行的命令
    :type command: str
    :return: 命令执行结果
    :rtype: str
    """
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


# 2. 读取文件工具
@mcp.tool()
def read_file(filename: str) -> str:
    """
    读取文件内容
    
    :param filename: 文件名
    :type filename: str
    :return: 文件内容
    :rtype: str
    """
    try:
        if not os.path.exists(filename):
            # 尝试查找相似文件
            similar_files = _find_similar_files(filename)
            if similar_files:
                return f"文件不存在。您是要找这些文件吗: {'，'.join(similar_files)}"
            else:
                return f"文件不存在: {filename}"

        with open(filename, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"读取文件失败: {str(e)}"


# 3. 写入文件工具
@mcp.tool()
def write_file(filename: str, content: str) -> str:
    """
    写入文件
    
    :param filename: 文件名
    :type filename: str
    :param content: 文件内容
    :type content: str
    :return: 执行结果
    :rtype: str
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"成功写入文件: {filename}"
    except Exception as e:
        return f"写入文件失败: {str(e)}"


# 4. 测试Python脚本工具
@mcp.tool()
def test_python_script(filename: str) -> str:
    """
    测试Python脚本，检查语法错误和运行时错误
    
    :param filename: Python脚本文件名
    :type filename: str
    :return: 测试结果
    :rtype: str
    """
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
        import sys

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


# 5. 列出可用工具
@mcp.tool()
def list_available_tools() -> str:
    """
    列出所有可用的工具及其功能
    
    :return: 工具列表
    :rtype: str
    """
    # 获取所有已注册的工具
    tools = mcp.get_registered_tools()
    tool_list = "可用工具列表:\n"
    for tool in tools:
        tool_list += f"- {tool.name}: {tool.description}\n"
    return tool_list.strip()


# 6. 网络搜索工具
@mcp.tool()
def search_web(query: str) -> str:
    """
    网络搜索
    
    :param query: 搜索查询
    :type query: str
    :return: 搜索结果
    :rtype: str
    """
    # 这里可以集成真正的搜索API
    return f"搜索查询: {query}\n (这是模拟搜索结果)"


# 7. 获取当前时间工具
@mcp.tool()
def get_current_time() -> str:
    """
    获取当前时间
    
    :return: 当前时间
    :rtype: str
    """
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return f"当前时间: {current_time}"


# 8. 保存知识到知识库
@mcp.tool()
def save_knowledge(topic: str, content: str, feedback_type: str = "positive") -> str:
    """
    保存重要知识到知识库
    
    :param topic: 知识主题
    :type topic: str
    :param content: 知识内容
    :type content: str
    :param feedback_type: 反馈类型:positive/negative
    :type feedback_type: str
    :return: 执行结果
    :rtype: str
    """
    # 这里需要整合知识库的实现
    try:
        from knowledge_base import KnowledgeBase
        kb = KnowledgeBase('./knowledge_base')
        return kb.save_learning(topic, content, feedback_type)
    except Exception as e:
        return f"保存知识失败: {str(e)}"


# 9. 从知识库搜索
@mcp.tool()
def search_knowledge(query: str) -> str:
    """
    从知识库搜索相关知识
    
    :param query: 搜索查询
    :type query: str
    :return: 搜索结果
    :rtype: str
    """
    # 这里需要整合知识库的实现
    try:
        from knowledge_base import KnowledgeBase
        kb = KnowledgeBase('./knowledge_base')
        return kb.search_knowledge(query)
    except Exception as e:
        return f"搜索知识库失败: {str(e)}"


def _find_similar_files(filename: str):
    """查找相似文件"""
    try:
        name_only = os.path.splitext(filename)[0]
        files = os.listdir('.')
        similar = [f for f in files if name_only in f and f and os.path.isfile(f)]
        return similar
    except:
        return []


def main():
    """运行MCP服务器"""
    # 可以通过环境变量或配置指定传输方式
    mcp.run(transport='stdio')  # 或者使用其他传输方式如 'tcp' 或 'uds'


if __name__ == '__main__':
    main()