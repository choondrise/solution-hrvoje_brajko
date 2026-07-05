from fastapi import APIRouter

from tickethub.api.health import router as health_router
from tickethub.api.sync import router as sync_router
from tickethub.api.tickets import router as tickets_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(sync_router)
api_router.include_router(tickets_router)
