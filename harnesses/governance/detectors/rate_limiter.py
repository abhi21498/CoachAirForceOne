"""Rate Limiter - Enforces coaching content rate limits per trainee/session."""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from harnesses.governance.engine import BaseDetector, Violation, ViolationSeverity, PolicyDomain, ValidationTarget
from harnesses.governance.fetcher import TargetType


@dataclass
class RateLimitConfig:
    """Configuration for a rate limit rule."""
    scope: str          # trainee, session, ip, global
    limit: int          # max items
    window_seconds: int # time window
    action: str = "QUARANTINE"  # QUARANTINE, BLOCK
    enabled: bool = True


# Default rate limits from LLD
DEFAULT_RATE_LIMITS = [
    RateLimitConfig(scope="trainee", limit=5, window_seconds=3600, action="QUARANTINE"),     # 5/hour
    RateLimitConfig(scope="trainee", limit=20, window_seconds=86400, action="QUARANTINE"),  # 20/day
    RateLimitConfig(scope="session", limit=10, window_seconds=3600, action="QUARANTINE"),   # 10/hour/session
    RateLimitConfig(scope="session", limit=50, window_seconds=86400, action="QUARANTINE"),  # 50/day/session
]


class SlidingWindowCounter:
    """Thread-safe sliding window counter for rate limiting."""
    
    def __init__(self):
        self._lock = threading.RLock()
        self._requests: Dict[str, List[float]] = defaultdict(list)
    
    def add(self, key: str, timestamp: Optional[float] = None) -> int:
        """Add a request and return current count in window."""
        ts = timestamp or time.time()
        with self._lock:
            self._requests[key].append(ts)
            return len(self._requests[key])
    
    def count_in_window(self, key: str, window_seconds: int, timestamp: Optional[float] = None) -> int:
        """Count requests in the last window_seconds."""
        ts = timestamp or time.time()
        cutoff = ts - window_seconds
        with self._lock:
            # Clean old entries
            self._requests[key] = [t for t in self._requests[key] if t > cutoff]
            return len(self._requests[key])
    
    def get_window_stats(self, key: str, window_seconds: int, timestamp: Optional[float] = None) -> Dict[str, Any]:
        """Get detailed window statistics."""
        ts = timestamp or time.time()
        cutoff = ts - window_seconds
        with self._lock:
            window_requests = [t for t in self._requests[key] if t > cutoff]
            return {
                "count": len(window_requests),
                "oldest": min(window_requests) if window_requests else None,
                "newest": max(window_requests) if window_requests else None,
                "window_start": cutoff,
                "window_end": ts,
            }
    
    def cleanup(self, max_age_seconds: int = 86400) -> None:
        """Remove entries older than max_age_seconds."""
        ts = time.time()
        cutoff = ts - max_age_seconds
        with self._lock:
            for key in list(self._requests.keys()):
                self._requests[key] = [t for t in self._requests[key] if t > cutoff]
                if not self._requests[key]:
                    del self._requests[key]


class RateLimiter(BaseDetector):
    """
    Enforces rate limits on coaching content delivery.
    
    Tracks limits by:
    - Trainee (per trainee ID)
    - Session (per session IP/context)
    - Global (system-wide)
    
    Uses sliding window algorithm with in-memory storage.
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(
            policy_id="RATE_LIMITER",
            domain=PolicyDomain.RATE_LIMIT,
            config=config,
        )
        self._lock = threading.RLock()
        self._counter = SlidingWindowCounter()
        self._limits = self._load_limits(config)
        self._enabled = self.config.get("enabled", True)

    def _load_limits(self, config: Optional[Dict[str, Any]]) -> List[RateLimitConfig]:
        """Load rate limit configurations."""
        if not config or "limits" not in config:
            return DEFAULT_RATE_LIMITS.copy()
        
        limits = []
        for limit_config in config["limits"]:
            limits.append(RateLimitConfig(
                scope=limit_config.get("scope", "trainee"),
                limit=limit_config.get("limit", 10),
                window_seconds=limit_config.get("window_seconds", 3600),
                action=limit_config.get("action", "QUARANTINE"),
                enabled=limit_config.get("enabled", True),
            ))
        return limits

    def reload_config(self, config: Dict[str, Any]) -> None:
            """Hot-reload configuration."""
            self.config = config
            self._limits = self._load_limits(config)
            self._enabled = config.get("enabled", True)

    def _get_scope_key(self, target: ValidationTarget, scope: str, window_seconds: int) -> str:
        """Generate rate limit key for a scope and window."""
        if scope == "trainee":
            trainee_id = target.metadata.get("trainee_id", "unknown")
            return f"trainee:{trainee_id}:{window_seconds}"
        elif scope == "session":
            session_id = target.metadata.get("session_id") or target.metadata.get("ip", "unknown")
            return f"session:{session_id}:{window_seconds}"
        elif scope == "ip":
            ip = target.metadata.get("ip", "unknown")
            return f"ip:{ip}:{window_seconds}"
        elif scope == "global":
            return f"global:all:{window_seconds}"
        else:
            return f"{scope}:unknown:{window_seconds}"

    def check(self, target: ValidationTarget) -> List[Violation]:
        """Check rate limits for a validation target."""
        violations = []
        
        if not self._enabled:
            return violations
        
        # Only rate limit certain target types
        if target.target_type not in (TargetType.OUTREACH_DRAFT, TargetType.CONVERSATION_DELIVERY):
            return violations
        
        timestamp = target.received_at / 1000.0 if target.received_at else time.time()
        
        for limit in self._limits:
            if not limit.enabled:
                continue
            
            key = self._get_scope_key(target, limit.scope, limit.window_seconds)
            count = self._counter.count_in_window(key, limit.window_seconds, timestamp)
            
            if count >= limit.limit:
                violations.append(self._create_violation(
                    rule_id=f"RATE_LIMIT_{limit.scope.upper()}",
                    severity=ViolationSeverity.CRITICAL if limit.action == "BLOCK" else ViolationSeverity.WARNING,
                    description=f"Rate limit exceeded: {count}/{limit.limit} per {limit.window_seconds}s for {limit.scope}",
                    matched_text=f"count: {count}, limit: {limit.limit}",
                    location="rate_limit_check",
                    metadata={
                        "scope": limit.scope,
                        "key": key,
                        "current_count": count,
                        "limit": limit.limit,
                        "window_seconds": limit.window_seconds,
                        "action": limit.action,
                        "window_stats": self._counter.get_window_stats(key, limit.window_seconds, timestamp),
                    },
                ))
        
        return violations

    def record_request(self, target: ValidationTarget) -> None:
        """Record a request for rate limiting (call after successful validation)."""
        if not self._enabled:
            return
        
        timestamp = target.received_at / 1000.0 if target.received_at else time.time()
        
        for limit in self._limits:
            if not limit.enabled:
                continue
            key = self._get_scope_key(target, limit.scope, limit.window_seconds)
            self._counter.add(key, timestamp)

    def get_current_usage(self, target: ValidationTarget) -> Dict[str, Any]:
        """Get current rate limit usage for a target."""
        usage = {}
        timestamp = time.time()
        
        for limit in self._limits:
            if not limit.enabled:
                continue
            key = self._get_scope_key(target, limit.scope, limit.window_seconds)
            stats = self._counter.get_window_stats(key, limit.window_seconds, timestamp)
            usage[limit.scope] = {
                "current": stats["count"],
                "limit": limit.limit,
                "window_seconds": limit.window_seconds,
                "percentage": (stats["count"] / limit.limit) * 100 if limit.limit > 0 else 0,
            }
        
        return usage

    def reset_limits(self, scope: Optional[str] = None, key: Optional[str] = None) -> None:
        """Reset rate limit counters (for testing/admin)."""
        with self._lock:
            if scope and key:
                full_key = f"{scope}:{key}"
                if full_key in self._counter._requests:
                    del self._counter._requests[full_key]
            elif scope:
                # Delete all keys for this scope
                keys_to_delete = [k for k in self._counter._requests if k.startswith(f"{scope}:")]
                for k in keys_to_delete:
                    del self._counter._requests[k]
            else:
                # Clear all
                self._counter._requests.clear()