import pytest

from tickethub.core.cache import InMemoryTTLCache, create_cache


async def test_in_memory_cache_stores_and_reads_json() -> None:
    cache = InMemoryTTLCache()

    await cache.set_json("key", {"value": 1}, ttl_seconds=60)

    assert await cache.get_json("key") == {"value": 1}


async def test_in_memory_cache_delete_removes_value() -> None:
    cache = InMemoryTTLCache()
    await cache.set_json("key", {"value": 1}, ttl_seconds=60)

    await cache.delete("key")

    assert await cache.get_json("key") is None


async def test_in_memory_cache_expires_values(monkeypatch: pytest.MonkeyPatch) -> None:
    current_time = 100.0
    monkeypatch.setattr("tickethub.core.cache.time.monotonic", lambda: current_time)
    cache = InMemoryTTLCache()
    await cache.set_json("key", {"value": 1}, ttl_seconds=10)

    current_time = 111.0

    assert await cache.get_json("key") is None


def test_create_cache_uses_in_memory_cache_without_redis_url() -> None:
    assert isinstance(create_cache(None), InMemoryTTLCache)
