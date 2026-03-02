"""
Sandbox module following Gemini CLI standards
Implements security restrictions for file and command operations
"""
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, Optional, List
import re

class SandboxManager:
    """Manages sandboxing for file and command operations following Gemini CLI standards"""
    
    def __init__(self, base_path: str = None):
        self.base_path = base_path or os.getcwd()
        self.sandbox_enabled = os.getenv('GEMINI_SANDBOX', '').lower() in ['true', '1', 'yes', 'docker', 'sandbox-exec']
        self.allowed_paths = [self.base_path]  # Paths where operations are allowed
        self.restricted_commands = [
            'rm', 'del', 'format', 'mkfs', 'dd', 'shutdown', 'reboot', 
            'poweroff', 'kill', 'pkill', 'systemctl', 'docker rmi',
            'docker rm', 'docker kill'
        ]
    
    def is_path_allowed(self, path: str) -> bool:
        """Check if a path is within allowed sandbox boundaries"""
        if not path or not self.sandbox_enabled:
            return True
        
        try:
            path_abs = os.path.abspath(path)
            base_abs = os.path.abspath(self.base_path)
            
            # Check if path is within base path
            return path_abs.startswith(base_abs + os.sep) or path_abs == base_abs
        except:
            return False
    
    def validate_file_operation(self, operation: str, file_path: str) -> tuple[bool, str]:
        """Validate if a file operation is allowed in sandbox"""
        if not self.sandbox_enabled:
            return True, "Sandbox disabled"
        
        if not self.is_path_allowed(file_path):
            return False, f"Operation not allowed: {operation} on {file_path} (outside sandbox)"
        
        # Additional checks based on operation type
        if operation in ['delete', 'write']:
            # Check if trying to modify critical system files
            if self._is_sensitive_path(file_path):
                return False, f"Operation not allowed: {operation} on sensitive path {file_path}"
        
        return True, "Operation allowed"
    
    def validate_command(self, command: str) -> tuple[bool, str]:
        """Validate if a command is allowed in sandbox"""
        if not self.sandbox_enabled:
            return True, "Sandbox disabled"
        
        cmd_lower = command.lower()
        
        # Check for dangerous commands
        for restricted_cmd in self.restricted_commands:
            if restricted_cmd in cmd_lower:
                return False, f"Restricted command: {restricted_cmd}"
        
        # Check for command injection patterns
        dangerous_patterns = [
            r'\|\|', r'&&', r';', r'\$\(.*\)', r'`\w+`', r'eval\s+', r'exec\s+'
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, cmd_lower):
                return False, f"Dangerous command pattern detected: {pattern}"
        
        # Check if command tries to operate outside sandbox
        if 'cd ' in cmd_lower or 'pushd ' in cmd_lower:
            # Extract path from cd command
            cd_match = re.search(r'cd\s+([^\s&|;]+)', cmd_lower)
            if cd_match:
                target_path = cd_match.group(1)
                if target_path.startswith('/') or ':\\' in target_path:  # Absolute path
                    abs_path = os.path.abspath(target_path)
                    if not abs_path.startswith(os.path.abspath(self.base_path)):
                        return False, f"cd command tries to go outside sandbox: {target_path}"
        
        return True, "Command allowed"
    
    def _is_sensitive_path(self, file_path: str) -> bool:
        """Check if a path is considered sensitive"""
        if not file_path:
            return False
        
        sensitive_patterns = [
            '/etc/', '/usr/bin/', '/usr/sbin/', '/bin/', '/sbin/',
            'C:\\Windows\\', 'C:\\Program Files\\', 'C:\\Program Files (x86)\\',
            '/root/', '/home/', '/config/', '/system/',
            '.env', 'config.json', 'settings.json', 'mcp.config.json',
            '/tmp/', '/var/', '/proc/', '/sys/'
        ]
        
        normalized_path = file_path.lower()
        
        for pattern in sensitive_patterns:
            if pattern.lower() in normalized_path:
                return True
        
        return False
    
    def execute_sandboxed_command(self, command: str, directory: str = None, timeout: int = 30) -> Dict[str, Any]:
        """Execute a command with sandbox restrictions"""
        is_allowed, reason = self.validate_command(command)
        if not is_allowed:
            return {
                'command': command,
                'directory': directory or os.getcwd(),
                'stdout': '',
                'stderr': f"Sandbox restriction: {reason}",
                'error': f"Sandbox restriction: {reason}",
                'exit_code': 1,
                'signal': None,
                'background_pids': []
            }
        
        # Execute command in the specified directory or current directory
        exec_dir = directory if directory else os.getcwd()
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=exec_dir
            )
            
            return {
                'command': command,
                'directory': exec_dir,
                'stdout': result.stdout if result.stdout else '(empty)',
                'stderr': result.stderr if result.stderr else '(empty)',
                'error': None,
                'exit_code': result.returncode,
                'signal': None,  # subprocess doesn't return signal info
                'background_pids': []  # Currently not implemented
            }
        except subprocess.TimeoutExpired:
            return {
                'command': command,
                'directory': exec_dir,
                'stdout': '',
                'stderr': 'Command execution timeout',
                'error': 'Command execution timeout',
                'exit_code': -1,
                'signal': None,
                'background_pids': []
            }
        except Exception as e:
            return {
                'command': command,
                'directory': exec_dir,
                'stdout': '',
                'stderr': '',
                'error': str(e),
                'exit_code': -1,
                'signal': None,
                'background_pids': []
            }
    
    def create_project_sandbox(self, project_name: str) -> str:
        """Create a dedicated project directory within the sandbox"""
        project_path = os.path.join(self.base_path, project_name)
        
        # Make sure project name is safe (no path traversal)
        if '..' in project_name or '/' in project_name or '\\' in project_name:
            raise ValueError("Invalid project name: path traversal detected")
        
        os.makedirs(project_path, exist_ok=True)
        self.allowed_paths.append(project_path)
        
        return project_path


# Singleton instance
sandbox_manager = SandboxManager()