from httpx import AsyncClient


async def test_health_check_returns_runtime_metadata(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "app": "TicketHub Test",
        "environment": "test",
        "version": "0.1.0",
    }


async def test_health_check_does_not_accept_post(client: AsyncClient) -> None:
    response = await client.post("/health")

    assert response.status_code == 405
    assert response.json()["detail"] == "Method Not Allowed"


async def test_unknown_route_returns_404(client: AsyncClient) -> None:
    response = await client.get("/missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "Not Found"
