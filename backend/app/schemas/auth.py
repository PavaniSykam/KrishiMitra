from typing import Literal, Optional

from pydantic import BaseModel, Field

PreferredLanguage = Literal["en", "te"]


class PublicUser(BaseModel):
    id: str
    full_name: str
    identifier: str
    preferred_language: PreferredLanguage = "en"
    district: Optional[str] = None
    primary_crops: list[str] = Field(default_factory=list)
    created_at: str


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    identifier: str = Field(..., min_length=3, max_length=160)
    password: str = Field(..., min_length=6, max_length=72)
    preferred_language: PreferredLanguage = "en"


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=1, max_length=160)
    password: str = Field(..., min_length=1, max_length=128)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: PublicUser


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    identifier: Optional[str] = Field(default=None, min_length=3, max_length=160)
    preferred_language: Optional[PreferredLanguage] = None
    district: Optional[str] = Field(default=None, max_length=120)
    primary_crops: Optional[list[str]] = None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=6, max_length=72)


class ForgotPasswordRequest(BaseModel):
    identifier: str = Field(..., min_length=1, max_length=160)


class ForgotPasswordResponse(BaseModel):
    message: str
    expires_in_minutes: int
    dev_reset_code: Optional[str] = None


class ResetPasswordRequest(BaseModel):
    identifier: str = Field(..., min_length=1, max_length=160)
    reset_code: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=6, max_length=72)


class MessageResponse(BaseModel):
    message: str
