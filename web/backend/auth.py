#!/usr/bin/env python3
"""
Authentication & Authorization
JWT-based role system with refresh tokens
"""

import jwt
import bcrypt
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, g
import secrets


class AuthManager:
    """Manage authentication and authorization"""

    def __init__(self, secret_key: str, token_ttl_minutes: int = 60):
        self.secret_key = secret_key
        self.token_ttl = timedelta(minutes=token_ttl_minutes)
        self.refresh_ttl = timedelta(days=7)

    def hash_password(self, password: str) -> str:
        """Hash password securely using bcrypt with salt"""
        # Use bcrypt with 12 rounds (good balance of security and performance)
        salt = bcrypt.gensalt(rounds=12)
        password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)
        return password_hash.decode('utf-8')

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify password against bcrypt hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception:
            return False

    def generate_token(self, user_id: int, role: str, team_name: str = None) -> dict:
        """Generate access and refresh tokens"""
        now = datetime.utcnow()

        # Access token (short-lived)
        access_payload = {
            'user_id': user_id,
            'role': role,
            'team_name': team_name,
            'exp': now + self.token_ttl,
            'iat': now,
            'type': 'access'
        }
        access_token = jwt.encode(access_payload, self.secret_key, algorithm='HS256')

        # Refresh token (long-lived)
        refresh_payload = {
            'user_id': user_id,
            'role': role,
            'exp': now + self.refresh_ttl,
            'iat': now,
            'type': 'refresh'
        }
        refresh_token = jwt.encode(refresh_payload, self.secret_key, algorithm='HS256')

        return {
            'access_token': access_token,
            'refresh_token': refresh_token,
            'expires_in': int(self.token_ttl.total_seconds()),
            'token_type': 'Bearer'
        }

    def verify_token(self, token: str, token_type: str = 'access') -> dict:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=['HS256'])

            if payload.get('type') != token_type:
                return None

            return payload

        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    def refresh_access_token(self, refresh_token: str) -> dict:
        """Generate new access token from refresh token"""
        payload = self.verify_token(refresh_token, token_type='refresh')

        if not payload:
            return None

        # Issue new access token
        return self.generate_token(
            payload['user_id'],
            payload['role'],
            payload.get('team_name')
        )


# Global auth manager (initialized by app)
auth_manager = None


def init_auth(secret_key: str, token_ttl: int = 60):
    """Initialize authentication system"""
    global auth_manager
    auth_manager = AuthManager(secret_key, token_ttl)


def get_token_from_request():
    """Extract token from request headers or query params"""
    # Check Authorization header
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('Bearer '):
        return auth_header[7:]

    # Check query parameter (for admin URLs)
    return request.args.get('token') or request.form.get('token')


def authenticate_request():
    """Middleware to authenticate request and populate g.user"""
    token = get_token_from_request()

    if not token:
        return None

    # Verify JWT
    payload = auth_manager.verify_token(token)

    if payload:
        g.user = {
            'user_id': payload['user_id'],
            'role': payload['role'],
            'team_name': payload.get('team_name')
        }
        return g.user

    return None


def require_auth(*allowed_roles):
    """Decorator to require authentication with specific roles"""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            user = authenticate_request()

            if not user:
                return jsonify({'error': 'Authentication required'}), 401

            if allowed_roles and user['role'] not in allowed_roles:
                return jsonify({
                    'error': 'Forbidden',
                    'required_roles': list(allowed_roles),
                    'your_role': user['role']
                }), 403

            return f(*args, **kwargs)

        return wrapped
    return decorator


def require_role(*roles):
    """Alias for require_auth for clarity"""
    return require_auth(*roles)


def optional_auth(f):
    """Decorator to optionally authenticate (doesn't fail if no token)"""
    @wraps(f)
    def wrapped(*args, **kwargs):
        authenticate_request()  # Populates g.user if token present
        return f(*args, **kwargs)

    return wrapped


# Role definitions
ROLE_ADMIN = 'admin'
ROLE_JUDGE = 'judge'
ROLE_PLAYER = 'player'

ALL_ROLES = [ROLE_ADMIN, ROLE_JUDGE, ROLE_PLAYER]
