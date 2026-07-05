from typing import Any

import httpx
from pydantic import BaseModel, ConfigDict, Field

from tickethub.schemas.auth import LoginResponse


class DummyJSONTodo(BaseModel):
    id: int
    todo: str
    completed: bool
    user_id: int = Field(alias="userId")

    model_config = ConfigDict(populate_by_name=True)


class DummyJSONUser(BaseModel):
    id: int
    username: str


class DummyJSONClient:
    def __init__(self, base_url: str, http_client: httpx.AsyncClient | None = None) -> None:
        self._base_url = base_url.rstrip("/")
        self._http_client = http_client

    async def fetch_todos(self) -> list[DummyJSONTodo]:
        payload = await self._get_json("/todos")
        todos = payload.get("todos", [])
        return [DummyJSONTodo.model_validate(todo) for todo in todos]

    async def fetch_users(self) -> list[DummyJSONUser]:
        payload = await self._get_json("/users")
        users = payload.get("users", [])
        return [DummyJSONUser.model_validate(user) for user in users]

    async def login(
        self,
        *,
        username: str,
        password: str,
        expires_in_mins: int | None,
    ) -> LoginResponse:
        payload: dict[str, Any] = {"username": username, "password": password}
        if expires_in_mins is not None:
            payload["expiresInMins"] = expires_in_mins
        response_payload = await self._post_json("/auth/login", payload)
        return LoginResponse.model_validate(response_payload)

    async def _get_json(self, path: str) -> dict[str, Any]:
        if self._http_client is not None:
            response = await self._http_client.get(path)
            response.raise_for_status()
            return response.json()

        async with httpx.AsyncClient(base_url=self._base_url, timeout=10.0) as client:
            response = await client.get(path)
            response.raise_for_status()
            return response.json()

    async def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if self._http_client is not None:
            response = await self._http_client.post(path, json=payload)
            response.raise_for_status()
            return response.json()

        async with httpx.AsyncClient(base_url=self._base_url, timeout=10.0) as client:
            response = await client.post(path, json=payload)
            response.raise_for_status()
            return response.json()
