from httpx import AsyncClient


async def test_openapi_schema_is_available(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")

    assert response.status_code == 200

    schema = response.json()
    assert schema["info"]["title"] == "TicketHub Test"
    assert schema["info"]["version"] == "0.1.0"
    assert "/health" in schema["paths"]


async def test_swagger_docs_are_available(client: AsyncClient) -> None:
    response = await client.get("/docs")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
