from fastapi import FastAPI

from tickethub.api.router import api_router
from tickethub.core.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()

    app = FastAPI(
        title=app_settings.app_name,
        debug=app_settings.debug,
        version="0.1.0",
    )
    app.state.settings = app_settings
    app.include_router(api_router)

    return app


app = create_app()
