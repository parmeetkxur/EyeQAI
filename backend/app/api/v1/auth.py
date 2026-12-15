"""Authentication and user preferences endpoints."""

from typing import Any, Dict
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user, get_db
from app.core.security import create_access_token
from app.db.mongodb import MongoDatabase
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserPreferences,
    UserPreferencesUpdate,
    UserResponse,
)
from app.services.persistence import (
    authenticate_user,
    create_user,
    update_user_preferences,
)

router = APIRouter()


def _to_user_response(doc: Dict[str, Any]) -> UserResponse:
    return UserResponse(
        id=doc["user_id"],
        name=doc["name"],
        email=doc["email"],
        created_at=doc["created_at"],
        preferences=UserPreferences(**doc.get("preferences", {})),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    db: MongoDatabase = Depends(get_db),
) -> TokenResponse:
    if not db.connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB is not configured or unavailable",
        )
    user = await create_user(db, body.name, body.email, body.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )
    token = create_access_token(user["user_id"], user["email"])
    return TokenResponse(access_token=token, user=_to_user_response(user))


@router.post("/login", response_model=TokenResponse)
async def login(
    body: LoginRequest,
    db: MongoDatabase = Depends(get_db),
) -> TokenResponse:
    if not db.connected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="MongoDB is not configured or unavailable",
        )
    user = await authenticate_user(db, body.email, body.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(user["user_id"], user["email"])
    return TokenResponse(access_token=token, user=_to_user_response(user))


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)) -> UserResponse:
    return _to_user_response(current_user)


@router.patch("/preferences", response_model=UserResponse)
async def patch_preferences(
    body: UserPreferencesUpdate,
    current_user: Dict[str, Any] = Depends(get_current_user),
    db: MongoDatabase = Depends(get_db),
) -> UserResponse:
    updated = await update_user_preferences(
        db, current_user["user_id"], body.model_dump(exclude_none=True)
    )
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return _to_user_response(updated)
