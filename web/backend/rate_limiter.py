#!/usr/bin/env python3
"""
Rate Limiting - Token Bucket Algorithm
Prevents submission spam and API abuse
"""

import time
from collections import defaultdict
from threading import Lock
from functools import wraps
from flask import request, jsonify, g


class TokenBucket:
    """Token bucket rate limiter"""

    def __init__(self, capacity: int, refill_rate: float):
        """
        Args:
            capacity: Maximum tokens (requests)
            refill_rate: Tokens added per second
        """
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self.last_refill = time.time()
        self.lock = Lock()

    def consume(self, tokens: int = 1) -> bool:
        """
        Try to consume tokens

        Returns:
            True if allowed, False if rate limited
        """
        with self.lock:
            now = time.time()

            # Refill tokens based on time elapsed
            elapsed = now - self.last_refill
            self.tokens = min(
                self.capacity,
                self.tokens + elapsed * self.refill_rate
            )
            self.last_refill = now

            # Try to consume
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True

            return False

    def get_wait_time(self) -> float:
        """Get seconds until next token available"""
        with self.lock:
            if self.tokens >= 1:
                return 0
            return (1 - self.tokens) / self.refill_rate


class RateLimiter:
    """Global rate limiter with per-key buckets"""

    def __init__(self):
        self.buckets = defaultdict(lambda: None)
        self.lock = Lock()

        # Default limits
        self.limits = {
            'submit': (10, 1/60),      # 10 submits per minute
            'api': (60, 1),             # 60 API calls per second
            'login': (5, 1/300),        # 5 login attempts per 5 minutes
            'download': (20, 1/60)      # 20 downloads per minute
        }

    def get_bucket(self, key: str, limit_type: str) -> TokenBucket:
        """Get or create bucket for key"""
        bucket_key = f"{limit_type}:{key}"

        with self.lock:
            if self.buckets[bucket_key] is None:
                capacity, refill_rate = self.limits.get(limit_type, (10, 1/60))
                self.buckets[bucket_key] = TokenBucket(capacity, refill_rate)

            return self.buckets[bucket_key]

    def is_allowed(self, key: str, limit_type: str, tokens: int = 1) -> tuple:
        """
        Check if request is allowed

        Returns:
            (allowed: bool, wait_time: float)
        """
        bucket = self.get_bucket(key, limit_type)

        if bucket.consume(tokens):
            return True, 0

        return False, bucket.get_wait_time()

    def set_limit(self, limit_type: str, capacity: int, refill_per_second: float):
        """Configure a limit type"""
        self.limits[limit_type] = (capacity, refill_per_second)


# Global rate limiter
rate_limiter = RateLimiter()


def get_client_key():
    """Get unique key for client (team_id or IP)"""
    # Prefer team_id from authenticated user
    if hasattr(g, 'user') and g.user:
        return f"team_{g.user['user_id']}"

    # Fallback to IP address
    if request.headers.get('X-Forwarded-For'):
        ip = request.headers['X-Forwarded-For'].split(',')[0].strip()
    else:
        ip = request.remote_addr

    return f"ip_{ip}"


def rate_limit(limit_type: str = 'api', tokens: int = 1):
    """
    Decorator to apply rate limiting

    Args:
        limit_type: Type of limit (submit, api, login, download)
        tokens: Number of tokens to consume (default 1)
    """
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            key = get_client_key()
            allowed, wait_time = rate_limiter.is_allowed(key, limit_type, tokens)

            if not allowed:
                return jsonify({
                    'error': 'Rate limit exceeded',
                    'retry_after': int(wait_time) + 1,
                    'limit_type': limit_type,
                    'message': f'Please wait {int(wait_time) + 1} seconds before retrying'
                }), 429

            return f(*args, **kwargs)

        return wrapped
    return decorator


# Convenience decorators
def rate_limit_submit(f):
    """Rate limit for submissions (10/min)"""
    return rate_limit('submit')(f)


def rate_limit_api(f):
    """Rate limit for general API (60/sec)"""
    return rate_limit('api')(f)


def rate_limit_login(f):
    """Rate limit for login attempts (5/5min)"""
    return rate_limit('login')(f)


def rate_limit_download(f):
    """Rate limit for file downloads (20/min)"""
    return rate_limit('download')(f)
