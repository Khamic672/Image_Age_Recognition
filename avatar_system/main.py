from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from avatar_system.config import ROOT, Settings
from avatar_system.api.avatar_routes import router
from avatar_system.api.upload_limit import UploadLimitMiddleware
from avatar_system.avatar_mapping.avatar_library import load_avatar_library
from avatar_system.services.avatar_service import AvatarService
from avatar_system.services.profile_store import ProfileStore
from avatar_system.debug_logging import configure_debug_logging

logger = logging.getLogger(__name__)


def create_app(settings=None, extractor_factory=None):
    settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app):
        configure_debug_logging()
        library, default_id = load_avatar_library(settings.catalog_path)
        extractor = None
        try:
            if extractor_factory:
                extractor = extractor_factory(settings.model_path)
            else:
                from avatar_system.face_processing.mesh_extractor import MeshExtractor
                extractor = MeshExtractor(settings.model_path)
        except (ImportError, OSError, RuntimeError, ValueError):
            logger.exception("Face model unavailable; manual avatar selection remains available")
        app.state.settings = settings
        app.state.profiles = ProfileStore(settings.database_path)
        app.state.service = AvatarService(extractor, library, default_id, settings)
        try:
            yield
        finally:
            if extractor:
                extractor.close()

    app = FastAPI(title="Avatar Studio", version="1.0.0", lifespan=lifespan)
    app.add_middleware(UploadLimitMiddleware, limit=settings.max_upload_bytes + 1024 * 1024)
    app.include_router(router)
    app.mount("/static", StaticFiles(directory=ROOT / "web"), name="static")
    app.mount("/avatars", StaticFiles(directory=ROOT / "assets/avatars"), name="avatars")

    @app.get("/")
    def index():
        return FileResponse(ROOT / "web/index.html")

    @app.get("/health")
    def health():
        ready = app.state.service.extractor is not None
        return {"status": "ok" if ready else "degraded", "analysis_available": ready}

    return app


app = create_app()
