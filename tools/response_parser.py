"""
响应解析模块
负责解析AI响应并执行工具调用
"""

import json
import re
import requests
from typing import Dict, Any, List


class ResponseParser:
    """响应解析器，处理AI响应并执行工具调用"""

    def __init__(self, tool_manager, ollama_url: str = 'http://localhost:11434', model: str = 'qwen3:8b'):
        self.tool_manager = tool_manager
        self.ollama_url = ollama_url
        self.model = model

    def parse_and_execute_tools(self, model_output: str, user_input: str, conversation_history: List[str]) -> str:
        """解析并执行工具调用，支持链式执行"""
        # 添加到对话历史
        conversation_history.append(f"AI: {model_output}")

        # 首先尝试解析结构化响应格式: {"description": "...", "func_json": {...}}
        structured_result = self._parse_structured_response(model_output)
        
        if structured_result:
            self.log(f"找到结构化响应: {structured_result}")
            description = structured_result.get('description', '')
            func_json = structured_result.get('func_json', {})
            
            # 如果func_json是单个工具调用
            if isinstance(func_json, dict) and 'tool' in func_json:
                result = self._parse_and_execute_single_tool_with_description(
                    json.dumps(func_json), user_input, conversation_history, description
                )
                # 检查是否为最终结果，如果是，则添加完成标记
                if self._is_task_complete_from_result(result, model_output):
                    result += "\n\n✅ 任务已成功完成，无需进一步操作。"
                return result
            # 如果func_json是工具调用序列
            elif isinstance(func_json, list):
                result = self._execute_tool_sequence_with_description(
                    func_json, user_input, conversation_history, description
                )
                # 检查是否为最终结果，如果是，则添加完成标记
                if self._is_task_complete_from_result(result, model_output):
                    result += "\n\n✅ 任务已成功完成，无需进一步操作。"
                return result
            else:
                # 如果没有找到结构化响应，使用原有的方法
                tool_sequence = self._extract_tool_sequence(model_output)
                if tool_sequence:
                    self.log(f"找到工具调用序列: {tool_sequence}")
                    result = self._execute_tool_sequence(tool_sequence, user_input, conversation_history)
                    # 检查是否为最终结果，如果是，则添加完成标记
                    if self._is_task_complete_from_result(result, model_output):
                        result += "\n\n✅ 任务已成功完成，无需进一步操作。"
                    return result
                else:
                    # 使用原有的单个工具调用处理方式
                    result = self._parse_and_execute_single_tool(model_output, user_input, conversation_history)
                    # 检查是否为最终结果
                    if self._is_task_complete_from_result(result, model_output):
                        result += "\n\n✅ 任务已成功完成，无需进一步操作。"
                    return result
        else:
            # 如果没有找到结构化响应，使用原有的方法
            tool_sequence = self._extract_tool_sequence(model_output)
            if tool_sequence:
                self.log(f"找到工具调用序列: {tool_sequence}")
                result = self._execute_tool_sequence(tool_sequence, user_input, conversation_history)
                # 检查是否为最终结果，如果是，则添加完成标记
                if self._is_task_complete_from_result(result, model_output):
                    result += "\n\n✅ 任务已成功完成，无需进一步操作。"
                return result
            else:
                # 使用原有的单个工具调用处理方式
                result = self._parse_and_execute_single_tool(model_output, user_input, conversation_history)
                # 检查是否为最终结果
                if self._is_task_complete_from_result(result, model_output):
                    result += "\n\n✅ 任务已成功完成，无需进一步操作。"
                return result

    def _parse_structured_response(self, model_output: str) -> dict:
        """解析结构化响应格式: {"description": "...", "func_json": {...}}"""
        import re
        import json
        
        # 尝试直接解析整个输出为JSON
        try:
            parsed = json.loads(model_output.strip())
            if isinstance(parsed, dict) and 'description' in parsed and 'func_json' in parsed:
                return parsed
        except:
            pass
        
        # 查找代码块中的结构化响应
        json_matches = re.findall(r'```json\s*({.*?})\s*```', model_output, re.DOTALL)
        for match in json_matches:
            try:
                parsed = json.loads(match.strip())
                if isinstance(parsed, dict) and 'description' in parsed and 'func_json' in parsed:
                    return parsed
            except:
                continue
                
        # 尝试查找符合结构的JSON对象
        # 查找包含description和func_json的完整JSON对象
        desc_match = re.search(r'"description"\s*:\s*"[^"]*"', model_output)
        func_match = re.search(r'"func_json"\s*:\s*(\{.*?\}|\[.*?\])', model_output, re.DOTALL)
        
        if desc_match and func_match:
            # 提取两个匹配之间的内容作为一个完整的JSON对象
            desc_start = desc_match.start()
            func_end = func_match.end()
            potential_json = model_output[desc_start:func_end]
            
            # 尝试找到完整的JSON边界
            brace_count = 0
            start_idx = -1
            for i, char in enumerate(potential_json):
                if char == '{':
                    if brace_count == 0:
                        start_idx = i
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0 and start_idx != -1:
                        full_json_str = potential_json[start_idx:i+1]
                        try:
                            parsed = json.loads(full_json_str)
                            if isinstance(parsed, dict) and 'description' in parsed and 'func_json' in parsed:
                                return parsed
                        except:
                            continue
        
        return None

    def _parse_and_execute_single_tool_with_description(self, json_str: str, user_input: str, conversation_history: List[str], description: str) -> str:
        """解析并执行单个工具调用，包含描述信息"""
        try:
            tool_call = json.loads(json_str.strip())
            tool_name = tool_call.get('tool')
            parameters = tool_call.get('parameters', {})

            if not tool_name:
                return "工具调用缺少 'tool' 字段"

            # 验证工具调用
            is_valid, validation_msg = self._validate_tool_call(tool_name, parameters)
            if not is_valid:
                return validation_msg

            # 添加描述信息到对话历史
            if description:
                conversation_history.append(f"AI思路: {description}")

            # 执行对应的工具
            tool_result = self.tool_manager.execute_tool(tool_name, parameters)

            # 检查是否需要继续执行更多工具
            if self._should_continue_execution(tool_name, tool_result, user_input):
                # 将工具结果作为新的输入继续处理
                continuation_result = f"🔧 已执行工具 '{tool_name}':\n{tool_result}\n\n继续处理原始请求: {user_input}"
                conversation_history.append(f"系统: {continuation_result}")

                return continuation_result

            # 任务完成，返回最终结果
            final_result = f"🔧 已执行工具 '{tool_name}':\n{tool_result}\n\n🎉 任务完成!"
            conversation_history.append(f"系统: {final_result}")

            # 由上层AgentCore来处理验证和摘要
            return final_result

        except json.JSONDecodeError as e:
            return f"工具调用JSON解析失败: {str(e)}\n原始输出: {json_str}"
        except Exception as e:
            return f"工具调用执行失败: {str(e)}"

    def _execute_tool_sequence_with_description(self, tool_sequence: list, user_input: str, conversation_history: List[str], description: str) -> str:
        """执行工具调用序列，包含描述信息"""
        results = []

        # 添加描述信息到对话历史
        if description:
            conversation_history.append(f"AI思路: {description}")

        for i, tool_call in enumerate(tool_sequence):
            tool_name = tool_call.get('tool')
            parameters = tool_call.get('parameters', {})

            if not tool_name:
                results.append(f"第{i+1}个工具调用缺少 'tool' 字段")
                continue

            # 验证工具调用
            is_valid, validation_msg = self._validate_tool_call(tool_name, parameters)
            if not is_valid:
                results.append(f"第{i+1}个工具调用被拒绝: {validation_msg}")
                continue

            self.log(f"执行第{i+1}个工具: {tool_name}")
            tool_result = self.tool_manager.execute_tool(tool_name, parameters)
            results.append(f"🔧 执行工具 '{tool_name}':\n{tool_result}")

            # 如果工具执行失败，可能需要中断序列
            if "失败" in tool_result:
                results.append("工具执行失败，中断序列")
                break

        # 返回所有执行结果
        sequence_result = "\n\n".join(results) + f"\n\n[SUCCESS] 工具序列执行完成! (共执行 {len(results)} 个操作)"

        # 将最终结果添加到对话历史
        conversation_history.append(f"系统: {sequence_result}")
        return sequence_result

    def _is_task_complete_from_result(self, result: str, model_output: str) -> bool:
        """根据结果判断任务是否完成"""
        # 检查结果中是否包含成功完成的指示
        success_indicators = [
            "成功写入文件", "执行完成", "任务完成", "完成!", "成功",
            "已完成", "创建成功", "写入成功", "处理完成"
        ]

        # 检查是否包含成功指示词
        has_success = any(indicator in result for indicator in success_indicators)

        # 检查是否包含明确的完成意图
        completion_intents = [
            "完成", "结束", "结束任务", "任务结束", "完成任务", "done", "finished"
        ]

        has_completion_intent = any(intent in model_output.lower() for intent in completion_intents)

        return has_success or has_completion_intent

    def _extract_tool_sequence(self, model_output: str) -> list:
        """提取工具调用序列（JSON数组）"""
        # 查找JSON数组
        seq_match = re.search(r'```json\s*\[(.*?)\]\s*```', model_output, re.DOTALL)
        if seq_match:
            try:
                # 在数组字符串前后添加方括号
                array_str = "[" + seq_match.group(1).strip() + "]"
                # 尝试解析JSON
                parsed = json.loads(array_str)
                if isinstance(parsed, list) and all(isinstance(tool_call, dict) and 'tool' in tool_call for tool_call in parsed):
                    return parsed
            except:
                pass

        # 尝试直接解析JSON数组
        if model_output.strip().startswith('[') and model_output.strip().endswith(']'):
            try:
                parsed = json.loads(model_output.strip())
                if isinstance(parsed, list) and all(isinstance(tool_call, dict) and 'tool' in tool_call for tool_call in parsed):
                    return parsed
            except:
                pass

        return []

    def _execute_tool_sequence(self, tool_sequence: list, user_input: str, conversation_history: List[str]) -> str:
        """执行工具调用序列"""
        results = []

        for i, tool_call in enumerate(tool_sequence):
            tool_name = tool_call.get('tool')
            parameters = tool_call.get('parameters', {})

            if not tool_name:
                results.append(f"第{i+1}个工具调用缺少 'tool' 字段")
                continue

            # 验证工具调用
            is_valid, validation_msg = self._validate_tool_call(tool_name, parameters)
            if not is_valid:
                results.append(f"第{i+1}个工具调用被拒绝: {validation_msg}")
                continue

            self.log(f"执行第{i+1}个工具: {tool_name}")
            tool_result = self.tool_manager.execute_tool(tool_name, parameters)
            results.append(f"🔧 执行工具 '{tool_name}':\n{tool_result}")

            # 如果工具执行失败，可能需要中断序列
            if "失败" in tool_result:
                results.append("工具执行失败，中断序列")
                break

        # 返回所有执行结果
        sequence_result = "\n\n".join(results) + f"\n\n[SUCCESS] 工具序列执行完成! (共执行 {len(results)} 个操作)"

        # 将最终结果添加到对话历史
        conversation_history.append(f"系统: {sequence_result}")
        return sequence_result

    def _parse_and_execute_single_tool(self, model_output: str, user_input: str, conversation_history: List[str]) -> str:
        """解析并执行单个工具调用，支持链式执行"""
        # 使用多种方法提取JSON
        json_str = self._extract_json_from_output(model_output)

        if json_str:
            try:
                tool_call = json.loads(json_str.strip())
                tool_name = tool_call.get('tool')
                parameters = tool_call.get('parameters', {})

                if not tool_name:
                    return "工具调用缺少 'tool' 字段"

                # 验证工具调用
                is_valid, validation_msg = self._validate_tool_call(tool_name, parameters)
                if not is_valid:
                    return validation_msg

                # 执行对应的工具
                tool_result = self.tool_manager.execute_tool(tool_name, parameters)

                # 检查是否需要继续执行更多工具
                if self._should_continue_execution(tool_name, tool_result, user_input):
                    # 将工具结果作为新的输入继续处理
                    continuation_prompt = f"""
工具执行结果:
{tool_result}

原始用户请求: {user_input}

基于以上执行结果，请决定是否需要继续调用其他工具来完成用户请求，或者任务已完成。
"""
                    # 这里需要调用Ollama API获取继续的响应
                    # 为简化，这里直接返回结果，但在实际应用中可以实现递归处理
                    # 将工具结果加入对话历史，以便AI在后续请求中可以看到
                    continuation_result = f"🔧 已执行工具 '{tool_name}':\n{tool_result}\n\n继续处理原始请求: {user_input}"
                    conversation_history.append(f"系统: {continuation_result}")

                    # 注意：在实际实现中，这里应该重新调用AI模型来继续处理
                    # 目前我们返回结果并让上层决定是否继续
                    return continuation_result

                # 任务完成，返回最终结果
                final_result = f"🔧 已执行工具 '{tool_name}':\n{tool_result}\n\n🎉 任务完成!"
                conversation_history.append(f"系统: {final_result}")
                return final_result

            except json.JSONDecodeError as e:
                return f"工具调用JSON解析失败: {str(e)}\n原始输出: {model_output}"
            except Exception as e:
                return f"工具调用执行失败: {str(e)}"
        else:
            return model_output.strip()

    def _extract_json_from_output(self, model_output: str) -> str:
        """从模型输出中提取JSON - 健壮版"""
        # 方法1: 提取代码块中的JSON
        json_match = re.search(r'```json\s*(.*?)\s*```', model_output, re.DOTALL)
        if json_match:
            return json_match.group(1).strip()

        # 方法2: 查找包含tool字段的完整JSON对象
        # 使用更复杂的正则表达式来匹配完整的JSON对象
        tool_pattern = r'(\{[^{}]*(?:\{[^{}]*(?:\{[^{}]*\}[^{}]*)*[^{}]*\}[^{}]*)*[^{}]*\})'
        matches = re.findall(tool_pattern, model_output)
        for match in matches:
            try:
                # 验证是否为有效的JSON
                parsed = json.loads(match.strip())
                if isinstance(parsed, dict) and 'tool' in parsed:
                    return match.strip()
            except:
                continue

        # 方法3: 简单查找包含tool字段的JSON
        tool_match = re.search(r'{\s*"tool"\s*:\s*".*?"\s*.*?}', model_output, re.DOTALL)
        if tool_match:
            potential_json = tool_match.group(0).strip()
            try:
                # 尝试解析和验证
                json.loads(potential_json)
                return potential_json
            except:
                pass

        # 方法4: 尝试找到最可能的JSON对象
        start_idx = -1
        brace_count = 0
        for i, char in enumerate(model_output):
            if char == '{':
                if brace_count == 0:
                    start_idx = i
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0 and start_idx != -1:
                    potential_json = model_output[start_idx:i+1].strip()
                    try:
                        parsed = json.loads(potential_json)
                        if isinstance(parsed, dict) and 'tool' in parsed:
                            return potential_json
                    except:
                        continue

        return ''

    def _should_continue_execution(self, tool_name: str, tool_result: str, original_input: str) -> bool:
        """判断是否需要继续执行工具"""
        # 如果是读取文件，通常需要继续处理（分析内容）
        if tool_name == "read_file" and "失败" not in tool_result:
            # 检查原始请求是否要求修复或修改
            if any(task in original_input for task in ['修复', '纠正', '修改', '改进', '完善']):
                return True
            # 如果文件内容很长，可能需要分析
            if len(tool_result) > 100:
                return True

        # 如果工具执行失败，可能需要重试或使用其他方法
        if "失败" in tool_result or "错误" in tool_result:
            return True

        # 根据原始输入判断任务复杂度
        complex_tasks = ['修复', '纠正', '实现', '创建', '编写', '构建', '分析', '检查', '优化']
        if any(task in original_input for task in complex_tasks):
            return True

        return False

    def _validate_tool_call(self, tool_name: str, parameters: dict) -> tuple[bool, str]:
        """验证工具调用是否安全，特别是检查交互式命令"""
        if tool_name == "execute_command":
            command = parameters.get('command', '')
            # 检查交互式命令
            interactive_commands = ['vue create', 'npm init', 'ssh ', 'login', 'python -i', 'node -i', 'cmd', 'bash', 'zsh', 'git clone']
            if any(cmd in command for cmd in interactive_commands):
                return False, f"工具调用被拒绝：检测到交互式命令 '{command}'，为避免程序挂起，不执行此命令。请手动执行或提供非交互式参数。"

        # 检查是否调用了不存在的工具
        available_tool_names = [tool['name'] for tool in self.tool_manager.get_available_tools()]
        if tool_name not in available_tool_names:
            return False, f"工具调用被拒绝：未知工具 '{tool_name}'。可用工具包括：{', '.join(available_tool_names)}"

        return True, ""

    def log(self, message):
        """日志记录"""
        print(f"DEBUG: {message}")