"""
Checkpointing functionality following Gemini CLI standards
Implements file safety checkpoints before potentially destructive operations
"""
import json
import os
import shutil
import zipfile
import tempfile
from datetime import datetime
from typing import Dict, List, Optional, Any
import hashlib


class CheckpointManager:
    """Manages file system checkpoints following Gemini CLI standards"""
    
    def __init__(self, checkpoint_dir: str = "./checkpoints"):
        self.checkpoint_dir = checkpoint_dir
        os.makedirs(checkpoint_dir, exist_ok=True)
        self.checkpoint_log_file = os.path.join(checkpoint_dir, "checkpoint_log.json")
        self.checkpoints = self._load_checkpoint_log()
    
    def create_checkpoint(self, description: str = "Auto-checkpoint", 
                         files_to_checkpoint: Optional[List[str]] = None,
                         include_patterns: Optional[List[str]] = None) -> str:
        """Create a checkpoint of the current project state"""
        checkpoint_id = f"chk_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.md5(description.encode()).hexdigest()[:8]}"
        checkpoint_path = os.path.join(self.checkpoint_dir, checkpoint_id)
        
        os.makedirs(checkpoint_path, exist_ok=True)
        
        # Create metadata
        metadata = {
            "id": checkpoint_id,
            "created_at": datetime.now().isoformat(),
            "description": description,
            "files": [],
            "size": 0
        }
        
        # Copy files to checkpoint
        total_size = 0
        if files_to_checkpoint:
            # Only checkpoint specified files
            for file_path in files_to_checkpoint:
                if os.path.exists(file_path):
                    dest_path = os.path.join(checkpoint_path, "files", os.path.dirname(file_path))
                    os.makedirs(dest_path, exist_ok=True)
                    shutil.copy2(file_path, os.path.join(checkpoint_path, "files", file_path))
                    file_size = os.path.getsize(file_path)
                    metadata["files"].append({
                        "path": file_path,
                        "size": file_size,
                        "sha256": self._get_file_hash(file_path)
                    })
                    total_size += file_size
        else:
            # Default behavior: checkpoint all text files in current directory
            import glob
            if include_patterns:
                patterns = include_patterns
            else:
                patterns = ["*.py", "*.js", "*.ts", "*.json", "*.md", "*.txt", "*.html", "*.css", "*.vue"]
            
            all_files = []
            for pattern in patterns:
                all_files.extend(glob.glob(pattern, recursive=True))
                # Also check subdirectories
                all_files.extend(glob.glob(f"**/{pattern}", recursive=True))
            
            # Remove duplicates
            all_files = list(set(all_files))
            
            for file_path in all_files:
                if os.path.isfile(file_path):
                    dest_path = os.path.join(checkpoint_path, "files", file_path)
                    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                    shutil.copy2(file_path, dest_path)
                    file_size = os.path.getsize(file_path)
                    metadata["files"].append({
                        "path": file_path,
                        "size": file_size,
                        "sha256": self._get_file_hash(file_path)
                    })
                    total_size += file_size
        
        metadata["size"] = total_size
        
        # Save metadata
        metadata_path = os.path.join(checkpoint_path, "metadata.json")
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        # Add to checkpoints log
        self.checkpoints[checkpoint_id] = metadata
        self._save_checkpoint_log()
        
        print(f"✅ Created checkpoint: {checkpoint_id}")
        print(f"   Description: {description}")
        print(f"   Files: {len(metadata['files'])}")
        print(f"   Size: {self._format_size(total_size)}")
        
        return checkpoint_id
    
    def restore_checkpoint(self, checkpoint_id: str, confirm: bool = True) -> bool:
        """Restore project to a previous checkpoint"""
        if checkpoint_id not in self.checkpoints:
            print(f"❌ Checkpoint not found: {checkpoint_id}")
            return False
        
        checkpoint_info = self.checkpoints[checkpoint_id]
        checkpoint_path = os.path.join(self.checkpoint_dir, checkpoint_id)
        
        if confirm:
            print(f"⚠️  Restore Confirmation")
            print(f"Checkpoint: {checkpoint_id}")
            print(f"Created: {checkpoint_info['created_at']}")
            print(f"Description: {checkpoint_info['description']}")
            print(f"Files: {len(checkpoint_info['files'])}")
            print(f"Size: {self._format_size(checkpoint_info['size'])}")
            
            response = input("\nDo you want to restore this checkpoint? This will overwrite current files. (y/N): ").lower().strip()
            if response not in ['y', 'yes']:
                print("Restore cancelled.")
                return False
        
        # Backup current files before restoring
        backup_id = self.create_checkpoint(f"Backup before restore of {checkpoint_id}")
        
        try:
            # Copy files from checkpoint back to project
            checkpoint_files_dir = os.path.join(checkpoint_path, "files")
            if os.path.exists(checkpoint_files_dir):
                for root, dirs, files in os.walk(checkpoint_files_dir):
                    for file in files:
                        src_path = os.path.join(root, file)
                        rel_path = os.path.relpath(src_path, checkpoint_files_dir)
                        dest_path = rel_path  # Copy to original location
                        
                        # Create directory if needed
                        dest_dir = os.path.dirname(dest_path)
                        if dest_dir:
                            os.makedirs(dest_dir, exist_ok=True)
                        
                        # Copy the file
                        shutil.copy2(src_path, dest_path)
                        print(f"  Restored: {dest_path}")
            
            print(f"✅ Successfully restored checkpoint: {checkpoint_id}")
            print(f"   Backup of current state saved as: {backup_id}")
            return True
            
        except Exception as e:
            print(f"❌ Error restoring checkpoint: {str(e)}")
            print(f"⚠️  Your backup is available as: {backup_id}")
            return False
    
    def list_checkpoints(self) -> List[Dict]:
        """List all available checkpoints"""
        return list(self.checkpoints.values())
    
    def delete_checkpoint(self, checkpoint_id: str) -> bool:
        """Delete a checkpoint"""
        if checkpoint_id not in self.checkpoints:
            return False
        
        try:
            checkpoint_path = os.path.join(self.checkpoint_dir, checkpoint_id)
            if os.path.exists(checkpoint_path):
                shutil.rmtree(checkpoint_path)
            
            del self.checkpoints[checkpoint_id]
            self._save_checkpoint_log()
            
            print(f"✅ Deleted checkpoint: {checkpoint_id}")
            return True
        except Exception as e:
            print(f"❌ Error deleting checkpoint {checkpoint_id}: {str(e)}")
            return False
    
    def _load_checkpoint_log(self) -> Dict:
        """Load checkpoint log from file"""
        if os.path.exists(self.checkpoint_log_file):
            try:
                with open(self.checkpoint_log_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading checkpoint log: {str(e)}")
                return {}
        return {}
    
    def _save_checkpoint_log(self):
        """Save checkpoint log to file"""
        try:
            with open(self.checkpoint_log_file, 'w', encoding='utf-8') as f:
                json.dump(self.checkpoints, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving checkpoint log: {str(e)}")
    
    def _get_file_hash(self, file_path: str) -> str:
        """Get SHA256 hash of a file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            # Read file in chunks to handle large files efficiently
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human readable form"""
        if size_bytes == 0:
            return "0B"
        
        size_names = ["B", "KB", "MB", "GB"]
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s} {size_names[i]}"
    
    def get_checkpoint_info(self, checkpoint_id: str) -> Optional[Dict]:
        """Get detailed information about a checkpoint"""
        if checkpoint_id in self.checkpoints:
            checkpoint_path = os.path.join(self.checkpoint_dir, checkpoint_id)
            metadata_path = os.path.join(checkpoint_path, "metadata.json")
            
            if os.path.exists(metadata_path):
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        
        return None
    
    def restore_file_to_checkpoint(self, file_path: str, checkpoint_id: str, confirm: bool = True) -> bool:
        """Restore a single file to its state in a specific checkpoint"""
        checkpoint_info = self.get_checkpoint_info(checkpoint_id)
        if not checkpoint_info:
            print(f"❌ Checkpoint not found: {checkpoint_id}")
            return False
        
        # Find the specific file in the checkpoint
        file_info = None
        for f in checkpoint_info.get("files", []):
            if f["path"] == file_path:
                file_info = f
                break
        
        if not file_info:
            print(f"❌ File not found in checkpoint {checkpoint_id}: {file_path}")
            return False
        
        checkpoint_file_path = os.path.join(self.checkpoint_dir, checkpoint_id, "files", file_path)
        if not os.path.exists(checkpoint_file_path):
            print(f"❌ Checkpoint file does not exist: {checkpoint_file_path}")
            return False
        
        if confirm:
            print(f"⚠️  Restore File Confirmation")
            print(f"File: {file_path}")
            print(f"Checkpoint: {checkpoint_id}")
            print(f"File Size: {self._format_size(file_info['size'])}")
            
            response = input("\nDo you want to restore this file? (y/N): ").lower().strip()
            if response not in ['y', 'yes']:
                print("Restore cancelled.")
                return False
        
        try:
            # Backup current file before restoring
            if os.path.exists(file_path):
                backup_path = f"{file_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(file_path, backup_path)
                print(f"   Backup saved as: {backup_path}")
            
            # Restore the file
            shutil.copy2(checkpoint_file_path, file_path)
            print(f"✅ Successfully restored file: {file_path}")
            return True
            
        except Exception as e:
            print(f"❌ Error restoring file: {str(e)}")
            return False


def create_pre_tool_checkpoint(tool_name: str, parameters: Dict) -> Optional[str]:
    """Create a checkpoint before executing a potentially destructive tool"""
    if tool_name in ['write_file', 'replace', 'delete_file', 'execute_command']:
        # For file operations, check if they affect files in the project
        if tool_name == 'write_file':
            file_path = parameters.get('file_path', '')
            if file_path and os.path.exists(os.path.dirname(file_path) or '.'):
                return CheckpointManager().create_checkpoint(f"Before {tool_name} on {file_path}")
        elif tool_name == 'replace':
            file_path = parameters.get('file_path', '')
            if file_path and os.path.exists(file_path):
                return CheckpointManager().create_checkpoint(f"Before {tool_name} on {file_path}")
        elif tool_name == 'delete_file':
            file_path = parameters.get('file_path', '')
            if file_path and os.path.exists(file_path):
                return CheckpointManager().create_checkpoint(f"Before {tool_name} on {file_path}")
        elif tool_name == 'execute_command':
            # For dangerous commands, always create a checkpoint
            command = parameters.get('command', '').lower()
            if any(pattern in command for pattern in ['rm ', 'mkfs', 'dd ', 'format ']):
                return CheckpointManager().create_checkpoint(f"Before dangerous command: {command}")
    
    return None