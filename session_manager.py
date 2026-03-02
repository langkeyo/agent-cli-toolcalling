"""
Session management module following Gemini CLI standards
Manages conversation sessions with save, resume, list, and delete functionality
"""
import json
import os
import uuid
import glob
from datetime import datetime
from typing import Dict, List, Optional, Any
import hashlib


class SessionManager:
    """Manages conversation sessions following Gemini CLI standards"""
    
    def __init__(self, session_dir: str = "./sessions"):
        self.session_dir = session_dir
        os.makedirs(session_dir, exist_ok=True)
    
    def create_session(self, initial_context: Optional[Dict] = None) -> str:
        """Create a new session with a unique ID"""
        session_id = str(uuid.uuid4())
        session_data = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "messages": initial_context.get("messages", []) if initial_context else [],
            "metadata": initial_context.get("metadata", {}) if initial_context else {}
        }
        
        self._save_session(session_id, session_data)
        return session_id
    
    def save_session(self, session_id: str, session_data: Dict) -> bool:
        """Save session data to disk"""
        try:
            session_data["updated_at"] = datetime.now().isoformat()
            self._save_session(session_id, session_data)
            return True
        except Exception as e:
            print(f"Error saving session {session_id}: {str(e)}")
            return False
    
    def load_session(self, session_id: str) -> Optional[Dict]:
        """Load session data from disk"""
        try:
            session_path = os.path.join(self.session_dir, f"{session_id}.json")
            if not os.path.exists(session_path):
                return None
            
            with open(session_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading session {session_id}: {str(e)}")
            return None
    
    def list_sessions(self, limit: int = 10) -> List[Dict]:
        """List available sessions with metadata"""
        sessions = []
        session_files = glob.glob(os.path.join(self.session_dir, "*.json"))
        
        for session_file in session_files:
            try:
                with open(session_file, 'r', encoding='utf-8') as f:
                    session_data = json.load(f)
                    sessions.append({
                        'session_id': session_data.get('session_id'),
                        'created_at': session_data.get('created_at'),
                        'updated_at': session_data.get('updated_at'),
                        'message_count': len(session_data.get('messages', [])),
                        'first_message': self._get_first_user_message(session_data.get('messages', []))
                    })
            except:
                continue
        
        # Sort by last updated (newest first)
        sessions.sort(key=lambda x: x['updated_at'], reverse=True)
        return sessions[:limit]
    
    def delete_session(self, session_id: str) -> bool:
        """Delete a session by ID"""
        try:
            session_path = os.path.join(self.session_dir, f"{session_id}.json")
            if os.path.exists(session_path):
                os.remove(session_path)
                return True
            return False
        except Exception as e:
            print(f"Error deleting session {session_id}: {str(e)}")
            return False
    
    def _save_session(self, session_id: str, session_data: Dict) -> None:
        """Internal method to save session data"""
        session_path = os.path.join(self.session_dir, f"{session_id}.json")
        with open(session_path, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)
    
    def _get_first_user_message(self, messages: List[Dict]) -> str:
        """Get the first user message for session identification"""
        for message in messages:
            if message.get('role') == 'user':
                content = message.get('content', '')
                return content[:50] + "..." if len(content) > 50 else content
        return "No user messages"
    
    def add_message_to_session(self, session_id: str, role: str, content: str) -> bool:
        """Add a message to an existing session"""
        try:
            session_data = self.load_session(session_id)
            if not session_data:
                return False
            
            message = {
                "role": role,
                "content": content,
                "timestamp": datetime.now().isoformat()
            }
            
            session_data.get("messages", []).append(message)
            session_data["updated_at"] = datetime.now().isoformat()
            
            self.save_session(session_id, session_data)
            return True
        except Exception as e:
            print(f"Error adding message to session {session_id}: {str(e)}")
            return False
    
    def get_session_history(self, session_id: str) -> List[Dict]:
        """Get full message history for a session"""
        session_data = self.load_session(session_id)
        if session_data:
            return session_data.get("messages", [])
        return []
    
    def get_recent_session(self) -> Optional[str]:
        """Get the most recently updated session ID"""
        sessions = self.list_sessions(limit=1)
        if sessions:
            return sessions[0]['session_id']
        return None