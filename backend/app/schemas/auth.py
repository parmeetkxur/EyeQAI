"""Pydantic schemas for authentication and user preferences."""

from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field


class UserPreferences(BaseModel):
    theme: Literal["dark", "light"] = "dark"
    captureFps: int = Field(default=12, ge=1, le=30)
    frameWidth: int = Field(default=480, ge=240, le=1280)
    soundAlerts: bool = True
    persistSessions: bool = True


class UserPreferencesUpdate(BaseModel):
    theme: Optional[Literal["dark", "light"]] = None
    captureFps: Optional[int] = Field(default=None, ge=1, le=30)
    frameWidth: Optional[int] = Field(default=None, ge=240, le=1280)
    soundAlerts: Optional[bool] = None
    persistSessions: Optional[bool] = None


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr
    created_at: str
    preferences: UserPreferences


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
