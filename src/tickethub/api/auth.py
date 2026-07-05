import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status

from tickethub.api.dependencies import get_dummyjson_client
from tickethub.clients.dummyjson import DummyJSONClient
from tickethub.core.rate_limit import limiter
from tickethub.schemas.auth import LoginRequest, LoginResponse

router = APIRouter(prefix="/auth", tags=["auth"])
DummyJSONClientDependency = Depends(get_dummyjson_client)


@router.post("/login", response_model=LoginResponse)
@limiter.limit("10/minute")
async def login(
    request: Request,
    credentials: LoginRequest,
    client: DummyJSONClient = DummyJSONClientDependency,
) -> LoginResponse:
    try:
        return await client.login(
            username=credentials.username,
            password=credentials.password,
            expires_in_mins=credentials.expires_in_mins,
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED}:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid DummyJSON credentials",
            ) from exc
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="DummyJSON authentication failed",
        ) from exc
