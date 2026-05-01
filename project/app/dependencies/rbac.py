from __future__ import annotations

import logging

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError

from app.services.auth_service import decode_access_token

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)


class PermissionChecker:
    """
    Dependency callable che verifica i permessi dal payload JWT.
    I permessi sono embedded nel token al momento del login per evitare
    una query DB ad ogni richiesta.
    """

    def __init__(self, required_permission: str) -> None:
        self.required_permission = required_permission

    async def __call__(
        self,
        request: Request,
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    ) -> str:
        if not credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )
        try:
            payload = decode_access_token(credentials.credentials)
            email: str | None = payload.get("sub")
            permissions: list[str] = payload.get("permissions", [])

            if not email:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
                )

            if self.required_permission not in permissions:
                logger.warning(
                    "Access denied for %s: requires '%s', has %s",
                    email,
                    self.required_permission,
                    permissions,
                )
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{self.required_permission}' required",
                )
            return email

        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )


def requires_permission(permission: str) -> PermissionChecker:
    return PermissionChecker(permission)


class AnyPermissionChecker:
    def __init__(self, permissions: list[str]) -> None:
        self.permissions = permissions

    async def __call__(
        self,
        credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    ) -> str:
        if not credentials:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
        try:
            payload = decode_access_token(credentials.credentials)
            email: str | None = payload.get("sub")
            user_permissions: list[str] = payload.get("permissions", [])
            if not email:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
            if not any(p in user_permissions for p in self.permissions):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
            return email
        except JWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Could not validate credentials")


def requires_any_permission(permissions: list[str]) -> AnyPermissionChecker:
    return AnyPermissionChecker(permissions)
