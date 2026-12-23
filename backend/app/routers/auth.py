import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    MessageResponse,
    PublicUser,
    RegisterRequest,
    ResetPasswordRequest,
    UpdateProfileRequest,
)
from app.services.auth.security import (
    create_access_token,
    get_current_user,
    hash_password,
    normalize_identifier,
    require_users_collection,
    verify_password,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Auth"])


def _serialize_user(user_doc: dict[str, Any]) -> PublicUser:
    """Convert a MongoDB user document to a public response without secrets."""
    return PublicUser(
        id=str(user_doc["_id"]),
        full_name=user_doc["full_name"],
        identifier=user_doc["identifier"],
        preferred_language=user_doc.get("preferred_language", "en"),
        district=user_doc.get("district"),
        primary_crops=list(user_doc.get("primary_crops") or []),
        created_at=user_doc["created_at"],
    )


def _safe_hash_password(plain_text: str) -> str:
    try:
        return hash_password(plain_text)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_user(request: RegisterRequest) -> AuthResponse:
    """Register a new user and return a JWT token plus public profile."""
    users = require_users_collection()
    identifier = normalize_identifier(request.identifier)
    full_name = request.full_name.strip()

    if not full_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Full name cannot be empty.",
        )
    if len(identifier) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Identifier must be a valid email or phone number.",
        )

    existing = await users.find_one({"identifier": identifier})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone number already exists.",
        )

    user_doc = {
        "full_name": full_name,
        "identifier": identifier,
        "password_hash": _safe_hash_password(request.password),
        "preferred_language": request.preferred_language,
        "district": None,
        "primary_crops": [],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        result = await users.insert_one(user_doc)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone number already exists.",
        ) from exc

    user_doc["_id"] = result.inserted_id
    public_user = _serialize_user(user_doc)
    access_token = create_access_token(public_user.id, public_user.identifier)
    return AuthResponse(access_token=access_token, user=public_user)


@router.post("/login", response_model=AuthResponse)
async def login_user(request: LoginRequest) -> AuthResponse:
    """Authenticate an existing user and return a JWT token plus public profile."""
    users = require_users_collection()
    identifier = normalize_identifier(request.identifier)

    user_doc = await users.find_one({"identifier": identifier})
    if not user_doc or not verify_password(request.password, user_doc.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/phone number or password.",
        )

    public_user = _serialize_user(user_doc)
    access_token = create_access_token(public_user.id, public_user.identifier)
    return AuthResponse(access_token=access_token, user=public_user)


@router.get("/me", response_model=PublicUser)
async def get_me(current_user: dict[str, Any] = Depends(get_current_user)) -> PublicUser:
    """Return the authenticated user's public profile."""
    return _serialize_user(current_user)


@router.patch("/me", response_model=PublicUser)
async def update_me(
    request: UpdateProfileRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> PublicUser:
    """Partially update the authenticated user's profile fields."""
    users = require_users_collection()
    updates = request.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No profile fields provided to update.",
        )

    set_fields: dict[str, Any] = {}

    if "full_name" in updates:
        if updates["full_name"] is None or not updates["full_name"].strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Full name cannot be empty.",
            )
        set_fields["full_name"] = updates["full_name"].strip()

    if "identifier" in updates:
        if updates["identifier"] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Identifier cannot be empty.",
            )
        new_identifier = normalize_identifier(updates["identifier"])
        if len(new_identifier) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Identifier must be a valid email or phone number.",
            )
        if new_identifier != current_user["identifier"]:
            conflict = await users.find_one(
                {"identifier": new_identifier, "_id": {"$ne": current_user["_id"]}}
            )
            if conflict:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Another account is already using this email or phone number.",
                )
        set_fields["identifier"] = new_identifier

    if "preferred_language" in updates:
        if updates["preferred_language"] is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Preferred language must be 'en' or 'te'.",
            )
        set_fields["preferred_language"] = updates["preferred_language"]

    if "district" in updates:
        district_value = updates["district"]
        set_fields["district"] = district_value.strip() if district_value and district_value.strip() else None

    if "primary_crops" in updates:
        crops = updates["primary_crops"]
        if crops is None:
            set_fields["primary_crops"] = []
        else:
            set_fields["primary_crops"] = [
                crop.strip() for crop in crops if isinstance(crop, str) and crop.strip()
            ]

    try:
        await users.update_one({"_id": current_user["_id"]}, {"$set": set_fields})
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another account is already using this email or phone number.",
        ) from exc

    updated_doc = await users.find_one({"_id": current_user["_id"]})
    if not updated_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User account not found.",
        )
    return _serialize_user(updated_doc)


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    request: ChangePasswordRequest,
    current_user: dict[str, Any] = Depends(get_current_user),
) -> MessageResponse:
    """Verify current password and save a new hashed password."""
    if not verify_password(request.current_password, current_user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    users = require_users_collection()
    new_hash = _safe_hash_password(request.new_password)
    await users.update_one(
        {"_id": current_user["_id"]},
        {"$set": {"password_hash": new_hash}},
    )
    return MessageResponse(message="Password changed successfully")


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    response_model_exclude_none=True,
)
async def forgot_password(request: ForgotPasswordRequest) -> ForgotPasswordResponse:
    """Generate and store a temporary 6-digit reset code for dev/hackathon recovery."""
    users = require_users_collection()
    identifier = normalize_identifier(request.identifier)

    user_doc = await users.find_one({"identifier": identifier})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with that email or phone number.",
        )

    code = f"{secrets.randbelow(1_000_000):06d}"
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.RESET_CODE_EXPIRE_MINUTES
    )

    await users.update_one(
        {"_id": user_doc["_id"]},
        {
            "$set": {
                "reset_code_hash": hash_password(code),
                "reset_code_expires_at": expires_at.isoformat(),
            }
        },
    )

    is_production = settings.APP_ENV.lower() == "production"
    if not is_production:
        logger.info("DEV password reset code for '%s': %s", identifier, code)

    return ForgotPasswordResponse(
        message="Password reset code generated.",
        expires_in_minutes=settings.RESET_CODE_EXPIRE_MINUTES,
        dev_reset_code=None if is_production else code,
    )


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(request: ResetPasswordRequest) -> MessageResponse:
    """Validate a temporary reset code, update password, and clear the used code."""
    users = require_users_collection()
    identifier = normalize_identifier(request.identifier)

    user_doc = await users.find_one({"identifier": identifier})
    if not user_doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with that email or phone number.",
        )

    stored_hash = user_doc.get("reset_code_hash")
    expires_raw = user_doc.get("reset_code_expires_at")
    if not stored_hash or not expires_raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active password reset request found.",
        )

    try:
        expires_at = datetime.fromisoformat(expires_raw)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password reset state. Please request a new code.",
        ) from exc

    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset code has expired. Please request a new one.",
        )

    if not verify_password(request.reset_code.strip(), stored_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid reset code.",
        )

    new_hash = _safe_hash_password(request.new_password)
    await users.update_one(
        {"_id": user_doc["_id"]},
        {
            "$set": {"password_hash": new_hash},
            "$unset": {"reset_code_hash": "", "reset_code_expires_at": ""},
        },
    )
    return MessageResponse(message="Password reset successfully")


@router.delete("/me", response_model=MessageResponse)
async def delete_me(current_user: dict[str, Any] = Depends(get_current_user)) -> MessageResponse:
    """Delete the authenticated user's account from MongoDB."""
    users = require_users_collection()
    await users.delete_one({"_id": current_user["_id"]})
    return MessageResponse(message="Account deleted successfully")
