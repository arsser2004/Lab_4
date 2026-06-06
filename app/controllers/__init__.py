from app.controllers.auth import router as auth_router
from app.controllers.events import router as events_router
from app.controllers.info import router as info_router

__all__ = ["auth_router", "events_router", "info_router"]
