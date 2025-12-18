"""
Authentication and authorization module for FastAPI endpoints.

Implements API key authentication, JWT validation, and security middleware.
"""

import hashlib
import hmac
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
try:
    import jwt
except ImportError:
    jwt = None
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
try:
    import redis.asyncio as redis
except ImportError:
    redis = None

from ..core.config import get_settings


class AuthenticationError(Exception):
    """Custom authentication error."""
    pass


class RateLimitExceeded(Exception):
    """Rate limit exceeded error."""
    pass


class APIKeyManager:
    """
    Manages API key validation and rate limiting.
    
    Supports both static API keys and Redis-backed dynamic keys with rate limiting.
    """
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        """
        Initialize API key manager.
        
        Args:
            redis_client: Optional Redis client for rate limiting and key storage
        """
        self.redis_client = redis_client
        self.settings = get_settings()
        
        # Static API keys for development (should be moved to database in production)
        self._static_keys: Dict[str, Dict[str, any]] = {
            "dev-key-12345": {
                "name": "Development Key",
                "rate_limit": 100,  # requests per minute
                "permissions": ["extract", "status", "stream"],
                "created_at": datetime.utcnow(),
                "active": True
            }
        }
    
    async def validate_api_key(self, api_key: str) -> Dict[str, any]:
        """
        Validate API key and return key information.
        
        Args:
            api_key: API key to validate
            
        Returns:
            Dictionary containing key information and permissions
            
        Raises:
            AuthenticationError: If key is invalid or inactive
        """
        if not api_key:
            raise AuthenticationError("API key is required")
        
        # Check static keys first (for development)
        if api_key in self._static_keys:
            key_info = self._static_keys[api_key]
            if not key_info.get("active", False):
                raise AuthenticationError("API key is inactive")
            return key_info
        
        # Check Redis-backed keys if available
        if self.redis_client:
            try:
                key_data = await self.redis_client.hgetall(f"api_key:{api_key}")
                if key_data:
                    # Convert bytes to strings
                    key_info = {k.decode(): v.decode() for k, v in key_data.items()}
                    
                    if key_info.get("active") != "true":
                        raise AuthenticationError("API key is inactive")
                    
                    return {
                        "name": key_info.get("name", "Unknown"),
                        "rate_limit": int(key_info.get("rate_limit", 60)),
                        "permissions": key_info.get("permissions", "").split(","),
                        "active": True
                    }
            except Exception as e:
                # Log error but don't fail authentication if Redis is down
                print(f"Redis error during API key validation: {e}")
        
        raise AuthenticationError("Invalid API key")
    
    async def check_rate_limit(self, api_key: str, endpoint: str) -> bool:
        """
        Check if API key has exceeded rate limit for endpoint.
        
        Args:
            api_key: API key to check
            endpoint: Endpoint being accessed
            
        Returns:
            True if within rate limit, False otherwise
            
        Raises:
            RateLimitExceeded: If rate limit is exceeded
        """
        if not self.redis_client:
            # No rate limiting without Redis
            return True
        
        try:
            # Get key info for rate limit
            key_info = await self.validate_api_key(api_key)
            rate_limit = key_info.get("rate_limit", 60)
            
            # Create rate limit key
            rate_key = f"rate_limit:{api_key}:{endpoint}"
            current_time = int(time.time())
            window_start = current_time - 60  # 1-minute window
            
            # Use Redis sorted set for sliding window rate limiting
            pipe = self.redis_client.pipeline()
            
            # Remove old entries
            pipe.zremrangebyscore(rate_key, 0, window_start)
            
            # Count current requests
            pipe.zcard(rate_key)
            
            # Add current request
            pipe.zadd(rate_key, {str(current_time): current_time})
            
            # Set expiration
            pipe.expire(rate_key, 60)
            
            results = await pipe.execute()
            current_count = results[1]
            
            if current_count >= rate_limit:
                raise RateLimitExceeded(
                    f"Rate limit exceeded: {current_count}/{rate_limit} requests per minute"
                )
            
            return True
            
        except RateLimitExceeded:
            raise
        except Exception as e:
            # Log error but don't fail if Redis is down
            print(f"Redis error during rate limiting: {e}")
            return True
    
    async def get_rate_limit_info(self, api_key: str, endpoint: str) -> Dict[str, int]:
        """
        Get current rate limit information for API key and endpoint.
        
        Args:
            api_key: API key to check
            endpoint: Endpoint being accessed
            
        Returns:
            Dictionary with rate limit information
        """
        if not self.redis_client:
            return {"limit": 60, "remaining": 60, "reset_time": int(time.time()) + 60}
        
        try:
            key_info = await self.validate_api_key(api_key)
            rate_limit = key_info.get("rate_limit", 60)
            
            rate_key = f"rate_limit:{api_key}:{endpoint}"
            current_time = int(time.time())
            window_start = current_time - 60
            
            # Count current requests in window
            await self.redis_client.zremrangebyscore(rate_key, 0, window_start)
            current_count = await self.redis_client.zcard(rate_key)
            
            return {
                "limit": rate_limit,
                "remaining": max(0, rate_limit - current_count),
                "reset_time": current_time + 60
            }
            
        except Exception as e:
            print(f"Error getting rate limit info: {e}")
            return {"limit": 60, "remaining": 60, "reset_time": int(time.time()) + 60}


class JWTManager:
    """
    JWT token management for authentication.
    
    Handles token creation, validation, and refresh.
    """
    
    def __init__(self):
        """Initialize JWT manager."""
        self.settings = get_settings()
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_days = 7
    
    def create_access_token(
        self,
        data: Dict[str, any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """
        Create JWT access token.
        
        Args:
            data: Data to encode in token
            expires_delta: Optional custom expiration time
            
        Returns:
            Encoded JWT token
        """
        if jwt is None:
            raise RuntimeError("PyJWT not installed")
            
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        
        to_encode.update({"exp": expire, "type": "access"})
        
        return jwt.encode(
            to_encode,
            self.settings.secret_key,
            algorithm=self.algorithm
        )
    
    def create_refresh_token(self, data: Dict[str, any]) -> str:
        """
        Create JWT refresh token.
        
        Args:
            data: Data to encode in token
            
        Returns:
            Encoded JWT refresh token
        """
        if jwt is None:
            raise RuntimeError("PyJWT not installed")
            
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)
        
        to_encode.update({"exp": expire, "type": "refresh"})
        
        return jwt.encode(
            to_encode,
            self.settings.secret_key,
            algorithm=self.algorithm
        )
    
    def verify_token(self, token: str, token_type: str = "access") -> Dict[str, any]:
        """
        Verify and decode JWT token.
        
        Args:
            token: JWT token to verify
            token_type: Expected token type ("access" or "refresh")
            
        Returns:
            Decoded token payload
            
        Raises:
            AuthenticationError: If token is invalid or expired
        """
        if jwt is None:
            raise RuntimeError("PyJWT not installed")
            
        try:
            payload = jwt.decode(
                token,
                self.settings.secret_key,
                algorithms=[self.algorithm]
            )
            
            # Check token type
            if payload.get("type") != token_type:
                raise AuthenticationError(f"Invalid token type: expected {token_type}")
            
            return payload
            
        except jwt.ExpiredSignatureError:
            raise AuthenticationError("Token has expired")
        except jwt.JWTError as e:
            raise AuthenticationError(f"Invalid token: {str(e)}")


# Global instances
api_key_manager: Optional[APIKeyManager] = None
jwt_manager = JWTManager()


async def get_api_key_manager() -> APIKeyManager:
    """Get or create API key manager instance."""
    global api_key_manager
    
    if api_key_manager is None:
        # Try to create Redis client
        redis_client = None
        if redis is not None:
            try:
                settings = get_settings()
                redis_client = redis.from_url(settings.redis_url)
                # Test connection
                await redis_client.ping()
            except Exception as e:
                print(f"Redis connection failed, using in-memory auth: {e}")
                redis_client = None
        
        api_key_manager = APIKeyManager(redis_client)
    
    return api_key_manager


async def verify_api_key(api_key: str) -> Dict[str, any]:
    """
    Verify API key and check rate limits.
    
    Args:
        api_key: API key to verify
        
    Returns:
        Key information dictionary
        
    Raises:
        HTTPException: If authentication fails or rate limit exceeded
    """
    try:
        manager = await get_api_key_manager()
        
        # Validate API key
        key_info = await manager.validate_api_key(api_key)
        
        # Check rate limit
        await manager.check_rate_limit(api_key, "general")
        
        return key_info
        
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"}
        )
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e),
            headers={"Retry-After": "60"}
        )


async def verify_jwt_token(credentials: HTTPAuthorizationCredentials) -> Dict[str, any]:
    """
    Verify JWT token from Authorization header.
    
    Args:
        credentials: HTTP authorization credentials
        
    Returns:
        Decoded token payload
        
    Raises:
        HTTPException: If token is invalid
    """
    try:
        payload = jwt_manager.verify_token(credentials.credentials)
        return payload
        
    except (AuthenticationError, RuntimeError) as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"}
        )


def create_api_key_hash(api_key: str) -> str:
    """
    Create secure hash of API key for storage.
    
    Args:
        api_key: Raw API key
        
    Returns:
        Hashed API key
    """
    settings = get_settings()
    return hashlib.pbkdf2_hex(
        api_key.encode(),
        settings.secret_key.encode(),
        100000  # iterations
    )


def verify_api_key_hash(api_key: str, hashed_key: str) -> bool:
    """
    Verify API key against stored hash.
    
    Args:
        api_key: Raw API key to verify
        hashed_key: Stored hash to compare against
        
    Returns:
        True if key matches hash
    """
    return hmac.compare_digest(
        create_api_key_hash(api_key),
        hashed_key
    )