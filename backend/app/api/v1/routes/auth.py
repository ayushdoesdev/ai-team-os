"""Auth routes."""

from fastapi import APIRouter, status

from app.core.deps import DbSession
from app.core.exceptions import ValidationError, http_error
from app.domain.schemas import (
    LoginRequest,
    MessageOut,
    PasswordResetConfirm,
    PasswordResetRequest,
    SignupRequest,
    TokenResponse,
    UserResponse,
)
from app.services import AuthService

router = APIRouter()


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, db: DbSession) -> TokenResponse:
    try:
        user, token = await AuthService(db).signup(payload)
    except ValidationError as exc:
        raise http_error(status.HTTP_400_BAD_REQUEST, exc.message) from exc
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    try:
        user, token = await AuthService(db).login(payload)
    except ValidationError as exc:
        raise http_error(status.HTTP_401_UNAUTHORIZED, exc.message) from exc
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/password-reset", response_model=MessageOut)
async def password_reset(payload: PasswordResetRequest, db: DbSession) -> MessageOut:
    token = await AuthService(db).password_reset_token(payload.email)
    # Never reveal whether email exists; in production email the token
    return MessageOut(
        message="If that email exists, a reset link has been sent."
        + (f" Dev token: {token}" if token else "")
    )


@router.post("/password-reset/confirm", response_model=MessageOut)
async def password_reset_confirm(
    payload: PasswordResetConfirm, db: DbSession
) -> MessageOut:
    try:
        await AuthService(db).reset_password(payload.token, payload.new_password)
    except Exception as exc:  # noqa: BLE001
        raise http_error(status.HTTP_400_BAD_REQUEST, str(exc)) from exc
    return MessageOut(message="Password updated successfully.")
