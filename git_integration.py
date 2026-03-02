"""
Git集成模块
为AI Agent提供Git操作功能
"""

import subprocess
import os
from datetime import datetime
from typing import Dict, List, Optional


class GitIntegration:
    """Git集成类，提供Git操作功能"""
    
    def __init__(self, repo_path: str = '.'):
        self.repo_path = repo_path
        
    def is_git_repo(self) -> bool:
        """检查是否在Git仓库中"""
        try:
            result = subprocess.run(
                ['git', 'rev-parse', '--git-dir'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, subprocess.SubprocessError):
            return False
    
    def git_status(self) -> str:
        """获取Git状态"""
        if not self.is_git_repo():
            return "当前目录不是Git仓库"
        
        try:
            result = subprocess.run(
                ['git', 'status', '--porcelain'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            if result.returncode == 0:
                if result.stdout.strip():
                    return f"Git状态 (未暂存的更改):\n{result.stdout}"
                else:
                    return "工作目录是干净的，没有未提交的更改"
            else:
                return f"Git状态检查失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Git status命令超时"
        except Exception as e:
            return f"Git状态检查错误: {str(e)}"
    
    def git_add_all(self) -> str:
        """添加所有更改到暂存区"""
        if not self.is_git_repo():
            return "当前目录不是Git仓库"
        
        try:
            result = subprocess.run(
                ['git', 'add', '.'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            if result.returncode == 0:
                return "✅ 所有更改已添加到暂存区"
            else:
                return f"❌ Git add失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Git add命令超时"
        except Exception as e:
            return f"Git add错误: {str(e)}"
    
    def git_commit(self, message: str = None) -> str:
        """提交更改"""
        if not self.is_git_repo():
            return "当前目录不是Git仓库"
        
        if not message:
            # 生成自动提交消息
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            message = f"🤖 AI自动提交 - {timestamp}"
        
        try:
            # 检查是否有要提交的内容
            status_result = subprocess.run(
                ['git', 'status', '--porcelain'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            
            if not status_result.stdout.strip():
                return "⚠️  没有要提交的更改"
            
            commit_result = subprocess.run(
                ['git', 'commit', '-m', message], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            
            if commit_result.returncode == 0:
                return f"✅ 已提交更改: {message}"
            else:
                return f"❌ Git提交失败: {commit_result.stderr}"
        except subprocess.TimeoutExpired:
            return "Git commit命令超时"
        except Exception as e:
            return f"Git提交错误: {str(e)}"
    
    def git_pull(self) -> str:
        """拉取远程更改"""
        if not self.is_git_repo():
            return "当前目录不是Git仓库"
        
        try:
            result = subprocess.run(
                ['git', 'pull'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=20
            )
            if result.returncode == 0:
                if "Already up to date" in result.stdout:
                    return "✅ 仓库已是最新"
                else:
                    return f"✅ 已拉取远程更改:\n{result.stdout}"
            else:
                return f"❌ Git pull失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Git pull命令超时"
        except Exception as e:
            return f"Git pull错误: {str(e)}"
    
    def git_push(self) -> str:
        """推送更改到远程仓库"""
        if not self.is_git_repo():
            return "当前目录不是Git仓库"
        
        try:
            result = subprocess.run(
                ['git', 'push'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=20
            )
            if result.returncode == 0:
                return "✅ 已推送更改到远程仓库"
            else:
                return f"❌ Git push失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Git push命令超时"
        except Exception as e:
            return f"Git push错误: {str(e)}"
    
    def git_log(self, limit: int = 5) -> str:
        """获取最近的提交记录"""
        if not self.is_git_repo():
            return "当前目录不是Git仓库"
        
        try:
            result = subprocess.run(
                ['git', 'log', f'-n', str(limit), '--oneline'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            if result.returncode == 0:
                return f"最近{limit}次提交:\n{result.stdout}"
            else:
                return f"Git log失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Git log命令超时"
        except Exception as e:
            return f"Git log错误: {str(e)}"
    
    def git_diff(self) -> str:
        """查看工作区与暂存区的差异"""
        if not self.is_git_repo():
            return "当前目录不是Git仓库"
        
        try:
            result = subprocess.run(
                ['git', 'diff'], 
                cwd=self.repo_path, 
                capture_output=True, 
                text=True, 
                timeout=10
            )
            if result.returncode == 0:
                if result.stdout:
                    return f"工作区差异:\n{result.stdout[:2000]}..." if len(result.stdout) > 2000 else f"工作区差异:\n{result.stdout}"
                else:
                    return "工作区没有差异"
            else:
                return f"Git diff失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return "Git diff命令超时"
        except Exception as e:
            return f"Git diff错误: {str(e)}"


# 单例模式的Git集成实例
git_integration = GitIntegration()


def get_git_status():
    """获取当前Git状态"""
    return git_integration.git_status()


def add_all_and_commit(message: str = None):
    """添加所有更改并提交"""
    result_add = git_integration.git_add_all()
    if "已添加" in result_add or "添加" in result_add:
        result_commit = git_integration.git_commit(message)
        return f"{result_add}\n{result_commit}"
    else:
        return result_add


def git_pull_and_push():
    """拉取并推送更改"""
    result_pull = git_integration.git_pull()
    result_push = git_integration.git_push() if "已是最新" in result_pull or "up to date" in result_pull else "跳过推送，因为需要先处理拉取的更改"
    return f"{result_pull}\n{result_push}"