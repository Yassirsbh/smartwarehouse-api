from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select

from app.config import get_settings
from app.dependencies.auth import get_current_user
from app.dependencies.database import get_session
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserInfoResponse
from app.services.auth_service import create_access_token, verify_password
from app.services.rbac_service import RBACService

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, session: AsyncSession = Depends(get_session)):
    result = await session.exec(select(User).where(User.email == body.email))
    user = result.first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is disabled")

    rbac = RBACService(session)
    permissions = list(await rbac.get_user_permissions(user.email))

    token = create_access_token(subject=user.email, permissions=permissions)
    settings = get_settings()

    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=UserInfoResponse)
async def me(
    current_user: str = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    result = await session.exec(select(User).where(User.email == current_user))
    user = result.first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    rbac = RBACService(session)
    permissions = list(await rbac.get_user_permissions(user.email))

    return UserInfoResponse(
        email=user.email,
        full_name=user.full_name,
        permissions=permissions,
    )


@router.post("/logout")
async def logout():
    return {"message": "Logged out successfully. Please discard your token client-side."}
