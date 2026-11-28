from decouple import config
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:3000")
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse, RedirectResponse

from app.account.deps import get_current_user, require_admin
from app.account.models import User
from app.account.schemas import (
    PasswordChangeRequest,
    PasswordResetEmailRequest,
    PasswordResetRequest,
    ResendVerificationRequest,
    UserCreate,
    UserLocationUpdate,
    UserLogin,
    UserOut,
)
from app.account.services import (
    authenticate_user,
    change_password,
    create_user,
    email_verification_send,
    password_reset_email_send,
    verify_email_token,
    verify_password_reset_token,
    update_user_location,
)
from app.credits.services import get_or_lazy_reset_wallet
from app.account.utils import (
    JWT_ACCESS_TOKEN_TIME_MIN,
    JWT_REFRESH_TOKEN_TIME_DAY,
    SECURE_COOKIES,
    _LOGIN_RATE_BUCKET,
    _RESEND_VERIFICATION_BUCKET,
    check_rate_limit,
    create_tokens,
    get_user_by_email,
    revoke_refresh_token,
    verify_and_revoke_refresh_token,
)
from app.account.google_auth import google_router
from app.db.config import SessionDep

router = APIRouter()
router.include_router(google_router, prefix="/google", tags=["Google Authentication"])


# Register new user and trigger email verification
@router.post("/register", response_model=UserOut)
async def register(session: SessionDep, user: UserCreate, background_tasks: BackgroundTasks):
    new_user = await create_user(session, user, background_tasks)
    wallet = await get_or_lazy_reset_wallet(new_user.id, session)
    return UserOut(
        id=new_user.id,
        email=new_user.email,
        is_active=new_user.is_active,
        is_admin=new_user.is_admin,
        is_verified=new_user.is_verified,
        google_id=new_user.google_id,
        selected_district=new_user.selected_district,
        selected_tehsil=new_user.selected_tehsil,
        credits_remaining=wallet.credits_remaining,
    )


@router.post("/login")
async def login(session: SessionDep, user_login: UserLogin, request: Request):
    # Enforce process-local login rate limiting (max 5 attempts/minute per IP+email)
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{user_login.email.lower().strip()}"
    if not check_rate_limit(_LOGIN_RATE_BUCKET, rate_key, max_requests=5, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait 1 minute before trying again."
        )

    user = await authenticate_user(session, user_login)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    # Strictly require verified email before granting login session
    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before logging in. A verification link was sent to your email upon registration."
        )

    tokens = await create_tokens(session, user)
    wallet = await get_or_lazy_reset_wallet(user.id, session)

    response = JSONResponse(content={
        "message": "Login successful",
        "access_token": tokens["access_token"],
        "user": {
            "id": user.id,
            "email": user.email,
            "selected_district": user.selected_district,
            "selected_tehsil": user.selected_tehsil,
            "credits_remaining": wallet.credits_remaining,
        }
    })

    response.set_cookie(
        key="access_token",
        value=tokens["access_token"],
        path="/",
        httponly=True,
        secure=SECURE_COOKIES,
        samesite="lax",
        max_age=JWT_ACCESS_TOKEN_TIME_MIN * 60
    )

    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh_token"],
        path="/",
        httponly=True,
        secure=SECURE_COOKIES,
        samesite="lax",
        max_age=JWT_REFRESH_TOKEN_TIME_DAY * 86400
    )

    return response


@router.get("/me", response_model=UserOut)
async def me(session: SessionDep, user: User = Depends(get_current_user)):
    wallet = await get_or_lazy_reset_wallet(user.id, session)
    return UserOut(
        id=user.id,
        email=user.email,
        is_active=user.is_active,
        is_admin=user.is_admin,
        is_verified=user.is_verified,
        google_id=user.google_id,
        selected_district=user.selected_district or "Lahore",
        selected_tehsil=user.selected_tehsil or "Lahore",
        credits_remaining=wallet.credits_remaining,
        daily_credits_remaining=wallet.daily_credits_remaining,
        bonus_credits_remaining=wallet.bonus_credits_remaining,
        daily_limit=5,
    )


@router.patch("/location", response_model=UserOut)
async def update_location(
    session: SessionDep,
    data: UserLocationUpdate,
    user: User = Depends(get_current_user)
):
    """
    Saves user's preferred Punjab District and Tehsil for market price lookups.
    """
    updated_user = await update_user_location(session, user, data.selected_district, data.selected_tehsil)
    wallet = await get_or_lazy_reset_wallet(user.id, session)
    return UserOut(
        id=updated_user.id,
        email=updated_user.email,
        is_active=updated_user.is_active,
        is_admin=updated_user.is_admin,
        is_verified=updated_user.is_verified,
        google_id=updated_user.google_id,
        selected_district=updated_user.selected_district,
        selected_tehsil=updated_user.selected_tehsil,
        credits_remaining=wallet.credits_remaining,
        daily_credits_remaining=wallet.daily_credits_remaining,
        bonus_credits_remaining=wallet.bonus_credits_remaining,
        daily_limit=5,
    )


@router.post("/refresh")
async def refresh_token(session: SessionDep, request: Request):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token"
        )

    user = await verify_and_revoke_refresh_token(session, token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )

    tokens = await create_tokens(session, user)
    response = JSONResponse(content={"message": "Token refreshed successfully", "access_token": tokens["access_token"]})

    response.set_cookie(
        key="access_token",
        value=tokens["access_token"],
        path="/",
        httponly=True,
        secure=SECURE_COOKIES,
        samesite="lax",
        max_age=JWT_ACCESS_TOKEN_TIME_MIN * 60
    )
    response.set_cookie(
        key="refresh_token",
        value=tokens["refresh_token"],
        path="/",
        httponly=True,
        secure=SECURE_COOKIES,
        samesite="lax",
        max_age=JWT_REFRESH_TOKEN_TIME_DAY * 86400
    )
    return response


@router.post("/send-verification-email")
async def send_verification_email(
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user)
):
    return await email_verification_send(user, background_tasks)


@router.post("/resend-verification-email")
async def resend_verification_email(
    session: SessionDep,
    payload: ResendVerificationRequest,
    background_tasks: BackgroundTasks,
    request: Request
):
    """
    Allows unauthenticated users who cannot log in to request a fresh verification link.
    Enforces process-local rate limiting (max 3 attempts/minute per IP+email).
    """
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{payload.email.lower().strip()}"
    if not check_rate_limit(_RESEND_VERIFICATION_BUCKET, rate_key, max_requests=3, window_seconds=60):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many verification email requests. Please wait 1 minute before requesting another."
        )

    user = await get_user_by_email(session, payload.email)
    if not user:
        return {"msg": "If this email is registered and unverified, a verification email has been sent."}
    if user.is_verified:
        return {"msg": "This account is already verified. You can log in directly."}
    return await email_verification_send(user, background_tasks)


@router.get("/verify-email")
async def verify_email(session: SessionDep, token: str, request: Request):
    try:
        await verify_email_token(session, token)
        accept = request.headers.get("accept", "")
        # If clicked from an email client in browser, redirect to frontend login with verified flag
        if "text/html" in accept or "*/*" in accept:
            return RedirectResponse(url=f"{FRONTEND_URL}/login?verified=true", status_code=status.HTTP_302_FOUND)
        return {"msg": "Email verified successfully", "status": "success"}
    except HTTPException as e:
        accept = request.headers.get("accept", "")
        if "text/html" in accept or "*/*" in accept:
            from urllib.parse import quote_plus
            return RedirectResponse(url=f"{FRONTEND_URL}/login?verified=false&error={quote_plus(e.detail)}", status_code=status.HTTP_302_FOUND)
        raise e



@router.post("/change-password")
async def password_change(
    session: SessionDep,
    data: PasswordChangeRequest,
    user: User = Depends(get_current_user)
):
    await change_password(session, user, data)
    return {"msg": "Password changed successfully", "message": "Password changed successfully"}


@router.post("/send-password-reset-email")
async def send_password_reset_email(
    session: SessionDep,
    data: PasswordResetEmailRequest,
    background_tasks: BackgroundTasks
):
    return await password_reset_email_send(session, data, background_tasks)


@router.post("/verify-password-reset-token")
async def verify_password_reset_email(session: SessionDep, data: PasswordResetRequest):
    return await verify_password_reset_token(session, data)


@router.get("/admin")
async def admin(user: User = Depends(require_admin)):
    return {"message": f"Welcome Admin {user.email}"}


@router.api_route("/logout", methods=["GET", "POST"])
async def logout(session: SessionDep, request: Request):
    refresh_token_cookie = request.cookies.get("refresh_token")
    if refresh_token_cookie:
        await revoke_refresh_token(session, refresh_token_cookie)

    if request.method == "GET":
        response = RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)
    else:
        response = JSONResponse(content={"message": "Logged out successfully"})

    # Comprehensive cookie deletion across root domain path
    response.delete_cookie(key="access_token", path="/", httponly=True, samesite="lax")
    response.delete_cookie(key="refresh_token", path="/", httponly=True, samesite="lax")
    response.delete_cookie(key="session", path="/")

    # Secondary fallback deletion for legacy path cookies
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")
    response.delete_cookie(key="session")

    try:
        request.session.clear()
    except Exception:
        pass

    return response