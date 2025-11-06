#!/usr/bin/env python3
"""
Enhanced Rate Limiter with Token Bucket Algorithm
Per-team rate limiting with Redis backend (or in-memory fallback)
"""

import time
from typing import Optional, Dict
from functools import wraps
from flask import request, jsonify, g
import os

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class TokenBucket:
    """
    Token bucket rate limiter
    
    Algorithm:
        - Bucket starts with 'capacity' tokens
        - Tokens refill at 'refill_rate' per second
        - Each request consumes 1 token
        - If no tokens available, request is rejected with 429
    """
    
    def __init__(self, capacity: int, refill_rate: float):
        """
        Args:
            capacity: Maximum tokens in bucket (burst allowance)
            refill_rate: Tokens added per second
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
    
    def consume(self, key: str, tokens: int = 1) -> tuple[bool, dict]:
        """
        Attempt to consume tokens
        
        Returns:
            (allowed: bool, info: dict)
        """
        raise NotImplementedError("Use RedisTokenBucket or MemoryTokenBucket")


class RedisTokenBucket(TokenBucket):
    """Redis-backed token bucket (distributed, persistent)"""
    
    def __init__(self, capacity: int, refill_rate: float, redis_url: str = None):
        super().__init__(capacity, refill_rate)
        self.redis_url = redis_url or os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.conn = redis.from_url(self.redis_url)
        self.lua_script = self._load_lua_script()
    
    def _load_lua_script(self):
        """Load Lua script for atomic token bucket operations"""
        script = """
        local key = KEYS[1]
        local capacity = tonumber(ARGV[1])
        local refill_rate = tonumber(ARGV[2])
        local tokens_requested = tonumber(ARGV[3])
        local now = tonumber(ARGV[4])
        
        local bucket = redis.call('HMGET', key, 'tokens', 'last_refill')
        local tokens = tonumber(bucket[1]) or capacity
        local last_refill = tonumber(bucket[2]) or now
        
        -- Calculate tokens to add
        local time_passed = now - last_refill
        local tokens_to_add = time_passed * refill_rate
        tokens = math.min(capacity, tokens + tokens_to_add)
        
        -- Try to consume
        if tokens >= tokens_requested then
            tokens = tokens - tokens_requested
            redis.call('HMSET', key, 'tokens', tokens, 'last_refill', now)
            redis.call('EXPIRE', key, 3600)  -- Expire after 1 hour of inactivity
            return {1, tokens, capacity}  -- Allowed
        else
            redis.call('HMSET', key, 'tokens', tokens, 'last_refill', now)
            redis.call('EXPIRE', key, 3600)
            local retry_after = math.ceil((tokens_requested - tokens) / refill_rate)
            return {0, tokens, capacity, retry_after}  -- Rejected
        end
        """
        return self.conn.register_script(script)
    
    def consume(self, key: str, tokens: int = 1) -> tuple[bool, dict]:
        """Consume tokens using Lua script (atomic)"""
        now = time.time()
        result = self.lua_script(
            keys=[f"rate_limit:{key}"],
            args=[self.capacity, self.refill_rate, tokens, now]
        )
        
        allowed = bool(result[0])
        current_tokens = result[1]
        capacity = result[2]
        retry_after = result[3] if len(result) > 3 else 0
        
        return allowed, {
            'allowed': allowed,
            'remaining': int(current_tokens),
            'capacity': capacity,
            'retry_after': retry_after,
            'reset_at': now + retry_after if not allowed else None
        }


class MemoryTokenBucket(TokenBucket):
    """In-memory token bucket (single process, non-persistent)"""
    
    def __init__(self, capacity: int, refill_rate: float):
        super().__init__(capacity, refill_rate)
        self.buckets: Dict[str, Dict] = {}
    
    def consume(self, key: str, tokens: int = 1) -> tuple[bool, dict]:
        """Consume tokens (not thread-safe!)"""
        now = time.time()
        
        if key not in self.buckets:
            self.buckets[key] = {
                'tokens': self.capacity,
                'last_refill': now
            }
        
        bucket = self.buckets[key]
        
        # Refill tokens
        time_passed = now - bucket['last_refill']
        tokens_to_add = time_passed * self.refill_rate
        bucket['tokens'] = min(self.capacity, bucket['tokens'] + tokens_to_add)
        bucket['last_refill'] = now
        
        # Try to consume
        if bucket['tokens'] >= tokens:
            bucket['tokens'] -= tokens
            return True, {
                'allowed': True,
                'remaining': int(bucket['tokens']),
                'capacity': self.capacity,
                'retry_after': 0,
                'reset_at': None
            }
        else:
            retry_after = (tokens - bucket['tokens']) / self.refill_rate
            return False, {
                'allowed': False,
                'remaining': int(bucket['tokens']),
                'capacity': self.capacity,
                'retry_after': int(retry_after) + 1,
                'reset_at': now + retry_after
            }


class RateLimiter:
    """Rate limiter manager with multiple limits"""
    
    def __init__(self, use_redis: bool = True):
        self.use_redis = use_redis and REDIS_AVAILABLE
        
        # Define rate limits (capacity, refill_rate per second)
        self.limits = {
            'submit': (10, 10/60),      # 10 submits per minute
            'login': (5, 5/300),        # 5 logins per 5 minutes
            'api': (100, 100/60),       # 100 API calls per minute
            'admin': (1000, 1000/60)    # 1000 admin calls per minute
        }
        
        # Create buckets
        self.buckets = {}
        for name, (capacity, refill_rate) in self.limits.items():
            if self.use_redis:
                self.buckets[name] = RedisTokenBucket(capacity, refill_rate)
            else:
                self.buckets[name] = MemoryTokenBucket(capacity, refill_rate)
    
    def check_limit(self, limit_type: str, key: str, tokens: int = 1) -> tuple[bool, dict]:
        """
        Check if request is allowed under rate limit
        
        Args:
            limit_type: Type of limit ('submit', 'login', 'api', 'admin')
            key: Unique identifier (e.g., team_id, ip_address)
            tokens: Number of tokens to consume (default: 1)
        
        Returns:
            (allowed, info)
        """
        bucket = self.buckets.get(limit_type)
        if not bucket:
            # Unknown limit type - allow by default
            return True, {'allowed': True}
        
        full_key = f"{limit_type}:{key}"
        return bucket.consume(full_key, tokens)


# Global rate limiter (initialized by app)
rate_limiter: Optional[RateLimiter] = None


def init_rate_limiter(use_redis: bool = True):
    """Initialize rate limiter"""
    global rate_limiter
    rate_limiter = RateLimiter(use_redis)
    print(f"✅ Rate limiter initialized ({'Redis' if use_redis and REDIS_AVAILABLE else 'Memory'})")
    return rate_limiter


def rate_limit(limit_type: str, get_key=None):
    """
    Decorator to enforce rate limits
    
    Usage:
        @app.route('/api/submit/<challenge>')
        @rate_limit('submit', get_key=lambda: g.user['user_id'])
        def submit_challenge(challenge):
            pass
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not rate_limiter:
                return f(*args, **kwargs)  # Rate limiting disabled
            
            # Determine key
            if callable(get_key):
                key = get_key()
            elif hasattr(g, 'user') and g.user:
                key = str(g.user['user_id'])
            else:
                key = request.remote_addr or 'unknown'
            
            # Check limit
            allowed, info = rate_limiter.check_limit(limit_type, key)
            
            if not allowed:
                response = jsonify({
                    'error': 'Rate limit exceeded',
                    'limit_type': limit_type,
                    'retry_after': info['retry_after'],
                    'reset_at': info['reset_at'],
                    'message': f"Please wait {info['retry_after']} seconds before trying again"
                })
                response.status_code = 429
                response.headers['Retry-After'] = str(info['retry_after'])
                response.headers['X-RateLimit-Limit'] = str(info['capacity'])
                response.headers['X-RateLimit-Remaining'] = str(info['remaining'])
                return response
            
            # Add rate limit info to response headers
            response = f(*args, **kwargs)
            if hasattr(response, 'headers'):
                response.headers['X-RateLimit-Limit'] = str(info['capacity'])
                response.headers['X-RateLimit-Remaining'] = str(info['remaining'])
            
            return response
        
        return wrapped
    return decorator

