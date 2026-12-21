from app.cache.redis_cache import RedisCacheBackend


def test_vercel_without_managed_redis_uses_disabled_cache(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("REDIS_URL", raising=False)

    cache = RedisCacheBackend(
        redis_url="redis://127.0.0.1:6379/0",
        cache_ttl_seconds=60,
    )

    assert cache.redis.ping() is False
    assert cache.get("tasks:workspace-1") is None

    cache.set("tasks:workspace-1", [{"id": "task-1"}])
    cache.delete("tasks:workspace-1")
