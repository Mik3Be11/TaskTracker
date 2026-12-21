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



def test_cache_backend_prefixes_every_redis_operation():
    class RecordingRedis:
        def __init__(self):
            self.values = {}
            self.deleted = []

        def set(self, key, value, ex=None):
            self.values[key] = value
            return True

        def get(self, key):
            return self.values.get(key)

        def delete(self, key):
            self.deleted.append(key)
            return 1

    cache = RedisCacheBackend(
        redis_url="redis://127.0.0.1:6379/0",
        cache_ttl_seconds=60,
        key_prefix="tasktracker:preview:feature-branch",
    )
    recording_redis = RecordingRedis()
    cache.redis = recording_redis

    cache.set("cache:tasks_list:workspace-1", [{"id": "task-1"}])
    assert cache.get("cache:tasks_list:workspace-1") == [{"id": "task-1"}]

    cache.delete("cache:tasks_list:workspace-1")
    assert recording_redis.deleted == [
        "tasktracker:preview:feature-branch:cache:tasks_list:workspace-1"
    ]
