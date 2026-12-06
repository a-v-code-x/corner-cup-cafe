from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.core.config import FRONTEND_DIR, get_settings
from app.core.security import verify_session_token
from app.database.connection import Base, SessionLocal, engine, get_db
from app.database.models import AdminUser
from app.database.seed import seed_initial_data
from app.routes import admin, auth, contact, menu, reservations, settings as settings_routes

logger = logging.getLogger("corner_cup.app")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema and seed demo data on startup."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    app_settings = get_settings()

    app = FastAPI(
        title=f"{app_settings.APP_NAME} API",
        version="1.0.0",
        description="Reusable Restaurant & Café Website Backend API",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        path = request.url.path
        if path.startswith("/admin") or path.startswith("/api/v1/admin") or path.startswith("/api/v1/auth"):
            response.headers["Cache-Control"] = "no-store, private"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.exception_handler(Exception)
    async def safe_unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled server error at %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred. Please try again later."},
        )

    # API v1 endpoints
    api_prefix = "/api/v1"

    @app.get(f"{api_prefix}/health", tags=["Health"])
    def health_check() -> dict:
        return {"status": "ok", "service": app_settings.APP_NAME}

    app.include_router(menu.router, prefix=api_prefix)
    app.include_router(reservations.router, prefix=api_prefix)
    app.include_router(contact.router, prefix=api_prefix)
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(admin.router, prefix=api_prefix)
    app.include_router(settings_routes.router, prefix=api_prefix)

    # Static assets & uploaded images
    assets_dir = FRONTEND_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    app.mount("/uploads", StaticFiles(directory=str(app_settings.upload_path)), name="uploads")

    # Frontend HTML routes
    frontend_root = FRONTEND_DIR.resolve()
    public_page_map = {
        "/": "index.html",
        "/index.html": "index.html",
        "/menu": "menu.html",
        "/menu.html": "menu.html",
        "/about": "about.html",
        "/about.html": "about.html",
        "/gallery": "gallery.html",
        "/gallery.html": "gallery.html",
        "/reservation": "reservation.html",
        "/reservation.html": "reservation.html",
        "/contact": "contact.html",
        "/contact.html": "contact.html",
    }
    admin_page_map = {
        "/admin/login": "admin/login.html",
        "/admin/login.html": "admin/login.html",
        "/admin/dashboard": "admin/dashboard.html",
        "/admin/dashboard.html": "admin/dashboard.html",
    }
    allowed_pages = frozenset({*public_page_map.values(), *admin_page_map.values()})

    def serve_page(relative_path: str) -> FileResponse:
        if relative_path not in allowed_pages:
            raise HTTPException(status_code=404, detail="Page not found")
        resolved = (frontend_root / relative_path).resolve()
        if not resolved.is_relative_to(frontend_root) or not resolved.is_file():
            raise HTTPException(status_code=404, detail="Page not found")
        return FileResponse(str(resolved))

    def has_valid_admin_session(request: Request, db: Session) -> bool:
        token = request.cookies.get(app_settings.SESSION_COOKIE_NAME)
        if not token:
            return False
        payload = verify_session_token(token)
        if not payload or "sub" not in payload:
            return False
        admin = db.query(AdminUser).filter(AdminUser.id == int(payload["sub"])).first()
        return bool(admin and admin.is_active)

    def make_public_page_handler(html_file: str):
        def _handler() -> FileResponse:
            return serve_page(html_file)

        return _handler

    for route_path, html_file in public_page_map.items():
        app.add_api_route(
            route_path,
            endpoint=make_public_page_handler(html_file),
            methods=["GET"],
            include_in_schema=False,
        )

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon():
        icon_path = (frontend_root / "assets/images/logo-mark.svg").resolve()
        if icon_path.is_relative_to(frontend_root) and icon_path.is_file():
            return FileResponse(str(icon_path), media_type="image/svg+xml")
        raise HTTPException(status_code=404, detail="Not found")

    @app.get("/admin", include_in_schema=False)
    @app.get("/admin/", include_in_schema=False)
    def admin_redirect(request: Request, db: Session = Depends(get_db)):
        target_url = "/admin/dashboard" if has_valid_admin_session(request, db) else "/admin/login"
        return RedirectResponse(url=target_url, status_code=303)

    @app.get("/admin/login", include_in_schema=False)
    @app.get("/admin/login.html", include_in_schema=False)
    def admin_login_page(request: Request, db: Session = Depends(get_db)):
        if has_valid_admin_session(request, db):
            return RedirectResponse(url="/admin/dashboard", status_code=303)
        return serve_page("admin/login.html")

    @app.get("/admin/dashboard", include_in_schema=False)
    @app.get("/admin/dashboard.html", include_in_schema=False)
    def admin_dashboard_page(request: Request, db: Session = Depends(get_db)):
        if not has_valid_admin_session(request, db):
            return RedirectResponse(url="/admin/login", status_code=303)
        return serve_page("admin/dashboard.html")

    return app


app = create_app()
