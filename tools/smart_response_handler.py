"""
智能响应处理器
增强Agent处理和响应用户请求的能力
"""

import re
import json
from typing import Dict, Any, List
from datetime import datetime


class SmartResponseHandler:
    """智能响应处理器，提供高级响应处理功能"""
    
    def __init__(self):
        self.response_patterns = {
            'file_generation': {
                'pattern': r'<GENERATED_CODE\s+filename="([^"]+)">([\s\S]*?)</GENERATED_CODE>',
                'handler': self._handle_file_generation
            },
            'task_completion': {
                'pattern': r'(任务完成|完成任务|操作成功|已完成|成功执行)',
                'handler': self._handle_task_completion
            },
            'error_detection': {
                'pattern': r'(错误|失败|异常|出错)',
                'handler': self._handle_error_detection
            }
        }
    
    def process_response(self, response: str, user_input: str = "") -> Dict[str, Any]:
        """
        处理AI响应，提取重要信息并进行智能处理
        """
        processed_result = {
            'original_response': response,
            'extracted_files': [],
            'task_status': 'in_progress',
            'errors_found': [],
            'suggestions': [],
            'processed_response': response
        }
        
        # 检查文件生成标签
        processed_result = self._handle_file_generation(response, processed_result)
        
        # 检查任务完成情况
        processed_result = self._handle_task_completion(response, processed_result)
        
        # 检查错误
        processed_result = self._handle_error_detection(response, processed_result)
        
        # 提供改进建议
        processed_result['suggestions'] = self._generate_suggestions(user_input, response)
        
        return processed_result
    
    def _handle_file_generation(self, response: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """处理文件生成标签"""
        import re
        pattern = r'<GENERATED_CODE\s+filename="([^"]+)">([\s\S]*?)</GENERATED_CODE>'
        matches = re.findall(pattern, response)
        
        for filename, content in matches:
            # 清理内容
            content = content.strip()
            result['extracted_files'].append({
                'filename': filename,
                'content': content
            })
            
            # 从响应中移除原始标签，替换为更友好的格式
            tag = f'<GENERATED_CODE filename="{filename}">{content}</GENERATED_CODE>'
            # 确定语言类型用于语法高亮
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
            elif lang.lower() == "go":
                lang = "go"
            elif lang.lower() == "java":
                lang = "java"
            elif lang.lower() == "html":
                lang = "html"
            elif lang.lower() == "css":
                lang = "css"
            
            replacement = f"\n📄 生成文件 `{filename}`:\n\n```{lang}\n{content}\n```\n✅ 文件 `{filename}` 已根据AI输出生成"
            result['processed_response'] = result['processed_response'].replace(tag, replacement)
        
        return result
    
    def _handle_task_completion(self, response: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """处理任务完成状态"""
        completion_indicators = [
            '任务完成', '完成任务', '操作成功', '已完成', '成功执行',
            '完成！', '搞定', '完成', '成功'
        ]
        
        response_lower = response.lower()
        for indicator in completion_indicators:
            if indicator in response_lower:
                result['task_status'] = 'completed'
                break
        
        return result
    
    def _handle_error_detection(self, response: str, result: Dict[str, Any]) -> Dict[str, Any]:
        """检测响应中的错误"""
        error_indicators = [
            '错误', '失败', '异常', '出错', '无法', '失败了', '问题', '异常'
        ]
        
        response_lower = response.lower()
        for indicator in error_indicators:
            if indicator in response_lower:
                result['errors_found'].append(indicator)
        
        return result
    
    def _generate_suggestions(self, user_input: str, response: str) -> List[str]:
        """根据用户输入和响应生成改进建议"""
        suggestions = []
        
        # 检查用户是否请求了特定类型的文件但未完全满足
        if 'create' in user_input.lower() or '生成' in user_input.lower():
            if 'file' not in response.lower() and '文件' not in response.lower():
                suggestions.append("考虑明确指定文件名和内容格式")
        
        # 检查是否提供了代码但没有生成文件
        if ('```' in response or '代码' in response) and '<GENERATED_CODE' not in response:
            suggestions.append("使用<GENERATED_CODE filename=\"filename.ext\">代码内容</GENERATED_CODE>标签来生成文件")
        
        # 检查是否可以优化响应
        if len(response) > 1000:  # 如果响应很长
            suggestions.append("考虑将长响应分解为多个步骤或文件")
        
        return suggestions
    
    def format_response_for_display(self, processed_result: Dict[str, Any]) -> str:
        """格式化响应以供显示"""
        output = processed_result['processed_response']
        
        # 添加文件创建信息
        if processed_result['extracted_files']:
            output += f"\n\n📝 总计创建了 {len(processed_result['extracted_files'])} 个文件"
        
        # 添加任务状态
        if processed_result['task_status'] == 'completed':
            output += "\n\n✅ 任务完成"
        
        # 添加检测到的错误
        if processed_result['errors_found']:
            output += f"\n⚠️  检测到错误: {', '.join(processed_result['errors_found'])}"
        
        # 添加建议
        if processed_result['suggestions']:
            output += "\n💡 建议: " + "; ".join(processed_result['suggestions'])
        
        return output


class TaskChainProcessor:
    """任务链处理器，支持复杂任务的分步执行"""
    
    def __init__(self):
        self.active_tasks = {}
        self.task_history = []
    
    def start_task_chain(self, task_id: str, description: str, steps: List[Dict[str, Any]]) -> Dict[str, Any]:
        """启动任务链"""
        task = {
            'id': task_id,
            'description': description,
            'steps': steps,
            'current_step': 0,
            'status': 'in_progress',
            'start_time': datetime.now(),
            'results': []
        }
        
        self.active_tasks[task_id] = task
        return task
    
    def execute_next_step(self, task_id: str, step_result: str) -> Dict[str, Any]:
        """执行任务链的下一步"""
        if task_id not in self.active_tasks:
            return {'error': f'任务 {task_id} 不存在'}
        
        task = self.active_tasks[task_id]
        
        # 保存当前步骤结果
        task['results'].append({
            'step': task['current_step'],
            'result': step_result,
            'timestamp': datetime.now()
        })
        
        # 检查是否完成所有步骤
        if task['current_step'] >= len(task['steps']) - 1:
            task['status'] = 'completed'
            task['end_time'] = datetime.now()
            self.task_history.append(self.active_tasks.pop(task_id))
            return {
                'status': 'completed',
                'message': f'任务链 {task_id} 已完成，共执行 {len(task["results"])} 个步骤',
                'results': task['results']
            }
        
        # 移动到下一步
        task['current_step'] += 1
        next_step = task['steps'][task['current_step']]
        
        return {
            'status': 'continue',
            'current_step': task['current_step'],
            'next_step': next_step,
            'results': task['results']
        }
    
    def get_active_task_status(self, task_id: str) -> Dict[str, Any]:
        """获取活动任务状态"""
        if task_id in self.active_tasks:
            task = self.active_tasks[task_id]
            return {
                'id': task['id'],
                'description': task['description'],
                'current_step': task['current_step'],
                'total_steps': len(task['steps']),
                'status': task['status'],
                'progress': f"{task['current_step'] + 1}/{len(task['steps'])}"
            }
        else:
            return {'error': f'任务 {task_id} 不存在'}
    
    def cancel_task(self, task_id: str) -> str:
        """取消任务"""
        if task_id in self.active_tasks:
            task = self.active_tasks.pop(task_id)
            task['status'] = 'cancelled'
            self.task_history.append(task)
            return f'任务 {task_id} 已取消'
        else:
            return f'任务 {task_id} 不存在'


# 全局实例
smart_response_handler = SmartResponseHandler()
task_chain_processor = TaskChainProcessor()