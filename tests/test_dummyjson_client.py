import httpx
import pytest

from tickethub.clients.dummyjson import DummyJSONClient


async def test_fetch_todos_parses_dummyjson_todos() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/todos"
        return httpx.Response(
            200,
            json={
                "todos": [
                    {"id": 1, "todo": "Open ticket", "completed": False, "userId": 10},
                    {"id": 2, "todo": "Closed ticket", "completed": True, "userId": 20},
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://dummyjson.test") as client:
        dummyjson = DummyJSONClient("https://dummyjson.test", http_client=client)

        todos = await dummyjson.fetch_todos()

    assert [todo.id for todo in todos] == [1, 2]
    assert todos[0].todo == "Open ticket"
    assert todos[0].completed is False
    assert todos[0].user_id == 10
    assert todos[1].completed is True


async def test_fetch_users_parses_dummyjson_users() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/users"
        return httpx.Response(
            200,
            json={"users": [{"id": 10, "username": "ana"}, {"id": 20, "username": "marko"}]},
        )

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://dummyjson.test") as client:
        dummyjson = DummyJSONClient("https://dummyjson.test", http_client=client)

        users = await dummyjson.fetch_users()

    assert {user.id: user.username for user in users} == {10: "ana", 20: "marko"}


@pytest.mark.parametrize("path", ["/todos", "/users"])
async def test_client_raises_for_non_success_responses(path: str) -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"message": "temporary outage"})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://dummyjson.test") as client:
        dummyjson = DummyJSONClient("https://dummyjson.test", http_client=client)

        with pytest.raises(httpx.HTTPStatusError):
            if path == "/todos":
                await dummyjson.fetch_todos()
            else:
                await dummyjson.fetch_users()


async def test_client_treats_missing_collections_as_empty_lists() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="https://dummyjson.test") as client:
        dummyjson = DummyJSONClient("https://dummyjson.test", http_client=client)

        assert await dummyjson.fetch_todos() == []
        assert await dummyjson.fetch_users() == []
