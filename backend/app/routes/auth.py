from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_session_token,
    limit_login_requests,
    revoke_session_token,
    verify_password,
    verify_session_token,
)
from app.database.connection import get_db
from app.database.models import AdminUser
from app.dependencies.authentication import get_current_admin
from app.schemas.admin import AdminLoginRequest, AdminProfileOut

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=AdminProfileOut,
    dependencies=[Depends(limit_login_requests)],
)
def admin_login(
    payload: AdminLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AdminProfileOut:
    """Authenticate an admin user and issue a signed HttpOnly session cookie."""
    settings = get_settings()

    normalized_email = payload.email.strip().lower()
    admin = db.query(AdminUser).filter(AdminUser.email == normalized_email).first()

    if not admin or not admin.is_active or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_session_token(admin_id=admin.id, email=admin.email)
    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
        max_age=settings.SESSION_EXPIRE_HOURS * 3600,
        path="/",
    )
    return AdminProfileOut.model_validate(admin)


@router.get("/session")
def get_auth_session_status(request: Request, db: Session = Depends(get_db)) -> dict:
    """Non-error session check for the login page to avoid spurious 401 console errors."""
    settings = get_settings()
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    payload = verify_session_token(token) if token else None
    if not payload or "sub" not in payload:
        return {"authenticated": False, "email": None}

    admin: Optional[AdminUser] = (
        db.query(AdminUser).filter(AdminUser.id == int(payload["sub"])).first()
    )
    if not admin or not admin.is_active:
        return {"authenticated": False, "email": None}
    return {"authenticated": True, "email": admin.email}


@router.post("/logout")
def admin_logout(
    request: Request,
    response: Response,
    _admin: AdminUser = Depends(get_current_admin),
) -> dict:
    """Revoke the session token server-side and clear the admin session cookie."""
    settings = get_settings()
    revoke_session_token(request.cookies.get(settings.SESSION_COOKIE_NAME))
    response.delete_cookie(
        key=settings.SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        samesite="lax",
        secure=settings.COOKIE_SECURE,
    )
    return {"message": "Logged out successfully"}
