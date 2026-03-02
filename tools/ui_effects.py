"""
UI effects module for handling user interface enhancements
like loading animations, colors, and chat box styling
following Gemini CLI standards
"""
import sys
import time
import threading
from typing import Callable, Any
import itertools
import random


class UIEffects:
    """
    UI effects for enhanced user experience following Gemini CLI standards
    """

    # ANSI color codes for terminal colors
    COLORS = {
        'reset': '\033[0m',
        'bold': '\033[1m',
        'dim': '\033[2m',
        'red': '\033[31m',
        'green': '\033[32m',
        'yellow': '\033[33m',
        'blue': '\033[34m',
        'magenta': '\033[35m',
        'cyan': '\033[36m',
        'white': '\033[37m',
        'orange': '\033[38;5;208m',  # Extended color
        'light_blue': '\033[38;5;117m',
        'light_green': '\033[38;5;42m',
        'pink': '\033[38;5;205m',
    }

    @staticmethod
    def color_text(text: str, color: str) -> str:
        """Apply color to text"""
        if color in UIEffects.COLORS:
            return f"{UIEffects.COLORS[color]}{text}{UIEffects.COLORS['reset']}"
        return text

    @staticmethod
    def show_thinking_animation(message: str = "AI正在思考", duration: float = 2.0) -> None:
        """
        Show a thinking animation with custom message
        """
        # Use more engaging animation characters
        animation_chars = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']  # Spinning circle animation

        print(UIEffects.color_text(f"[{message}]", 'cyan'), end="", flush=True)

        # Show animation for the specified duration
        start_time = time.time()
        cycle = itertools.cycle(animation_chars)

        while time.time() - start_time < duration:
            print(f"\r{UIEffects.color_text(f'[{message}] {next(cycle)}', 'cyan')}", end="", flush=True)
            time.sleep(0.1)

        print(f"\r{UIEffects.color_text(f'[{message}] ✅', 'green')}", end="", flush=True)
        print()  # New line after completion

    @staticmethod
    def show_waiting_dots(message: str = "处理中", count: int = 3, delay: float = 0.5) -> None:
        """
        Show a waiting animation with dots
        """
        print(UIEffects.color_text(f"[{message}]", 'yellow'), end="", flush=True)
        for i in range(count):
            print(UIEffects.color_text(".", 'yellow'), end="", flush=True)
            time.sleep(delay)
        print(UIEffects.color_text(" ✅", 'green'))

    @staticmethod
    def format_chat_message(role: str, content: str) -> str:
        """
        Format chat messages with visual styling
        """
        if role.lower() == "user":
            role_icon = UIEffects.color_text("👤 用户", 'blue')
            return f"{role_icon}: {content}"
        elif role.lower() == "assistant" or role.lower() == "ai":
            role_icon = UIEffects.color_text("🤖 AI", 'green')
            return f"{role_icon}: {content}"
        else:
            role_icon = UIEffects.color_text(f"💬 {role}", 'magenta')
            return f"{role_icon}: {content}"

    @classmethod
    def box_text(cls, text: str, title: str = None, color: str = 'white', border_color: str = 'cyan') -> str:
        """
        Format text in a box with borders and colors
        """
        lines = text.split('\n')
        max_len = max(len(line) for line in lines)

        if title:
            max_len = max(max_len, len(title))

        # Create top border with color
        top_border = cls.color_text('┌' + '─' * (max_len + 2) + '┐', border_color)
        bottom_border = cls.color_text('└' + '─' * (max_len + 2) + '┘', border_color)

        # Create middle lines
        middle_lines = []
        if title:
            title_line = f"{cls.color_text('│', border_color)} {cls.color_text(title, 'bold')}{' ' * (max_len - len(title))} {cls.color_text('│', border_color)}"
            middle_lines.append(title_line)
            middle_lines.append(cls.color_text('├' + '─' * (max_len + 2) + '┤', border_color))

        for line in lines:
            padded_line = f"{cls.color_text('│', border_color)} {cls.color_text(line, color)}{' ' * (max_len - len(line))} {cls.color_text('│', border_color)}"
            middle_lines.append(padded_line)

        # Combine all parts
        result = [top_border] + middle_lines + [bottom_border]
        return '\n'.join(result)

    @classmethod
    def fancy_box_text(cls, text: str, title: str = None, color: str = 'white', border_color: str = 'cyan',
                       corner_style: str = 'rounded') -> str:
        """
        Format text in a fancy box with customizable corners
        """
        lines = text.split('\n')
        max_len = max(len(line) for line in lines)

        if title:
            max_len = max(max_len, len(title))

        # Define corner characters based on style
        if corner_style == 'sharp':
            corners = ('┌', '┐', '└', '┘', '├', '┤', '┬', '┴')
        elif corner_style == 'double':
            corners = ('╔', '╗', '╚', '╝', '╠', '╣', '╦', '╩')
        else:  # rounded (default)
            corners = ('╭', '╮', '╰', '╯', '├', '┤', '┬', '┴')

        # Create top border with color
        top_border = cls.color_text(f'{corners[0]}' + '─' * (max_len + 2) + f'{corners[1]}', border_color)
        bottom_border = cls.color_text(f'{corners[2]}' + '─' * (max_len + 2) + f'{corners[3]}', border_color)

        # Create middle lines
        middle_lines = []
        if title:
            title_line = f"{cls.color_text('│', border_color)} {cls.color_text(title, 'bold')}{' ' * (max_len - len(title))} {cls.color_text('│', border_color)}"
            middle_lines.append(title_line)
            middle_lines.append(cls.color_text(f'{corners[4]}' + '─' * (max_len + 2) + f'{corners[5]}', border_color))

        for line in lines:
            padded_line = f"{cls.color_text('│', border_color)} {cls.color_text(line, color)}{' ' * (max_len - len(line))} {cls.color_text('│', border_color)}"
            middle_lines.append(padded_line)

        # Combine all parts
        result = [top_border] + middle_lines + [bottom_border]
        return '\n'.join(result)

    @staticmethod
    def show_progress_bar(percentage: int, title: str = "Progress") -> None:
        """
        Show a progress bar with percentage
        """
        bar_length = 30
        filled_length = int(bar_length * percentage // 100)
        bar = UIEffects.color_text('█' * filled_length, 'green') + UIEffects.color_text('░' * (bar_length - filled_length), 'dim')
        print(f'\r{UIEffects.color_text(title, "cyan")}: |{bar}| {percentage}% ', end='', flush=True)
        if percentage == 100:
            print()  # New line when complete

    @staticmethod
    def animated_text(text: str, speed: float = 0.05, color: str = 'white') -> None:
        """
        Display text character by character with animation
        """
        colored_text = UIEffects.color_text(text, color)
        for char in colored_text:
            print(char, end='', flush=True)
            time.sleep(speed)
        print()  # New line at the end

    @staticmethod
    def highlight_text(text: str, color: str = 'yellow', bg_color: str = None) -> str:
        """
        Highlight text with color
        """
        if bg_color:
            # Note: Background colors would require additional ANSI codes
            # This is a simplified version
            return f"{UIEffects.color_text(text, color)}"
        else:
            return f"{UIEffects.color_text(text, color)}"

    @classmethod
    def dialog_box(cls, message: str, title: str = "Dialog", width: int = 50, color: str = 'white',
                   border_color: str = 'cyan', icon: str = '💬') -> str:
        """
        Create a dialog box with title and message
        """
        # Wrap text to fit within the specified width
        wrapped_lines = cls.wrap_text(message, width - 4)  # Account for padding

        # Calculate max length for box
        max_len = max(len(line) for line in wrapped_lines)
        max_len = min(max_len, width - 4)  # Ensure it doesn't exceed width

        # Create top border
        top_border = cls.color_text(f'╭─ {icon} {title} {"─" * (max_len - len(title) - 2)} ╮', border_color)

        # Create content lines
        content_lines = []
        for line in wrapped_lines:
            padded_line = f"{cls.color_text('│', border_color)} {cls.color_text(line, color):<{max_len}} {cls.color_text('│', border_color)}"
            content_lines.append(padded_line)

        # Create bottom border
        bottom_border = cls.color_text('╰' + '─' * (max_len + 4) + '╯', border_color)

        # Combine all parts
        result = [top_border] + content_lines + [bottom_border]
        return '\n'.join(result)

    @staticmethod
    def wrap_text(text: str, width: int) -> list:
        """
        Simple text wrapping function
        """
        words = text.split()
        lines = []
        current_line = ""

        for word in words:
            if len(current_line + word) <= width:
                current_line += word + " "
            else:
                if current_line:
                    lines.append(current_line.rstrip())
                current_line = word + " "

        if current_line:
            lines.append(current_line.rstrip())

        return lines

    @classmethod
    def syntax_highlight_code(cls, code: str, language: str = 'text') -> str:
        """
        Simple syntax highlighting for code blocks
        """
        # For now, let's implement basic highlighting by language
        lines = code.split('\n')
        highlighted_lines = []

        # Define simple keyword highlighting for popular languages
        lang_keywords = {
            'python': [
                'def', 'class', 'if', 'else', 'elif', 'for', 'while', 'import',
                'from', 'as', 'return', 'yield', 'try', 'except', 'finally',
                'with', 'lambda', 'and', 'or', 'not', 'in', 'is', 'True', 'False',
                'None', 'self', 'print', 'len', 'str', 'int', 'float', 'list',
                'dict', 'tuple', 'set', 'range', 'enumerate', 'zip', 'map', 'filter'
            ],
            'javascript': [
                'function', 'var', 'let', 'const', 'if', 'else', 'for', 'while',
                'do', 'switch', 'case', 'default', 'break', 'continue', 'return',
                'try', 'catch', 'finally', 'throw', 'new', 'this', 'typeof',
                'instanceof', 'true', 'false', 'null', 'undefined', 'console'
            ],
            'go': [
                'package', 'import', 'func', 'var', 'const', 'type', 'struct',
                'interface', 'if', 'else', 'for', 'range', 'switch', 'case',
                'default', 'break', 'continue', 'return', 'defer', 'go', 'select',
                'chan', 'map', 'make', 'new', 'true', 'false', 'nil'
            ],
            'html': [
                '<html>', '<head>', '<title>', '<body>', '<div>', '<span>',
                '<p>', '<a>', '<img>', '<script>', '<style>', '<h1>', '<h2>',
                '<h3>', '<h4>', '<h5>', '<h6>', '<ul>', '<li>', '<ol>',
                '<table>', '<tr>', '<td>', '<th>', '<form>', '<input>', '<button>'
            ]
        }

        # Get keywords for the language
        keywords = lang_keywords.get(language.lower(), [])

        for line in lines:
            highlighted_line = line
            # Highlight keywords
            for keyword in keywords:
                # Only highlight if it's a complete word, not part of another word
                import re
                highlighted_line = re.sub(r'\b' + re.escape(keyword) + r'\b',
                                          cls.color_text(keyword, 'magenta'),
                                          highlighted_line)

            # Highlight strings (simple pattern)
            import re
            highlighted_line = re.sub(r'(".*?"|\'.*?\')',
                                      cls.color_text(r'\g<1>', 'green'),
                                      highlighted_line)

            # Highlight comments (simple pattern)
            if language.lower() in ['python', 'javascript', 'go']:
                highlighted_line = re.sub(r'(#.*|//.*|/\*.*?\*/)',
                                          cls.color_text(r'\g<1>', 'yellow'),
                                          highlighted_line)

            highlighted_lines.append(highlighted_line)

        return '\n'.join(highlighted_lines)

    @classmethod
    def format_code_block(cls, code: str, language: str = 'text', title: str = None) -> str:
        """
        Format a code block with syntax highlighting and borders
        """
        highlighted_code = cls.syntax_highlight_code(code, language)

        # Create a box with the highlighted code
        return cls.fancy_box_text(
            highlighted_code,
            title=title or f"Code ({language})",
            border_color='cyan',
            corner_style='sharp'
        )

    @classmethod
    def popup_notification(cls, message: str, notification_type: str = "info",
                           title: str = "Notification", duration: float = 2.0) -> None:
        """
        Show a pop-up notification with animation
        """
        color_map = {
            "info": "cyan",
            "success": "green",
            "warning": "yellow",
            "error": "red",
            "highlight": "magenta"
        }
        border_color = color_map.get(notification_type, "cyan")

        # Show animated entrance
        print("\n")
        dialog = cls.dialog_box(message, title=title, color=color_map.get(notification_type, "white"),
                               border_color=border_color)
        print(dialog)

        # Optional: pause for duration if needed
        time.sleep(duration)

    @staticmethod
    def pulse_animation(message: str = "Processing", cycles: int = 3) -> None:
        """
        Show a pulsing animation effect
        """
        for i in range(cycles):
            for char in ['.  ', '.. ', '...', ' ..', '  .', '   ']:
                print(f"\r{UIEffects.color_text(message, 'cyan')}{char}", end="", flush=True)
                time.sleep(0.1)
        print(f"\r{UIEffects.color_text(message, 'cyan')} ✅", end="", flush=True)
        print()

    @classmethod
    def loading_bar(cls, message: str = "Loading", max_dots: int = 5, duration: float = 3.0) -> None:
        """
        Show a loading bar with dots that increase and decrease
        """
        start_time = time.time()
        cycle = itertools.cycle(range(max_dots + 1))
        current_cycle = next(cycle)

        print(UIEffects.color_text(f"[{message}]", 'yellow'), end="", flush=True)

        while time.time() - start_time < duration:
            dots = '.' * current_cycle
            print(f"\r{UIEffects.color_text(f'[{message}]{dots}', 'yellow')}", end="", flush=True)
            time.sleep(0.3)
            current_cycle = (current_cycle + 1) % (max_dots + 1)

        print(f"\r{UIEffects.color_text(f'[{message}] ✅', 'green')}", end="", flush=True)
        print()