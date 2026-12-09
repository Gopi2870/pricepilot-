"""Authentication, registration, account recovery, and profile endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_roles
from app.db.session import get_db_session
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    MessageResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    ProfileUpdateRequest,
    RefreshTokenRequest,
    RegisterRequest,
    UserOut,
    VerifyEmailRequest,
)
from app.services.auth_service import AuthError, AuthService, to_user_out

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post(
    "/register",
    response_model=AuthTokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: RegisterRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user_agent: Annotated[str | None, Header()] = None,
) -> AuthTokenResponse:
    """Create a new shopper account and return initial access/refresh tokens."""
    service = AuthService(session)
    try:
        tokens, _verify_token = await service.register(
            email=payload.email,
            password=payload.password,
            full_name=payload.full_name,
            user_agent=user_agent,
        )
        return tokens
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    payload: LoginRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user_agent: Annotated[str | None, Header()] = None,
) -> AuthTokenResponse:
    """Sign in with email and password."""
    service = AuthService(session)
    try:
        return await service.login(
            email=payload.email,
            password=payload.password,
            user_agent=user_agent,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh_session(
    payload: RefreshTokenRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
    user_agent: Annotated[str | None, Header()] = None,
) -> AuthTokenResponse:
    """Exchange a valid refresh token for a rotated access/refresh token pair."""
    service = AuthService(session)
    try:
        return await service.refresh(
            refresh_token=payload.refresh_token,
            user_agent=user_agent,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/logout", response_model=MessageResponse)
async def logout(
    payload: RefreshTokenRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Revoke the current refresh token and end the session."""
    service = AuthService(session)
    return await service.logout(refresh_token=payload.refresh_token, actor_id=current_user.id)


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    payload: VerifyEmailRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Confirm a user's email address with a one-time verification token."""
    service = AuthService(session)
    try:
        return await service.verify_email(token=payload.token)
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/password-reset/request", response_model=MessageResponse)
async def request_password_reset(
    payload: PasswordResetRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Request a password reset email."""
    service = AuthService(session)
    return await service.request_password_reset(email=payload.email)


@router.post("/password-reset/confirm", response_model=MessageResponse)
async def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> MessageResponse:
    """Complete a password reset using a one-time token."""
    service = AuthService(session)
    try:
        return await service.confirm_password_reset(
            token=payload.token,
            new_password=payload.new_password,
        )
    except AuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/me", response_model=UserOut)
async def get_me(current_user: Annotated[User, Depends(get_current_user)]) -> UserOut:
    """Return the authenticated user's profile."""
    return to_user_out(current_user)


@router.patch("/me", response_model=UserOut)
async def update_me(
    payload: ProfileUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> UserOut:
    """Update the authenticated user's profile preferences."""
    service = AuthService(session)
    return await service.update_profile(
        user=current_user,
        full_name=payload.full_name,
        preferred_currency=payload.preferred_currency,
        avatar_url=payload.avatar_url,
    )


@router.get("/admin-ping", response_model=MessageResponse)
async def admin_ping(
    _admin: Annotated[User, Depends(require_roles("admin"))],
) -> MessageResponse:
    """Verify administrative role-based access control."""
    return MessageResponse(message="Admin access confirmed.")
