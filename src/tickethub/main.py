import logging

from fastapi import FastAPI

from tickethub.api.router import api_router
from tickethub.core.config import Settings, get_settings
from tickethub.core.logging import configure_logging

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(debug=app_settings.debug)

    app = FastAPI(
        title=app_settings.app_name,
        debug=app_settings.debug,
        version="0.1.0",
    )
    app.state.settings = app_settings
    app.include_router(api_router)

    logger.info(
        "Created %s app for %s environment",
        app_settings.app_name,
        app_settings.environment,
    )
    return app


app = create_app()
