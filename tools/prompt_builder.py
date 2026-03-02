"""
提示词构建模块
负责构建AI交互的提示词
"""

import json
from typing import Dict, Any


class PromptBuilder:
    """提示词构建器"""

    def __init__(self, knowledge_base, tools_description: str):
        self.knowledge_base = knowledge_base
        self.tools_description = tools_description

    def build_tool_call_prompt(self, user_input: str, context: str ="") -> str:
        """构建工具调用提示，包含对话上下文，支持Ollama工具调用"""
        # 搜索相关知识
        knowledge_context = self.knowledge_base.search_knowledge(user_input)

        # 构建系统提示，告知AI可用的工具 - 使用优化后的提示词
        system_prompt = """你是一个高级AI助手，可以直接使用工具来帮助用户完成任务。

**可用工具**:
{tools_list}

**知识库信息**:
{knowledge_context}

**核心原则**:
1. 主动使用工具：当用户请求可使用工具完成的任务时，直接使用工具
2. 完成用户请求：目标是完成用户要求，而不是解释如何完成
3. 直接响应：专注于达成目标，而非详细解释过程
4. 确认结果：使用工具后，简要说明完成情况并确认结果

**代码显示机制**:
- 当生成代码文件时，**必须**使用 XML 风格的标签 <GENERATED_CODE filename="filename.ext">代码内容</GENERATED_CODE> 来包装代码
- 注意：使用尖括号 < >，不是星号 **，例如：<GENERATED_CODE filename="example.go">代码内容</GENERATED_CODE>
- **重要**：标签必须包含完整的代码内容，不要只输出标签的开始部分
- 例如：正确的格式是 <GENERATED_CODE filename="example.go">package main...完整代码...</GENERATED_CODE>
- 错误的格式是分别输出开始和结束标签
- 这样做是为了在AI的输出中直接以代码框形式显示生成的代码
- 标签中的代码内容将被提取并实际写入文件

**工具使用指导**:
- 文件操作：读取/写入文件时直接使用相应工具
- 系统命令：需要执行命令时使用execute_command
- 信息查询：需要特定信息时使用time或web搜索工具
- 无需询问：不要询问是否可以使用工具，直接执行

**响应格式**:
- 工具操作后：简述完成情况并确认结果
- 文件操作：提及文件名并确认成功
- 拒绝解释：不要说"我可以帮你..."，直接完成任务

你的目标是高效完成用户任务并保持自然对话。"""

        # 如果存在对话上下文，将其包含在提示中
        if context:
            full_prompt = "{}\n\n对话历史:\n{}\n\n用户请求: {}\n\n助手: ".format(
                system_prompt.format(tools_list=self.tools_description, knowledge_context=knowledge_context),
                context,
                user_input
            )
        else:
            full_prompt = "{}\n\n用户请求: {}\n\n助手: ".format(
                system_prompt.format(tools_list=self.tools_description, knowledge_context=knowledge_context),
                user_input
            )

        return full_prompt