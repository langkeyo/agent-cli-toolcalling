# agent_cli.py 主入口

import argparse
import json
import os
import sys
import readline

from agent_core import AgentCore


class CommandCompleter:
    """Command completer for CLI commands"""
    def __init__(self):
        # Define available commands for tab completion
        self.commands = [
            '/help', '/quit', '/exit', '/tools', '/clear',
            '/list', '/history', '/save', '/load', '/config',
            '/model', '/debug', '/stream', '/no-stream'
        ]

    def complete(self, text, state):
        """Complete text based on available commands"""
        results = [cmd for cmd in self.commands if cmd.startswith(text)] + [None]
        return results[state]


class AgentCLI:
    def __init__(self):
        self.config = self.load_config()
        self.agent = AgentCore(self.config)
        self.completer = CommandCompleter()

    def load_config(self):
        """加载 MCP 配置"""
        try:
            config_path = os.path.join(os.path.dirname(__file__), 'mcp.config.json')
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.loads(f.read())
        except FileNotFoundError:
            # 如果配置文件不存在，使用默认配置
            return {
                'model': 'qwen3:8b',
                'temperature': 0.1,
                'max_tokens': 4096,
                'knowledge_base_path': './knowledge_base'
            }

    def show_banner(self):
        """Show animated startup banner"""
        from tools.ui_effects import UIEffects

        # Create animated banner
        banner_lines = [
            "╔══════════════════════════════════════╗",
            "║            AI智能体 CLI              ║",
            "║         Gemini CLI Enhanced          ║",
            "║                                      ║",
            "║    🚀 智能 · 高效 · 交互式            ║",
            "╚══════════════════════════════════════╝"
        ]

        # Animate the banner
        for line in banner_lines:
            UIEffects.animated_text(line, speed=0.02, color='cyan')

        # Add some space
        print()

        # Show loading animation
        UIEffects.loading_bar("正在初始化", max_dots=5, duration=1.0)
        print()

    def setup_parser(self):
        parser = argparse.ArgumentParser(
            description='AI智能体命令行工具 (MCP标准版)',
            formatter_class=argparse.RawDescriptionHelpFormatter
        )

        parser.add_argument(
            'query',
            nargs='*',
            help='指令或问题'
        )

        parser.add_argument(
            '--interactive', '-i',
            action='store_true',
            help='交互模式'
        )

        parser.add_argument(
            '--model',
            default=self.config.get('model', 'qwen3:8b'),
            help='指定模型'
        )

        parser.add_argument(
            '--list-tools',
            action='store_true',
            help='列出可用工具'
        )

        # 添加流式输出控制参数
        parser.add_argument(
            '--no-stream',
            action='store_true',
            help='禁用流式输出'
        )

        parser.add_argument('--debug', '-d', action='store_true', help='调试模式')

        return parser

    def setup_completion(self):
        """Setup tab completion for interactive mode"""
        readline.set_completer(self.completer.complete)
        readline.parse_and_bind('tab: complete')

    def run(self):
        # Show banner for interactive mode
        if len(sys.argv) > 1 and ('-i' in sys.argv or '--interactive' in sys.argv):
            self.show_banner()

        parser = self.setup_parser()
        args = parser.parse_args()

        # 更新模型
        self.agent.model = args.model
        self.agent.debug = args.debug

        if args.list_tools:
            self.list_tools()
            return

        # 传递流式输出参数
        stream_enabled = not args.no_stream

        if args.interactive:
            self.interactive_mode(stream=stream_enabled)
        elif args.query:
            query = ' '.join(args.query) # 用空格连接单词
            self.single_query(query, stream=stream_enabled)
        else:
            parser.print_help()

    def list_tools(self):
        """列出所有可用工具"""
        from tools.ui_effects import UIEffects
        tools = self.agent.get_available_tools()

        if tools:
            # Create a formatted list of tools in a box
            tools_info = []
            for tool in tools:
                tools_info.append(f"• {UIEffects.highlight_text(tool['name'], 'green')}: {tool['description']}")

            tools_text = "\n".join(tools_info)
            tools_box = UIEffects.fancy_box_text(
                tools_text,
                title=f"可用工具 ({len(tools)} 个)",
                border_color='cyan',
                corner_style='rounded'
            )
            print(tools_box)
        else:
            print(UIEffects.color_text("❌ 没有可用工具", 'red'))

    def single_query(self, query, stream=True):
        """单词查询"""
        from tools.ui_effects import UIEffects
        print(UIEffects.fancy_box_text(query, title="❓ 问题", border_color='blue'))

        if stream:
            print(UIEffects.color_text("[AI] 回答: ", 'green'), end='', flush=True)
            result = self.agent.process_query(
                query,
                stream_callback=lambda token: print(token, end="", flush=True)
            )
            print() # 换行
            return result
        else:
            UIEffects.show_waiting_dots("处理中")
            result = self.agent.process_query(query)
            result_box = UIEffects.fancy_box_text(result, title="💡 结果", border_color='green')
            print(result_box)
            return result

    def interactive_mode(self, stream=True):
        """交互模式，支持连续任务执行"""
        from tools.ui_effects import UIEffects
        # Setup tab completion
        self.setup_completion()

        # Use fancy dialog box for welcome message
        welcome_msg = UIEffects.dialog_box(
            "AI智能体已就绪，开始交互吧！\n输入 /help 查看可用命令\n使用 Tab 键进行命令补全",
            title="欢迎使用",
            width=50,
            icon="🤖"
        )
        print(welcome_msg)

        if self.agent.debug:
            print(UIEffects.color_text("🔍 调试模式已开启", 'yellow'))

        print(UIEffects.color_text("💡 提示：输入 'help' 查看帮助，'tools' 查看工具列表，'quit' 退出", 'cyan'))
        print(UIEffects.color_text("💡 提示：使用 '/' 开头的命令可享受自动补全功能 (按 Tab 键)", 'cyan'))

        while True:
            try:
                user_input = input(f"\n{UIEffects.color_text('You', 'blue')}: ").strip()

                # Process special slash commands
                if user_input.startswith('/'):
                    self._process_slash_command(user_input)
                    continue

                if user_input.lower() in ['quit', 'exit', '退出']:
                    goodbye_msg = UIEffects.dialog_box("再见！期待下次交流", title="👋", width=30, icon="👋")
                    print(goodbye_msg)
                    break
                elif not user_input:
                    continue
                elif user_input.lower() in ['help', '帮助']:
                    self.show_help()
                elif user_input.lower() in ['tools', '工具']:
                    self.list_tools()
                elif user_input.lower() in ['clear', '清除']:
                    # 清除对话历史
                    self.agent.conversation_history.clear()
                    # 重置任务状态
                    self.agent.reset_task_state()
                    clear_msg = UIEffects.dialog_box("对话历史已清除", title="🚮", width=30, icon="🚮")
                    print(clear_msg)
                else:
                    if stream:
                        # 处理可能的连续任务
                        self._process_with_continuation(user_input, stream_callback=True)
                    else:
                        # 处理可能的连续任务
                        self._process_with_continuation(user_input, stream_callback=False)

            except KeyboardInterrupt:
                goodbye_msg = UIEffects.dialog_box("再见！期待下次交流", title="👋", width=30, icon="👋")
                print(goodbye_msg)
                break
            except Exception as e:
                error_msg = UIEffects.dialog_box(f"发生错误: {str(e)}", title="❌", width=40, icon="❌",
                                                border_color='red')
                print(error_msg)

    def _process_slash_command(self, command):
        """Process special slash commands"""
        cmd = command.lower().strip()

        if cmd in ['/quit', '/exit', '/q']:
            print("👋 再见!")
            exit(0)
        elif cmd in ['/help', '/h']:
            self.show_help()
        elif cmd in ['/tools', '/t']:
            self.list_tools()
        elif cmd in ['/clear', '/c']:
            # 清除对话历史
            self.agent.conversation_history.clear()
            # 重置任务状态
            self.agent.reset_task_state()
            print("🚮 对话历史已清除")
        elif cmd in ['/list']:
            self.list_tools()
        elif cmd.startswith('/model'):
            # Change model command
            parts = cmd.split()
            if len(parts) > 1:
                new_model = parts[1]
                self.agent.model = new_model
                print(f"🔄 模型已更改为: {new_model}")
            else:
                print(f"📊 当前模型: {self.agent.model}")
        elif cmd.startswith('/debug'):
            # Toggle debug mode
            self.agent.debug = not self.agent.debug
            status = "开启" if self.agent.debug else "关闭"
            print(f"🔍 调试模式已 {status}")
        elif cmd.startswith('/stream'):
            # Toggle streaming
            print("💡 流式输出已启用")
        elif cmd in ['/no-stream', '/nostream']:
            print("💡 流式输出已禁用")
        else:
            print(f"❓ 未知命令: {command}")
            print("💡 可用命令: /help, /quit, /tools, /clear, /model, /debug, /stream, /no-stream")

    def pretty_print_result(self, result):
        """美化输出，支持代码高亮"""
        if isinstance(result, dict):
            print(f"✔ 结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
        else:
            print(f"✔ {result}")

    def _process_with_continuation(self, user_input, stream_callback=False):
        """处理任务（使用ollama内置工具功能，无需多步执行）"""
        if stream_callback:
            print("AI: ", end='', flush=True)
            result = self.agent.process_query(
                user_input,
                stream_callback=lambda token: print(token, end="", flush=True)
            )
            print()  # 换行
        else:
            result = self.agent.process_query(user_input)
            print(f"AI: {result}")

    def _should_continue(self, result):
        """判断是否需要继续执行"""
        # 检查结果中是否包含需要继续执行的关键词
        continue_keywords = [
            '继续', '下一步', '需要进一步', '还需要',
            '接下来', '然后', '后续', '进一步'
        ]

        # 检查结果中是否包含完成相关的关键词，如果包含则不应该继续
        completion_keywords = [
            '完成', '结束', 'done', 'finished', '完成!', '结束!', '成功完成', '请确认是否需要进一步的帮助', '请确认是否需要进一步'
        ]

        result_lower = result.lower()

        # 如果结果包含完成关键词但不包含继续关键词，则不继续
        has_completion = any(keyword in result_lower for keyword in completion_keywords)
        has_continue = any(keyword in result_lower for keyword in continue_keywords)

        # 只有当存在继续关键词且不存在完成关键词时才继续
        return has_continue and not has_completion

    def show_help(self):
        from tools.ui_effects import UIEffects
        help_content = """AI智能体使用指南 (增强版):

新特性:
 • 知识库功能 - AI会记住重要信息
 • 连续工具调用 - AI会持续工作直到任务完成
 • 进度指示 - 显示AI正在执行的操作
 • 对话历史 - 保持上下文理解

常用命令:
 • 文件操作: 读/写文件，查看目录
 • 系统命令: 执行终端命令
 • 知识保存: AI会记住重要信息

交互命令:
 • help - 显示帮助
 • tools - 列出工具
 • clear - 清除对话历史
 • quit - 退出

知识库功能:
 • AI会自动保存重要学习内容
 • 支持正反馈学习
 • 单笔记最大容量: 2000字符"""

        help_box = UIEffects.fancy_box_text(
            help_content,
            title="📚 帮助信息",
            border_color='magenta',
            corner_style='rounded'
        )
        print(help_box)

def main():
    try:
        cli = AgentCLI()
        cli.run()
    except Exception as e:
        print(f"[ERROR] 启动失败: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()