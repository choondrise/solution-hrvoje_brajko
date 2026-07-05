from fastapi import APIRouter, Request

from tickethub.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(request: Request) -> HealthResponse:
    settings = request.app.state.settings

    return HealthResponse(
        status="ok",
        app=settings.app_name,
        environment=settings.environment,
        version=request.app.version,
    )
