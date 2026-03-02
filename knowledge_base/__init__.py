"""
知识库管理模块
处理学习记录的保存和检索
"""

import os
from datetime import datetime


class KnowledgeBase:
    """知识库管理"""

    def __init__(self, base_path='./knowledge_base'):
        self.base_path = base_path
        self.max_note_size = 2000  # 单笔记最大容量
        self.separator = "\n--- NOTE_SEPARATOR ---\n"  # 笔记分隔符

        # 确保知识库目录存在
        os.makedirs(base_path, exist_ok=True)

    def save_learning(self, topic: str, content: str, feedback_type: str = 'positive'):
        """保存学习内容"""
        try:
            # 限制内容长度
            if len(content) > self.max_note_size:
                content = content[:self.max_note_size] + "...(内容过长被截断)"

            note = f"""
# 学习记录 - {topic}
时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
反馈类型: {feedback_type}

## 内容:
{content}

{self.separator}
"""
            # 保存到知识库文件
            kb_file = os.path.join(self.base_path, 'learning_notes.md')
            with open(kb_file, 'w', encoding='utf-8') as f:
                f.write(note)

            return f"已保存学习记录: {topic}"
        except Exception as e:
            return f"保存学习记录失败: {str(e)}"

    def search_knowledge(self, query: str, max_results: int = 3) -> str:
        """搜索相关知识"""
        try:
            kb_file = os.path.join(self.base_path, 'learning_notes.md')
            if not os.path.exists(kb_file):
                return '知识库为空'

            with open(kb_file, 'r', encoding='utf-8') as f:
                content = f.read()

            # 按分隔符分割笔记
            notes = content.split(self.separator)
            relevant_notes = []

            for note in notes:
                if query.lower() in note.lower():
                    relevant_notes.append(note.strip())
                    if len(relevant_notes) >= max_results:
                        break

            if relevant_notes:
                return "相关学习记录:\n" + "\n\n".join(relevant_notes)
            else:
                return f"未找到与 '{query}' 相关的学习记录"
        except Exception as e:
            return f"搜索知识库失败: {str(e)}"