"""Application entry point."""

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.errors import handle_errors
from app.api.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.services.attempts import Attempts

# No request needs a tenth of it. Without a limit, a few large bodies at once use
# up the memory of a small server, and none of them has to log in first.
MAX_BODY_BYTES = 64 * 1024


def create_app() -> FastAPI:
    """Build and wire the FastAPI application.

    Using a factory (instead of a module-level `app = FastAPI()`) lets tests
    build isolated instances with their own dependency overrides.
    """
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description=(
            "Personal finance management API: transactions, categories, budgets and alerts.\n\n"
            "**This is a demonstration: do not store real data in it.** Data may be lost, a "
            "forgotten password cannot be recovered, and `delete-account` erases everything you "
            "created."
        ),
        max_body_size=MAX_BODY_BYTES,
        # The address it redirects to starts with http when a proxy handles the
        # HTTPS, and a client would send its token there in the clear.
        redirect_slashes=False,
    )

    app.state.attempts = Attempts()
    handle_errors(app)
    app.include_router(health_router)
    app.include_router(api_router)

    @app.get("/", include_in_schema=False)
    def home() -> RedirectResponse:
        return RedirectResponse("/docs")

    return app


app = create_app()
