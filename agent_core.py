# agent_core.py 核心智能体逻辑

import json
import os
import sys
import time
from datetime import datetime
from typing import Dict, Any, List

import requests
import ollama
from ollama import Client

from knowledge_base import KnowledgeBase


# 添加 FastMCP 集成
try:
    from fastmcp_integration import SimpleFastMCPIntegration
except ImportError:
    # 如果 FastMCP 集成不可用，使用回退方案
    SimpleFastMCPIntegration = None


from tools.tool_manager import ToolManager
from tools.prompt_builder import PromptBuilder
from tools.response_parser import ResponseParser


class AgentCore:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model = config.get('model', 'qwen3:8b')  # 使用qwen3:8b模型
        self.debug = False
        self.conversation_history = []  # 添加对话历史
        self.active_task = None  # 当前活动任务
        self.task_completed = False  # 任务完成状态

        # 创建指定主机地址的ollama客户端
        self.ollama_client = Client(host='http://localhost:11434')

        # 初始化知识库
        kb_path = config.get('knowledge_base_path', './knowledge_base')
        self.knowledge_base = KnowledgeBase(kb_path)

        # 初始化工具管理器
        self.tool_manager = ToolManager(self.knowledge_base)

        # 初始化 FastMCP 集成并合并工具
        if SimpleFastMCPIntegration:
            self.mcp_integration = SimpleFastMCPIntegration(config)
            self.mcp_integration.initialize()
            # 合并FastMCP工具和内置工具
            fastmcp_tools = self.mcp_integration.get_tools()
            builtin_tools = self.tool_manager.get_available_tools()

            # 完全去重：使用工具名称作为唯一标识
            seen_names = set()
            all_tools = []

            # 首先添加FastMCP工具
            for tool in fastmcp_tools:
                if tool['name'] not in seen_names:
                    all_tools.append(tool)
                    seen_names.add(tool['name'])

            # 然后添加未重复的内置工具
            for tool in builtin_tools:
                if tool['name'] not in seen_names:
                    all_tools.append(tool)
                    seen_names.add(tool['name'])

            # 重新创建ToolManager以使用合并后的工具
            self.tool_manager = self._create_tool_manager_with_tools(all_tools)
        else:
            self.mcp_integration = None

        # 初始化其他组件 - 现在工具由ollama直接处理，简化prompt_builder
        tools_description = json.dumps(self.tool_manager.get_available_tools(), ensure_ascii=False, indent=2)
        self.prompt_builder = PromptBuilder(self.knowledge_base, tools_description)
        # 保留response_parser用于向后兼容，尽管现在大部分工具处理由ollama完成
        self.response_parser = ResponseParser(self.tool_manager, 'http://localhost:11434', self.model)

    def _create_tool_manager_with_tools(self, tools_list: List[Dict]):
        """创建使用指定工具列表的ToolManager实例"""
        # 创建一个临时的ToolManager并替换其工具列表
        temp_tm = ToolManager(self.knowledge_base)
        temp_tm.tools = tools_list
        return temp_tm

    def get_available_tools(self) -> List[Dict]:
        """获取可用工具列表"""
        return self.tool_manager.get_available_tools()

    def _show_dynamic_thinking_animation(self, message: str, duration: float = 3.0):
        """显示动态思考动画"""
        from tools.ui_effects import UIEffects

        # Use the enhanced thinking animation from UIEffects with longer duration for better UX
        UIEffects.show_thinking_animation(message, duration)

    def show_progress(self, message: str, delay: float = 0.3):
        """显示进度指示"""
        from tools.ui_effects import UIEffects
        UIEffects.show_waiting_dots(message, count=3, delay=delay)

    def process_query(self, user_input: str, stream_callback=None) -> str:
        """处理用户查询，支持流式输出，支持任务链执行"""
        self.log(f"处理查询: {user_input}")

        # 检查是否是新任务或继续当前任务
        is_new_task = not self.active_task or self.task_completed
        
        if is_new_task:
            # 这是一个新任务，记录原始请求
            self.active_task = user_input
            self.task_completed = False
            # 检查是否需要保存学习
            if self._should_save_knowledge(user_input):
                learning_result = self._extract_learning_from_conversation()
                if learning_result:
                    topic, content = learning_result
                    self.knowledge_base.save_learning(topic, content, "positive")
                    self.log(f"自动保存学习: {topic}")
            
            self.conversation_history.append(f"用户: {user_input}")
        else:
            # 这是任务的延续
            self.conversation_history.append(f"用户: {user_input}")

        # 构建对话历史作为上下文
        context = "\n".join(self.conversation_history[-8:])  # 使用最近8条对话作为上下文，提供更多上下文信息

        # 构建提示词
        prompt = self.prompt_builder.build_tool_call_prompt(user_input, context)

        try:
            if stream_callback:
                # 显示动态思考动画
                self._show_dynamic_thinking_animation("AI正在思考")
                result = self._stream_response(prompt, user_input, stream_callback)
            else:
                self._show_dynamic_thinking_animation("AI正在思考")
                result = self._get_full_response(prompt, user_input)

            # 检查结果是否表明任务已完成
            if self._is_task_completed(result, user_input):
                self.task_completed = True
                self.log(f"任务完成标记: {user_input}")

            return result

        except Exception as e:
            error_msg = f"处理查询时出错: {str(e)}"
            if stream_callback:
                stream_callback(error_msg)
            return error_msg

    def _contains_tool_execution(self, result: str) -> bool:
        """检查结果是否包含工具执行"""
        tool_execution_indicators = [
            "成功写入文件", "执行工具", "已执行工具", "工具执行结果",
            "execute", "tool", "成功", "创建", "写入", "任务完成"
        ]
        
        result_lower = result.lower()
        return any(indicator in result_lower for indicator in tool_execution_indicators)

    def _is_task_completed(self, result: str, user_input: str) -> bool:
        """判断任务是否已完成"""
        # 检查结果中是否包含完成标志
        completion_indicators = [
            "任务完成", "完成任务", "完成!", "成功", "已创建", "已写入", "已生成",
            "执行完成", "成功创建", "创建成功", "写入成功", "完成创建"
        ]
        
        result_lower = result.lower()
        user_input_lower = user_input.lower()
        
        # 检查是否包含完成指示词
        has_completion = any(indicator in result_lower for indicator in completion_indicators)
        
        # 对于文件创建任务，检查是否成功写入文件
        if "create" in user_input_lower or "write" in user_input_lower or "生成" in user_input_lower:
            if "成功写入文件" in result or "已创建" in result:
                return True
        
        return has_completion

    def _parse_generated_code_tags(self, text: str) -> tuple:
        """解析自定义标签并提取代码信息。返回(处理后的文本, 代码文件列表)"""
        import re

        code_files = []
        processed_text = text

        # 首先查找直接的代码块以备后用
        # 查找 ```lang\n...\n``` 形式的代码块
        code_block_pattern = r'```(\w+)\n([\s\S]*?)\n```'
        all_code_blocks = re.findall(code_block_pattern, text)

        # 查找 <GENERATED_CODE filename="...">...</GENERATED_CODE> 格式的标签
        pattern = r'<GENERATED_CODE\s+filename="([^"]+)">([\s\S]*?)</GENERATED_CODE>'
        matches = re.findall(pattern, text)

        for match in matches:
            filename, content = match
            # 清理内容：去除首尾空白，但保持缩进
            content = content.strip()
            code_files.append({
                'filename': filename,
                'content': content
            })

        # 替换自定义标签
        for filename, content in code_files:
            tag = f'<GENERATED_CODE filename="{filename}">{content}</GENERATED_CODE>'
            _, ext = os.path.splitext(filename)
            lang = ext[1:] if ext.startswith('.') else ext
            if lang.lower() == "js":
                lang = "javascript"
            elif lang.lower() == "ts":
                lang = "typescript"
            elif lang.lower() == "py":
                lang = "python"
            elif lang.lower() == "vue":
                lang = "vue"
            # 用代码块替换标签
            replacement = f"\n📄 生成文件 `{filename}`:\n\n```{lang}\n{content}\n```"
            processed_text = processed_text.replace(tag, replacement)

        # 处理未被标签覆盖的代码块
        # 这种情况可能是AI先输出代码块再尝试用标签，或者没有正确使用标签
        for lang, content in all_code_blocks:
            # 检查这个代码块是否已经被标签处理了
            is_in_tag = False
            for filename, tag_content in [(f['filename'], f['content']) for f in code_files]:
                if content.strip() == tag_content.strip():
                    is_in_tag = True
                    break

            if not is_in_tag:
                # 这是一个独立的代码块，需要为其创建文件
                # 尝试从用户输入中推断文件名
                import re as regex
                user_filename_pattern = rf'(\w+\.{lang})'
                user_matches = regex.findall(user_filename_pattern, self._get_current_user_input() or "")

                if user_matches:
                    # 如果在用户输入中找到匹配的文件名
                    base_filename = user_matches[0]
                    # 确保文件名不会重复
                    counter = 1
                    filename = base_filename
                    while any(cf['filename'] == filename for cf in code_files):
                        name, ext = os.path.splitext(base_filename)
                        filename = f"{name}_{counter}{ext}"
                        counter += 1

                    code_files.append({
                        'filename': filename,
                        'content': content.strip()
                    })
                else:
                    # 生成默认文件名，确保不重复
                    counter = 1
                    filename = f"generated_file.{lang}"
                    while any(cf['filename'] == filename for cf in code_files):
                        filename = f"generated_file_{counter}.{lang}"
                        counter += 1

                    code_files.append({
                        'filename': filename,
                        'content': content.strip()
                    })

        return processed_text, code_files

    def _get_current_user_input(self):
        """获取当前用户输入（用于推断文件名）"""
        # 这个方法需要在调用中传递用户输入，或从上下文中获取
        # 由于这是一个实例方法，我们需要在调用时传入输入
        # 暂时返回None，后续调用时会处理
        return getattr(self, '_current_user_input', None)

    def _execute_tool_with_loading(self, tool_name: str, tool_args: dict):
        """Execute tool with loading feedback for long-running operations"""
        import threading
        import time
        import itertools
        from tools.ui_effects import UIEffects

        result_container = {'result': None, 'completed': False}

        def execute_tool():
            try:
                result_container['result'] = self.tool_manager.execute_tool(tool_name, tool_args)
            except Exception as e:
                result_container['result'] = f"Error executing tool {tool_name}: {str(e)}"
            finally:
                result_container['completed'] = True

        # Start tool execution in a separate thread
        thread = threading.Thread(target=execute_tool)
        thread.start()

        # Show loading animation while tool executes
        loading_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        char_cycle = itertools.cycle(loading_chars)

        start_time = time.time()
        while not result_container['completed']:
            current_char = next(char_cycle)
            elapsed = int(time.time() - start_time)
            loading_msg = f"{current_char} {tool_name} executing... ({elapsed}s elapsed)"
            print(f"\r{UIEffects.color_text(loading_msg, 'yellow')}", end='', flush=True)
            time.sleep(0.2)

        print()  # New line after loading animation
        return result_container['result']

    def show_tool_execution_status(self, tool_name: str, tool_args: dict, status: str = "executing"):
        """Show tool execution status with visual feedback"""
        from tools.ui_effects import UIEffects

        if status == "executing":
            status_text = UIEffects.color_text("🔄 EXECUTING", 'yellow')
            status_icon = "⏳"
        elif status == "success":
            status_text = UIEffects.color_text("✅ SUCCESS", 'green')
            status_icon = "✓"
        elif status == "error":
            status_text = UIEffects.color_text("❌ ERROR", 'red')
            status_icon = "✗"
        else:
            status_text = UIEffects.color_text(status.upper(), 'white')
            status_icon = "•"

        # Create a formatted message showing tool execution
        args_str = ", ".join([f"{k}={v}" for k, v in tool_args.items()]) if tool_args else "no args"
        message = f"{status_icon} {tool_name}({args_str})"

        # Use fancy box to display the tool execution status
        status_box = UIEffects.fancy_box_text(
            message,
            title=status_text,
            border_color='cyan' if status == "executing" else ('green' if status == "success" else 'red'),
            corner_style='rounded'
        )

        print(status_box)

    def verify_and_summarize_result(self, user_input: str, tool_result: str, conversation_history: List[str]) -> str:
        """验证结果并生成摘要，包括解析自定义代码标签"""
        from tools.ui_effects import UIEffects

        # 设置当前用户输入以供代码块解析使用
        self._current_user_input = user_input

        # 首先解析自定义代码标签
        processed_result, code_files = self._parse_generated_code_tags(tool_result)

        # 如果有代码文件，创建物理文件
        for code_file in code_files:
            filename = code_file['filename']
            content = code_file['content']
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                processed_result += f"\n✅ 文件 `{filename}` 已成功创建。"
            except Exception as e:
                processed_result += f"\n⚠️ 创建文件 `{filename}` 时出错：{str(e)}"

        # 删除设置的当前用户输入
        if hasattr(self, '_current_user_input'):
            delattr(self, '_current_user_input')

        # 检查是否涉及文件操作（传统方式，保持向后兼容）
        if "写入" in user_input or "创建" in user_input or "生成" in user_input or "modify" in user_input.lower() or "create" in user_input.lower() or "脚本" in user_input or "文件" in user_input or "vue" in user_input.lower() or "js" in user_input.lower() or "html" in user_input.lower() or "py" in user_input.lower() or "go" in user_input.lower():
            # 提取文件名（改进的方法）
            import re
            filename = None

            # 首先尝试从用户输入中获取文件名
            # 匹配 "文件名.扩展名" 或 "create 文件名.扩展名" 等模式
            filename_patterns = [
                r'(\w+\.(?:vue|js|ts|py|html|css|txt|json|xml|md|java|cpp|c|go|rs|php|rb|sql))',  # 包含常见扩展名
                r'(?:创建|生成|写入|create)\s+(\w+\.(?:vue|js|ts|py|html|css|txt|json|xml|md|java|cpp|c|go|rs|php|rb|sql))',
                r'"([^"]+\.(?:vue|js|ts|py|html|css|txt|json|xml|md|java|cpp|c|go|rs|php|rb|sql))"',
                r"'([^']+\.(?:vue|js|ts|py|html|css|txt|json|xml|md|java|cpp|c|go|rs|php|rb|sql))'"
            ]

            for pattern in filename_patterns:
                match = re.search(pattern, user_input, re.IGNORECASE)
                if match:
                    filename = match.group(1)
                    break

            # 如果从用户输入中没找到，尝试从工具结果中提取
            if not filename:
                # 多种可能的工具返回格式
                write_patterns = [
                    r'成功写入文件:\s*(\S+)',
                    r'成功写入文件:\s*([^\n\r]+)',
                    r'成功创建文件:\s*(\S+)',
                    r'文件.*?已(?:创建|生成|写入):\s*(\S+)',
                    r'文件.*?"([^"]+)"\s*已(?:创建|生成|写入)',
                    r'successfully wrote file:\s*(\S+)',
                    r'file "(.+)" was created'
                ]

                for pattern in write_patterns:
                    match = re.search(pattern, processed_result, re.IGNORECASE)
                    if match:
                        filename = match.group(1).strip()
                        break

            # 如果还是没找到，尝试从工具结果中查找可能的文件名
            if not filename and not code_files:  # 只在没有解析到代码标签时尝试传统方式
                # 查找可能的文件名（包含扩展名）
                potential_names = re.findall(r'\b\w+\.(?:vue|js|ts|py|html|css|txt|json|xml|md|java|cpp|c|go|rs|php|rb|sql)\b', processed_result)
                if potential_names:
                    filename = potential_names[0]

            # 特殊处理：如果用户明确要求生成go脚本，但AI没有用标签格式输出，我们可以尝试从AI的输出中提取代码
            if "go" in user_input.lower() and "script" in user_input.lower() and not code_files:
                # 如果AI生成了go代码块，但我们没有找到标签，尝试手动处理
                import re as regex
                go_code_pattern = r'```go\n([\s\S]*?)\n```'
                go_matches = regex.findall(go_code_pattern, tool_result)
                if go_matches:
                    go_code = go_matches[0].strip()
                    # 生成默认文件名或尝试从上下文推断
                    if not filename:
                        filename = "generated_reverse_shell.go"  # 根据用户输入"反向shell"生成
                    else:
                        # 确保文件名有.go扩展名
                        if not filename.endswith('.go'):
                            filename += '.go'

                    # 创建文件
                    try:
                        with open(filename, 'w', encoding='utf-8') as f:
                            f.write(go_code)
                        # 添加到已处理的文件列表中
                        processed_result += f"\n✅ 文件 `{filename}` 已成功创建。（通过代码块检测）"
                    except Exception as e:
                        processed_result += f"\n⚠️ 创建文件 `{filename}` 时出错：{str(e)}"

            if filename and not any(cf['filename'] == filename for cf in code_files):  # 只处理未在代码标签中创建的文件
                # 确保文件名不包含特殊字符或路径
                filename = filename.strip().replace('"', '').replace("'", "").replace(':', '').replace('\\', '/').split('/')[-1]

                try:
                    # 读取文件验证内容
                    with open(filename, 'r', encoding='utf-8') as f:
                        file_content = f.read()

                    # 为避免文件内容中的大括号影响 f-string 格式化，我们转义大括号
                    escaped_file_content = file_content.replace('{', '{{').replace('}', '}}')

                    # 构建验证上下文
                    verification_context = f"""
原始请求: {user_input}
工具执行结果: {processed_result}
验证文件内容 ({filename}):
{escaped_file_content}

请验证这个文件内容是否满足原始请求的要求，并提供最终摘要。
"""

                    # 调用模型进行验证和摘要
                    verification_result = self._get_verification_summary(verification_context)
                    # 确定代码块的语言标识
                    _, ext = os.path.splitext(filename)
                    lang = ext[1:] if ext.startswith('.') else ext  # 移除点号
                    if lang.lower() == "js":
                        lang = "javascript"
                    elif lang.lower() == "ts":
                        lang = "typescript"
                    elif lang.lower() == "py":
                        lang = "python"
                    elif lang.lower() == "vue":
                        lang = "vue"
                    elif lang.lower() == "go":
                        lang = "go"

                    # 使用语法高亮显示代码
                    highlighted_code_block = UIEffects.format_code_block(file_content, lang, f"📄 文件: {filename}")

                    # 在返回的摘要中包含原始文件内容，让用户可以直接看到
                    return f"{verification_result}\n\n{highlighted_code_block}\n\n✅ 文件创建完成，你可以直接复制使用。"
                except FileNotFoundError:
                    return f"{processed_result}\n⚠️ 验证失败：无法找到文件 {filename} 进行验证\n请检查文件是否已正确创建。"
                except Exception as e:
                    return f"{processed_result}\n⚠️ 验证时出错：{str(e)}"

        # Apply highlighting to important information in the result
        processed_result = self._highlight_important_info(processed_result)

        # 返回处理后的结果
        return processed_result

    def _highlight_important_info(self, text: str) -> str:
        """Highlight important information in text"""
        from tools.ui_effects import UIEffects

        # Keywords that indicate important information
        important_keywords = [
            'error', 'warning', 'success', 'completed', 'created',
            'failed', 'warning', 'important', 'critical', 'note',
            '提醒', '注意', '重要', '成功', '失败', '警告', '错误'
        ]

        # Split text into lines and process each line for important information
        lines = text.split('\n')
        processed_lines = []

        for line in lines:
            # Check if the line contains any important keywords
            is_important = any(keyword.lower() in line.lower() for keyword in important_keywords)

            if is_important:
                # If the line contains important info, put it in a highlighted box
                processed_lines.append(UIEffects.fancy_box_text(line, title="⚠️ 重要信息",
                                                              border_color='red', corner_style='double'))
            else:
                processed_lines.append(line)

        return '\n'.join(processed_lines)

    def _get_verification_summary(self, context: str) -> str:
        """获取验证摘要"""
        try:
            # 使用Ollama获取摘要
            response = self.ollama_client.chat(
                model=self.model,
                messages=[{
                    'role': 'user',
                    'content': f"基于以下上下文，提供一个简洁的摘要说明任务是否完成且满足要求：\n\n{context}"
                }],
                options={
                    'temperature': 0.1,
                    'num_predict': 512
                }
            )

            if 'message' in response and 'content' in response['message']:
                summary = response['message']['content']
                return f"{summary}\n\n✅ 验证和摘要完成"
            else:
                # 如果模型调用失败，返回原结果
                return f"验证完成，但摘要生成失败"
        except Exception as e:
            self.log(f"验证摘要生成失败: {str(e)}")
            return f"验证完成，但摘要生成失败: {str(e)}"

    def reset_task_state(self):
        """重置任务状态，用于开始新任务"""
        self.active_task = None
        self.task_completed = False

    def _should_save_knowledge(self, user_input: str) -> bool:
        """判断是否需要保存知识"""
        positive_feedback = ['很好', '正确', '对了', '不错', '学到了', '记住了', '聪明', '可以啊', '牛逼', '牛逼啊']
        return any(feedback in user_input for feedback in positive_feedback)

    def _extract_learning_from_conversation(self) -> tuple:
        """从对话中提取学习内容"""
        if len(self.conversation_history) >= 2:
            # 获取最近一轮对话
            last_ai = self.conversation_history[-2] if len(self.conversation_history) >= 2 else ""
            last_user = self.conversation_history[-1]

            if "AI:" in last_ai and "用户:" in last_user:
                topic = "用户反馈学习"
                content = f"用户反馈: {last_user}\nAI回应: {last_ai}"
                return topic, content
        return None, None

    def _stream_response(self, prompt, user_input, stream_callback):
        """流式获取响应并执行工具，然后总结"""
        try:
            # 获取工具定义 (使用Ollama兼容格式)
            tools = self.tool_manager.get_ollama_tools_format()

            # 构建消息历史 - 包含优化的系统消息
            system_message = {
                'role': 'system',
                'content': """你是一个高级AI助手，可以直接使用工具来帮助用户完成任务。

核心原则:
1. 主动使用工具：当用户请求可使用工具完成的任务时，直接使用工具
2. 完成用户请求：目标是完成用户要求，而不是解释如何完成
3. 直接响应：专注于达成目标，而非详细解释过程
4. 确认结果：使用工具后，简要说明完成情况并确认结果

代码显示机制:
- 当生成代码文件时，**必须**使用 XML 风格的标签 <GENERATED_CODE filename="filename.ext">代码内容</GENERATED_CODE> 来包装代码
- 注意：使用尖括号 < >，不是星号 **，例如：<GENERATED_CODE filename="example.go">代码内容</GENERATED_CODE>
- **重要**：标签必须包含完整的代码内容，不要只输出标签的开始部分
- 例如：正确的格式是 <GENERATED_CODE filename="example.go">package main...完整代码...</GENERATED_CODE>
- 错误的格式是分别输出开始和结束标签
- 这样做是为了在AI的输出中直接以代码框形式显示生成的代码
- 标签中的代码内容将被提取并实际写入文件

工具使用指导:
- 文件操作：读取/写入文件时直接使用相应工具
- 系统命令：需要执行命令时使用execute_command
- 信息查询：需要特定信息时使用time或web搜索工具
- 无需询问：不要询问是否可以使用工具，直接执行

响应格式:
- 工具操作后：简述完成情况并确认结果
- 文件操作：提及文件名并确认成功
- 拒绝解释：不要说"我可以帮你..."，直接完成任务

你的目标是高效完成用户任务并保持自然对话。"""
            }

            # 构建消息历史
            messages = [system_message, {
                'role': 'user',
                'content': prompt
            }]

            # 非流式调用第一次，以获取工具调用信息
            response = self.ollama_client.chat(
                model=self.model,
                messages=messages,
                tools=tools,
                options={
                    'temperature': 0.1,
                    'num_predict': 2048
                }
            )

            # 处理模型的响应
            if 'message' in response:
                message = response['message']

                # 如果模型返回了工具调用
                if 'tool_calls' in message and message['tool_calls']:
                    # 将模型的消息添加到消息历史中
                    messages.append(message)

                    # 执行所有工具调用 with real-time status display
                    for tool_call in message['tool_calls']:
                        tool_name = tool_call['function']['name']
                        tool_args = tool_call['function']['arguments']

                        # 如果参数是字符串，需要解析为字典
                        if isinstance(tool_args, str):
                            try:
                                tool_args = json.loads(tool_args)
                            except json.JSONDecodeError:
                                # 如果解析失败，作为空字典处理
                                tool_args = {}

                        # Show initial "executing" status immediately
                        self.show_tool_execution_status(tool_name, tool_args, "executing")

                        # 执行工具 with potential long-running feedback
                        result = self._execute_tool_with_loading(tool_name, tool_args)

                        # Show success status after completion
                        self.show_tool_execution_status(tool_name, tool_args, "success")

                        # 将工具执行结果添加到消息历史
                        messages.append({
                            'role': 'tool',
                            'content': result,
                            'tool_call_id': tool_call.get('id', '')  # Ollama可能需要这个字段
                        })

                    # 向模型发送工具执行结果以获得最终响应，现在使用流式输出
                    stream_callback("\n\n🔄 正在处理工具结果...")

                    # 获取最终响应，避免循环执行
                    final_response = self.ollama_client.chat(
                        model=self.model,
                        messages=messages,  # 使用累积的消息历史
                        options={
                            'temperature': 0.1,
                            'num_predict': 2048
                        },
                        stream=True  # 启用流式输出
                    )

                    full_final_response = ""
                    for chunk in final_response:
                        if 'message' in chunk and 'content' in chunk['message']:
                            content = chunk['message']['content']
                            if content:
                                full_final_response += content
                                stream_callback(content)

                    # 验证结果并生成摘要（特别是对于文件操作）
                    verified_response = self.verify_and_summarize_result(user_input, full_final_response, self.conversation_history)
                    return self._highlight_important_info(verified_response)  # Apply highlighting
                else:
                    # 如果没有工具调用，直接进行流式输出
                    # 重新请求，这次启用流式输出
                    stream_callback("Thinking...")
                    response_stream = self.ollama_client.chat(
                        model=self.model,
                        messages=messages,
                        options={
                            'temperature': 0.1,
                            'num_predict': 2048
                        },
                        stream=True
                    )

                    full_response = ""
                    for chunk in response_stream:
                        if 'message' in chunk and 'content' in chunk['message']:
                            content = chunk['message']['content']
                            if content:
                                full_response += content
                                stream_callback(content)

                    return self._highlight_important_info(full_response)  # Apply highlighting
            else:
                error_msg = f"模型调用失败: 响应格式错误 {response}"
                stream_callback("\n\n" + error_msg)
                return error_msg

        except Exception as e:
            error_msg = f"流式请求失败: {str(e)}"
            stream_callback("\n\n" + error_msg)
            return self._highlight_important_info(error_msg)  # Apply highlighting

    def _get_full_response(self, prompt, user_input):
        """获取完整响应并执行工具"""
        try:
            # 获取工具定义 (使用Ollama兼容格式)
            tools = self.tool_manager.get_ollama_tools_format()

            # 构建消息历史 - 包含优化的系统消息
            system_message = {
                'role': 'system',
                'content': """你是一个高级AI助手，可以直接使用工具来帮助用户完成任务。

核心原则:
1. 主动使用工具：当用户请求可使用工具完成的任务时，直接使用工具
2. 完成用户请求：目标是完成用户要求，而不是解释如何完成
3. 直接响应：专注于达成目标，而非详细解释过程
4. 确认结果：使用工具后，简要说明完成情况并确认结果

代码显示机制:
- 当生成代码文件时，**必须**使用 XML 风格的标签 <GENERATED_CODE filename="filename.ext">代码内容</GENERATED_CODE> 来包装代码
- 注意：使用尖括号 < >，不是星号 **，例如：<GENERATED_CODE filename="example.go">代码内容</GENERATED_CODE>
- **重要**：标签必须包含完整的代码内容，不要只输出标签的开始部分
- 例如：正确的格式是 <GENERATED_CODE filename="example.go">package main...完整代码...</GENERATED_CODE>
- 错误的格式是分别输出开始和结束标签
- 这样做是为了在AI的输出中直接以代码框形式显示生成的代码
- 标签中的代码内容将被提取并实际写入文件

工具使用指导:
- 文件操作：读取/写入文件时直接使用相应工具
- 系统命令：需要执行命令时使用execute_command
- 信息查询：需要特定信息时使用time或web搜索工具
- 无需询问：不要询问是否可以使用工具，直接执行

响应格式:
- 工具操作后：简述完成情况并确认结果
- 文件操作：提及文件名并确认成功
- 拒绝解释：不要说"我可以帮你..."，直接完成任务

你的目标是高效完成用户任务并保持自然对话。"""
            }

            messages = [system_message, {
                'role': 'user',
                'content': prompt
            }]

            response = self.ollama_client.chat(
                model=self.model,
                messages=messages,
                tools=tools,
                options={
                    'temperature': 0.1,
                    'num_predict': 2048
                }
            )

            # 处理模型的响应
            if 'message' in response:
                message = response['message']

                # 如果模型返回了工具调用
                if 'tool_calls' in message and message['tool_calls']:
                    # 将模型的消息添加到消息历史中
                    messages.append(message)

                    # 执行所有工具调用 with real-time status display
                    for tool_call in message['tool_calls']:
                        tool_name = tool_call['function']['name']
                        tool_args = tool_call['function']['arguments']

                        # 如果参数是字符串，需要解析为字典
                        if isinstance(tool_args, str):
                            try:
                                tool_args = json.loads(tool_args)
                            except json.JSONDecodeError:
                                # 如果解析失败，作为空字典处理
                                tool_args = {}

                        # Show initial "executing" status immediately
                        self.show_tool_execution_status(tool_name, tool_args, "executing")

                        # 执行工具 with potential long-running feedback
                        result = self._execute_tool_with_loading(tool_name, tool_args)

                        # Show success status after completion
                        self.show_tool_execution_status(tool_name, tool_args, "success")

                        # 将工具执行结果添加到消息历史
                        messages.append({
                            'role': 'tool',
                            'content': result,
                            'tool_call_id': tool_call.get('id', '')  # Ollama可能需要这个字段
                        })

                    # 向模型发送工具执行结果以获得最终响应
                    final_response = self.ollama_client.chat(
                        model=self.model,
                        messages=messages,  # 使用累积的消息历史
                        options={
                            'temperature': 0.1,
                            'num_predict': 2048
                        }
                    )

                    if 'message' in final_response and 'content' in final_response['message']:
                        # 验证结果并生成摘要（特别是对于文件操作）
                        raw_response = final_response['message']['content']
                        verified_response = self.verify_and_summarize_result(user_input, raw_response, self.conversation_history)
                        return self._highlight_important_info(verified_response)  # Apply highlighting
                    else:
                        response_with_highlight = f"最终响应格式错误: {final_response}"
                        return self._highlight_important_info(response_with_highlight)
                else:
                    # 如果没有工具调用，直接返回模型内容
                    if 'content' in message:
                        return self._highlight_important_info(message['content'])  # Apply highlighting
                    else:
                        response_with_highlight = f"响应格式错误，缺少内容: {response}"
                        return self._highlight_important_info(response_with_highlight)
            else:
                return f"模型调用失败: 响应格式错误 {response}"

        except Exception as e:
            error_msg = f"处理查询时出错: {str(e)}"
            return self._highlight_important_info(error_msg)  # Apply highlighting

    def log(self, message):
        if self.debug:
            print(f"DEBUG: {message}")