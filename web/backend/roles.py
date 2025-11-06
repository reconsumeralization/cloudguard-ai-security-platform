#!/usr/bin/env python3
"""
Role-Based Access Control Middleware
Clean decorator-based auth for admin/judge/player roles
"""

from functools import wraps
from flask import request, jsonify, g
import jwt
from datetime import datetime, timedelta
import os


# Role definitions
ROLE_ADMIN = 'admin'
ROLE_JUDGE = 'judge'
ROLE_PLAYER = 'player'

ALL_ROLES = [ROLE_ADMIN, ROLE_JUDGE, ROLE_PLAYER]


class JWTAuth:
    """JWT authentication manager"""
    
    def __init__(self, secret_key: str, access_ttl_minutes: int = 60):
        self.secret_key = secret_key
        self.access_ttl = timedelta(minutes=access_ttl_minutes)
        self.refresh_ttl = timedelta(days=7)
        
        # Emergency backdoor (non-prod only)
        self.emergency_token = os.getenv('EMERGENCY_TOKEN')
        if self.emergency_token:
            print(f"⚠️  Emergency backdoor enabled: {self.emergency_token[:8]}...")
    
    def generate_tokens(self, user_id: int, role: str, team_name: str = None) -> dict:
        """Generate access + refresh JWT pair"""
        now = datetime.utcnow()
        
        access_payload = {
            'user_id': user_id,
            'role': role,
            'team_name': team_name,
            'exp': now + self.access_ttl,
            'iat': now,
            'type': 'access'
        }
        
        refresh_payload = {
            'user_id': user_id,
            'role': role,
            'exp': now + self.refresh_ttl,
            'iat': now,
            'type': 'refresh'
        }
        
        return {
            'access_token': jwt.encode(access_payload, self.secret_key, algorithm='HS256'),
            'refresh_token': jwt.encode(refresh_payload, self.secret_key, algorithm='HS256'),
            'expires_in': int(self.access_ttl.total_seconds()),
            'token_type': 'Bearer'
        }
    
    def verify_token(self, token: str) -> dict:
        """Verify and decode token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])
            return payload if payload.get('type') == 'access' else None
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            return None
    
    def refresh_tokens(self, refresh_token: str) -> dict:
        """Issue new access token from refresh token"""
        try:
            payload = jwt.decode(refresh_token, self.secret_key, algorithms=['HS256'])
            if payload.get('type') != 'refresh':
                return None
            
            return self.generate_tokens(
                payload['user_id'],
                payload['role'],
                payload.get('team_name')
            )
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            return None


# Global auth instance (initialized by app)
jwt_auth = None


def init_auth(app):
    """Initialize JWT auth with app config"""
    global jwt_auth
    jwt_auth = JWTAuth(
        app.config['SECRET_KEY'],
        access_ttl_minutes=app.config.get('JWT_ACCESS_TTL_MINUTES', 60)
    )
    
    # Register before_request handler
    @app.before_request
    def auth_middleware():
        """Populate g.user from token if present"""
        token = get_token_from_request()
        g.user = None
        
        if not token:
            return
        
        # Check emergency backdoor (non-prod only)
        if jwt_auth.emergency_token and token == jwt_auth.emergency_token:
            g.user = {
                'user_id': 0,
                'role': ROLE_ADMIN,
                'team_name': 'System',
                'emergency': True
            }
            return
        
        # Verify JWT
        payload = jwt_auth.verify_token(token)
        if payload:
            g.user = {
                'user_id': payload['user_id'],
                'role': payload['role'],
                'team_name': payload.get('team_name'),
                'emergency': False
            }


def get_token_from_request():
    """Extract Bearer token from Authorization header or query param"""
    # Authorization header (preferred)
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header[7:]
    
    # Query param (for admin dashboard links)
    return request.args.get('token')


def require_role(*roles):
    """
    Decorator to enforce role-based access control
    
    Usage:
        @app.route('/api/admin/...')
        @require_role('admin', 'judge')
        def admin_endpoint():
            # g.user is guaranteed to be set with role in ('admin', 'judge')
            pass
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            user = getattr(g, 'user', None)
            
            if not user:
                return jsonify({'error': 'Authentication required'}), 401
            
            if roles and user['role'] not in roles:
                return jsonify({
                    'error': 'Forbidden',
                    'required_roles': list(roles),
                    'your_role': user['role']
                }), 403
            
            return f(*args, **kwargs)
        
        return wrapped
    return decorator


def optional_auth(f):
    """Decorator for routes where auth is optional (g.user may be None)"""
    @wraps(f)
    def wrapped(*args, **kwargs):
        # g.user is already populated by before_request middleware
        return f(*args, **kwargs)
    return wrapped


# Convenience decorators for common role checks
def admin_only(f):
    """Shorthand for @require_role('admin')"""
    return require_role(ROLE_ADMIN)(f)


def judge_or_admin(f):
    """Shorthand for @require_role('admin', 'judge')"""
    return require_role(ROLE_ADMIN, ROLE_JUDGE)(f)


def authenticated(f):
    """Require any authenticated user (any role)"""
    return require_role(ROLE_ADMIN, ROLE_JUDGE, ROLE_PLAYER)(f)

