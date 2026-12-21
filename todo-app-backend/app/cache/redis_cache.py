import json
import logging
import os

from redis import Redis
from upstash_redis import Redis as UpstashRedis


logger = logging.getLogger(__name__)


class _DisabledRedis:
    """No-op cache client for deployments without a configured Redis service."""

    def get(self, key: str):
        return None

    def set(self, key: str, value: str, ex: int | None = None) -> bool:
        return True

    def delete(self, key: str) -> int:
        return 0

    def ping(self) -> bool:
        return False


class RedisCacheBackend:
    def __init__(
            self,
            redis_url: str,
            cache_ttl_seconds: int | None = None,
            upstash_rest_url: str | None = None,
            upstash_rest_token: str | None = None,
            key_prefix: str = "",
    ) -> None:
        if bool(upstash_rest_url) != bool(upstash_rest_token):
            raise ValueError(
                "Both Upstash REST URL and token must be provided"
            )

        self.cache_ttl_seconds = cache_ttl_seconds
        self.key_prefix = key_prefix.strip(":")

        if upstash_rest_url and upstash_rest_token:
            self.redis = UpstashRedis(
                url=upstash_rest_url,
                token=upstash_rest_token,
                allow_telemetry=False,
            )
        elif os.getenv("VERCEL") == "1" and not os.getenv("REDIS_URL"):
            # Redis is optional. Do not try localhost from a serverless runtime.
            self.redis = _DisabledRedis()
        else:
            self.redis = Redis.from_url(
                redis_url,
                decode_responses=True,
            )

    def _build_key(self, key: str) -> str:
        if not self.key_prefix:
            return key
        return f"{self.key_prefix}:{key}"

    def set(self, key: str, value: dict | list) -> None:
        try:
            self.redis.set(
                self._build_key(key),
                json.dumps(value),
                ex=self.cache_ttl_seconds,
            )
        except Exception:
            logger.exception("Redis cache write failed")

    def get(self, key: str) -> dict | list | None:
        try:
            value = self.redis.get(self._build_key(key))
        except Exception:
            logger.exception("Redis cache read failed")
            return None

        if value is None:
            return None

        try:
            cache_value = json.loads(value)
        except (json.JSONDecodeError, TypeError):
            logger.exception("Invalid JSON in Redis cache")
            self.delete(key)
            return None

        if not isinstance(cache_value, (dict, list)):
            logger.error(
                "Unexpected JSON value type in Redis cache: %s",
                type(cache_value).__name__,
            )
            self.delete(key)
            return None

        return cache_value

    def delete(self, key: str) -> None:
        try:
            self.redis.delete(self._build_key(key))
        except Exception:
            logger.exception("Redis cache deletion failed")
