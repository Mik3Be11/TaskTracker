import json
import logging
from redis import Redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)

class RedisCacheBackend:
    def __init__(
            self,
            redis_url: str,
            cache_ttl_seconds: int | None = None
    ):
        self.redis = Redis.from_url(
            redis_url,
            decode_responses=True
        )
        self.cache_ttl_seconds = cache_ttl_seconds

    def set(self, key: str, value: dict | list) -> None:
        try:
            self.redis.set(
                key,
                json.dumps(value),
                ex=self.cache_ttl_seconds
            )
        except RedisError:
            logger.exception("Redis cache write failed")
            return None

    def get(self, key: str) -> dict | list | None:
        try:
            value = self.redis.get(key)
        except RedisError:
            logger.exception("Redis cache read failed")
            return None

        if value is None:
            return None
        try:
            cache_value = json.loads(value)
        except json.JSONDecodeError:
            logger.exception("Invalid JSON in Redis cache")
            self.delete(key)
            return None
        if not isinstance(cache_value, (dict, list)):
            logger.error(
                "Unexpected JSON value type in Redis cache: $s",
                type(cache_value).__name__,
            )
            self.delete(key)
            return None
        return cache_value

    def delete(self, key: str) -> None:
        try:
            self.redis.delete(key)
        except RedisError:
            logger.exception("Redis cache deletion failed")