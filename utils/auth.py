from typing import Dict, Any, Optional
import os
import logging
from datetime import datetime, timedelta
import hashlib

logger = logging.getLogger(__name__)

class AuthManager:
    """Handles authentication and authorization for the NASA Image Explorer"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sessions = {}  # In production, use Redis or database
        self.api_keys = {}  # In production, use database
        
    def generate_api_key(self, user_id: str) -> str:
        """Generate API key for a user"""
        timestamp = str(int(datetime.utcnow().timestamp()))
        raw_key = f"{user_id}_{timestamp}_{self.config['SECRET_KEY']}"
        api_key = hashlib.sha256(raw_key.encode()).hexdigest()
        
        self.api_keys[api_key] = {
            'user_id': user_id,
            'created_at': datetime.utcnow(),
            'last_used': datetime.utcnow(),
            'usage_count': 0,
            'rate_limit': 1000  # requests per hour
        }
        
        return api_key
    
    def validate_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """Validate API key and return user info"""
        if not api_key or api_key not in self.api_keys:
            return None
        
        key_info = self.api_keys[api_key]
        
        # Check rate limiting
        if self._is_rate_limited(key_info):
            return None
        
        # Update usage statistics
        key_info['last_used'] = datetime.utcnow()
        key_info['usage_count'] += 1
        
        return key_info
    
    def _is_rate_limited(self, key_info: Dict[str, Any]) -> bool:
        """Check if API key is rate limited"""
        last_used = key_info.get('last_used', datetime.utcnow())
        time_window = datetime.utcnow() - timedelta(hours=1)
        
        # Reset usage count if outside time window
        if last_used < time_window:
            key_info['usage_count'] = 0
            return False
        
        return key_info['usage_count'] >= key_info['rate_limit']
    
    def create_session(self, user_id: str, expires_in: int = 24) -> str:
        """Create user session"""
        session_id = hashlib.sha256(f"{user_id}_{datetime.utcnow()}_{self.config['SECRET_KEY']}".encode()).hexdigest()
        
        self.sessions[session_id] = {
            'user_id': user_id,
            'created_at': datetime.utcnow(),
            'expires_at': datetime.utcnow() + timedelta(hours=expires_in),
            'last_activity': datetime.utcnow()
        }
        
        return session_id
    
    def validate_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Validate session and return user info"""
        if not session_id or session_id not in self.sessions:
            return None
        
        session_info = self.sessions[session_id]
        
        # Check if session has expired
        if datetime.utcnow() > session_info['expires_at']:
            del self.sessions[session_id]
            return None
        
        # Update last activity
        session_info['last_activity'] = datetime.utcnow()
        
        return session_info
    
    def revoke_session(self, session_id: str) -> bool:
        """Revoke a session"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False
    
    def cleanup_expired_sessions(self):
        """Remove expired sessions"""
        current_time = datetime.utcnow()
        expired_sessions = [
            session_id for session_id, session_info in self.sessions.items()
            if current_time > session_info['expires_at']
        ]
        
        for session_id in expired_sessions:
            del self.sessions[session_id]
        
        logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
    
    def check_permissions(self, user_id: str, resource: str, action: str) -> bool:
        """Check if user has permission for specific action on resource"""
        # In a real application, this would check against a permissions database
        # For now, implement basic permissions
        
        permissions = {
            'upload': ['upload_images', 'process_images'],
            'download': ['download_images'],
            'annotate': ['add_annotations', 'edit_annotations'],
            'admin': ['manage_users', 'view_analytics']
        }
        
        # For demo purposes, allow all actions
        return True
    
    def hash_password(self, password: str) -> str:
        """Hash password using secure method"""
        import bcrypt
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Verify password against hash"""
        import bcrypt
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    def generate_reset_token(self, user_id: str) -> str:
        """Generate password reset token"""
        timestamp = str(int(datetime.utcnow().timestamp()))
        raw_token = f"{user_id}_{timestamp}_{self.config['SECRET_KEY']}"
        token = hashlib.sha256(raw_token.encode()).hexdigest()
        
        # Store token with expiration (in production, use database)
        self.reset_tokens = getattr(self, 'reset_tokens', {})
        self.reset_tokens[token] = {
            'user_id': user_id,
            'expires_at': datetime.utcnow() + timedelta(hours=1)
        }
        
        return token
    
    def validate_reset_token(self, token: str) -> Optional[str]:
        """Validate password reset token and return user_id"""
        reset_tokens = getattr(self, 'reset_tokens', {})
        
        if token not in reset_tokens:
            return None
        
        token_info = reset_tokens[token]
        
        if datetime.utcnow() > token_info['expires_at']:
            del reset_tokens[token]
            return None
        
        return token_info['user_id']
    
    def log_security_event(self, event_type: str, user_id: str = None, details: Dict[str, Any] = None):
        """Log security-related events"""
        log_entry = {
            'event_type': event_type,
            'user_id': user_id,
            'timestamp': datetime.utcnow().isoformat(),
            'details': details or {}
        }
        
        # In production, this would be stored in a security audit log
        logger.info(f"Security event: {log_entry}")

def require_auth(f):
    """Decorator to require authentication for route"""
    from functools import wraps
    from flask import request, jsonify
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Check for API key
        api_key = request.headers.get('X-API-Key')
        if api_key:
            # Validate API key
            # Implementation would validate against auth manager
            pass
        
        # Check for session
        session_id = request.cookies.get('session_id')
        if session_id:
            # Validate session
            # Implementation would validate against auth manager
            pass
        
        # For demo purposes, allow all requests
        return f(*args, **kwargs)
    
    return decorated_function

def require_permission(resource: str, action: str):
    """Decorator to require specific permission"""
    def decorator(f):
        from functools import wraps
        from flask import request, jsonify
        
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Check user permissions
            # Implementation would check against auth manager
            return f(*args, **kwargs)
        
        return decorated_function
    return decorator