"""
FastMCP标准工具定义
使用 @mcp.tool() 装饰器自动注册工具
"""
from typing import Dict, Any
from mcp.server.fastmcp import FastMCP
import subprocess
import sys
import os
from datetime import datetime


# 初始化FastMCP服务器实例
mcp = FastMCP()


# 执行系统命令工具
@mcp.tool()
def execute_command(command: str) -> str:
    """
    Execute system command
    
    :param command: Command to execute
    :type command: str
    :return: Command execution result
    :rtype: str
    """
    try:
        # 检测是否为交互式命令
        interactive_commands = ['vue create', 'npm init', 'ssh ', 'login', 'python -i', 'node -i', 'cmd', 'bash', 'zsh', 'git clone']
        if any(cmd in command for cmd in interactive_commands):
            return f"Detected interactive command '{command}', not executing to avoid hanging. Please execute manually or provide non-interactive parameters."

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
                return "Command executed successfully (no output)"
        else:
            return f"Command execution failed: {result.stderr}"
    except subprocess.TimeoutExpired:
        return "Command execution timeout"
    except Exception as e:
        return f"Command execution error: {str(e)}"


# 读取文件工具
@mcp.tool()
def read_file(filename: str) -> str:
    """
    Read file content
    
    :param filename: Name of the file to read
    :type filename: str
    :return: File content
    :rtype: str
    """
    try:
        if not os.path.exists(filename):
            # 尝试查找相似文件
            similar_files = _find_similar_files(filename)
            if similar_files:
                return f"File does not exist. Did you mean: {'，'.join(similar_files)}"
            else:
                return f"File does not exist: {filename}"

        with open(filename, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Failed to read file: {str(e)}"


# 写入文件工具
@mcp.tool()
def write_file(filename: str, content: str) -> str:
    """
    Write to file
    
    :param filename: Name of the file to write
    :type filename: str
    :param content: Content to write
    :type content: str
    :return: Execution result
    :rtype: str
    """
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Successfully wrote file: {filename}"
    except Exception as e:
        return f"Failed to write file: {str(e)}"


# 测试Python脚本工具
@mcp.tool()
def test_python_script(filename: str) -> str:
    """
    Test Python script, check syntax errors and runtime errors
    
    :param filename: Python script filename
    :type filename: str
    :return: Test result
    :rtype: str
    """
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


# 列出可用工具
@mcp.tool()
def list_available_tools() -> str:
    """
    List all available tools and their functions
    
    :return: Tool list
    :rtype: str
    """
    # 获取所有已注册的工具
    tools = mcp.get_registered_tools()
    tool_list = "Available tools list:\n"
    for tool in tools:
        tool_list += f"- {tool.name}: {tool.description}\n"
    return tool_list.strip()


# 网络搜索工具
@mcp.tool()
def search_web(query: str) -> str:
    """
    Web search
    
    :param query: Search query
    :type query: str
    :return: Search results
    :rtype: str
    """
    # 这里可以集成真正的搜索API
    return f"Search query: {query}\n (This is a simulated search result)"


# 获取当前时间工具
@mcp.tool()
def get_current_time() -> str:
    """
    Get current time
    
    :return: Current time
    :rtype: str
    """
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return f"Current time: {current_time}"


def _find_similar_files(filename: str):
    """查找相似文件"""
    try:
        name_only = os.path.splitext(filename)[0]
        files = os.listdir('.')
        similar = [f for f in files if name_only in f and f and os.path.isfile(f)]
        return similar
    except:
        return []


def get_registered_tools():
    """获取已注册的工具列表（用于兼容性）"""
    # 这是一个模拟实现，实际FastMCP会自动管理工具注册
    return [
        {'name': 'execute_command', 'description': 'Execute system command'},
        {'name': 'read_file', 'description': 'Read file content'},
        {'name': 'write_file', 'description': 'Write to file'},
        {'name': 'test_python_script', 'description': 'Test Python script, check syntax errors and runtime errors'},
        {'name': 'list_available_tools', 'description': 'List all available tools and their functions'},
        {'name': 'search_web', 'description': 'Web search'},
        {'name': 'get_current_time', 'description': 'Get current time'}
    ]

def main():
    """运行MCP服务器"""
    # 通过stdio传输运行服务器
    mcp.run(transport='stdio')


if __name__ == '__main__':
    main()