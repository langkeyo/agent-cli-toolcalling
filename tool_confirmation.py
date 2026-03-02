"""
Advanced tool confirmation system following Gemini CLI standards
Manages user confirmations for potentially dangerous operations
"""
import json
import os
from typing import Dict, List, Optional, Tuple
from datetime import datetime


class ToolConfirmationManager:
    """Manages tool confirmations following Gemini CLI standards"""
    
    def __init__(self, config_dir: str = "./config"):
        self.config_dir = config_dir
        os.makedirs(config_dir, exist_ok=True)
        self.confirmation_file = os.path.join(config_dir, "confirmations.json")
        self.auto_approve_list = set()  # Tools that have been auto-approved
        self.load_confirmations()
    
    def needs_confirmation(self, tool_name: str, parameters: Dict) -> Tuple[bool, str]:
        """Determine if a tool call needs user confirmation"""
        # Check if tool is in auto-approve list
        if tool_name in self.auto_approve_list:
            return False, "Tool is in auto-approve list"
        
        # Check if user has globally disabled confirmations (yolo mode)
        if os.getenv('GEMINI_CLI_YOLO_MODE', '').lower() in ['true', '1', 'yes']:
            return False, "YOLO mode enabled"
        
        # Define tools that always require confirmation
        always_confirm_tools = {
            'execute_command', 'write_file', 'replace', 'delete_file', 
            'test_python_script'  # Potentially destructive operations
        }
        
        if tool_name in always_confirm_tools:
            reason = self._get_confirmation_reason(tool_name, parameters)
            return True, reason
        
        # Check for dangerous patterns in parameters
        if tool_name == 'execute_command':
            command = parameters.get('command', '').lower()
            dangerous_patterns = [
                'rm ', 'del ', 'rmdir ', 'format ', 'mkfs ', 'dd ', 'shutdown ',
                'reboot ', 'poweroff ', 'kill -9', 'pkill ', 'systemctl stop',
                'docker rmi', 'docker rm', 'docker kill'
            ]
            
            for pattern in dangerous_patterns:
                if pattern in command:
                    return True, f"Dangerous command pattern detected: {pattern}"
        
        # Check for file operations on sensitive paths
        if tool_name in ['write_file', 'replace', 'delete_file']:
            file_path = parameters.get('file_path', '')
            if self._is_sensitive_path(file_path):
                return True, f"Operation on sensitive path: {file_path}"
        
        return False, "No confirmation needed"
    
    def request_confirmation(self, tool_name: str, parameters: Dict) -> bool:
        """Request user confirmation for a tool call"""
        reason = self._get_confirmation_reason(tool_name, parameters)
        
        print(f"\n⚠️  Tool Confirmation Required")
        print(f"Tool: {tool_name}")
        print(f"Reason: {reason}")
        print(f"Parameters: {json.dumps(parameters, indent=2, ensure_ascii=False)}")
        
        while True:
            response = input("\nDo you want to proceed? (y/n/a/c) [y=Yes, n=No, a=Always allow this tool, c=Cancel]: ").lower().strip()
            
            if response in ['y', 'yes', '']:
                return True
            elif response in ['n', 'no']:
                return False
            elif response in ['a', 'always']:
                # Add to auto-approve list
                self.auto_approve_list.add(tool_name)
                self.save_confirmations()
                return True
            elif response in ['c', 'cancel']:
                return False
            else:
                print("Invalid input. Please enter y, n, a, or c.")
    
    def _get_confirmation_reason(self, tool_name: str, parameters: Dict) -> str:
        """Get the reason for confirmation"""
        if tool_name == 'execute_command':
            command = parameters.get('command', '')
            return f"Executing command: '{command}' - may have side effects"
        elif tool_name == 'write_file':
            file_path = parameters.get('file_path', '')
            return f"Writing to file: {file_path} - may overwrite existing content"
        elif tool_name == 'replace':
            file_path = parameters.get('file_path', '')
            return f"Replacing text in file: {file_path} - modifies existing content"
        elif tool_name == 'delete_file':
            file_path = parameters.get('file_path', '')
            return f"Deleting file: {file_path} - operation cannot be undone"
        elif tool_name == 'test_python_script':
            filename = parameters.get('filename', '')
            return f"Testing Python script: {filename} - may execute code"
        else:
            return f"Tool '{tool_name}' requires confirmation for safety"
    
    def _is_sensitive_path(self, file_path: str) -> bool:
        """Check if a path is considered sensitive"""
        if not file_path:
            return False
        
        sensitive_patterns = [
            '/etc/', '/usr/bin/', '/usr/sbin/', '/bin/', '/sbin/',
            'C:\\Windows\\', 'C:\\Program Files\\', 'C:\\Program Files (x86)\\',
            '/root/', '/home/', '/config/', '/system/',
            '.env', 'config.json', 'settings.json', 'mcp.config.json'
        ]
        
        normalized_path = file_path.lower()
        
        for pattern in sensitive_patterns:
            if pattern.lower() in normalized_path:
                return True
        
        return False
    
    def save_confirmations(self):
        """Save confirmation settings to file"""
        confirmations_data = {
            "auto_approve_tools": list(self.auto_approve_list),
            "last_updated": datetime.now().isoformat()
        }
        
        with open(self.confirmation_file, 'w', encoding='utf-8') as f:
            json.dump(confirmations_data, f, indent=2, ensure_ascii=False)
    
    def load_confirmations(self):
        """Load confirmation settings from file"""
        if os.path.exists(self.confirmation_file):
            try:
                with open(self.confirmation_file, 'r', encoding='utf-8') as f:
                    confirmations_data = json.load(f)
                
                if "auto_approve_tools" in confirmations_data:
                    self.auto_approve_list = set(confirmations_data["auto_approve_tools"])
            except Exception as e:
                print(f"Error loading confirmations: {str(e)}")
    
    def reset_auto_approve_list(self):
        """Reset the auto-approve list"""
        self.auto_approve_list.clear()
        self.save_confirmations()
    
    def add_to_auto_approve(self, tool_name: str):
        """Add a tool to the auto-approve list"""
        self.auto_approve_list.add(tool_name)
        self.save_confirmations()
    
    def remove_from_auto_approve(self, tool_name: str):
        """Remove a tool from the auto-approve list"""
        self.auto_approve_list.discard(tool_name)
        self.save_confirmations()
    
    def get_auto_approve_list(self) -> List[str]:
        """Get the list of auto-approved tools"""
        return list(self.auto_approve_list)


class ToolConfirmationState:
    """Keeps track of the current confirmation state"""
    def __init__(self):
        self.yolo_mode = False  # When True, all tools are auto-approved
        self.always_allow_server = set()  # Servers that are always allowed
        self.always_allow_tool = set()  # Specific tools that are always allowed
        self.confirmation_history = []  # Track confirmation decisions
    
    def set_yolo_mode(self, enabled: bool):
        """Enable or disable YOLO mode (auto-approve all)"""
        self.yolo_mode = enabled
        os.environ['GEMINI_CLI_YOLO_MODE'] = str(enabled).lower()
    
    def add_confirmation_record(self, tool_name: str, parameters: Dict, approved: bool, reason: str = ""):
        """Record a confirmation decision"""
        record = {
            "timestamp": datetime.now().isoformat(),
            "tool_name": tool_name,
            "parameters": parameters,
            "approved": approved,
            "reason": reason
        }
        self.confirmation_history.append(record)
        
        # Keep only the last 100 records
        if len(self.confirmation_history) > 100:
            self.confirmation_history = self.confirmation_history[-100:]
    
    def get_confirmation_stats(self) -> Dict:
        """Get statistics about confirmations"""
        total = len(self.confirmation_history)
        approved = sum(1 for r in self.confirmation_history if r['approved'])
        denied = total - approved
        
        return {
            "total_confirmations": total,
            "approved": approved,
            "denied": denied,
            "approval_rate": approved / total if total > 0 else 0
        }