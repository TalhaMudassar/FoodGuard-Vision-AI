import logging
from urllib.parse import quote_plus
from decouple import config
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse

from app.account.google_auth.deps import get_optional_current_user
from app.account.google_auth.services import get_or_create_google_user
from app.account.google_auth.utils import (
    GOOGLE_REDIRECT_URI,
    oauth,
    validate_and_extract_google_userinfo,
)
from app.account.utils import (
    JWT_ACCESS_TOKEN_TIME_MIN,
    JWT_REFRESH_TOKEN_TIME_DAY,
    SECURE_COOKIES,
    create_tokens,
)
from app.db.config import SessionDep

logger = logging.getLogger(__name__)

FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:3000")

router = APIRouter()


@router.get("/login", summary="Initiate Google OAuth Flow")
async def google_login(request: Request):
    """
    Redirects user to Google OAuth 2.0 / OpenID Connect consent screen.
    Authlib generates a cryptographically secure 'state' and stores it in the session cookie.
    Dynamically aligns redirect_uri with the requesting host (localhost vs 127.0.0.1)
    matching the exact Authorized Redirect URIs in Google Cloud Console.
    """
    host = request.headers.get("host", "")
    if "127.0.0.1" in host:
        redirect_uri = "http://127.0.0.1:8000/api/v1/accounts/auth/google/callback"
    elif "localhost" in host:
        redirect_uri = "http://localhost:8000/api/v1/accounts/auth/google/callback"
    else:
        redirect_uri = GOOGLE_REDIRECT_URI or "http://localhost:8000/api/v1/accounts/auth/google/callback"

    return await oauth.google.authorize_redirect(request, redirect_uri, prompt="select_account")


@router.get("/callback", summary="Google OAuth Callback Handler")
async def google_callback(session: SessionDep, request: Request):
    """
    Handles redirect callback from Google:
    1. Checks for OAuth error codes (e.g. access_denied)
    2. Validates CSRF state and exchanges code for tokens
    3. Validates OIDC identity claims
    4. Safely finds or links/creates local User
    5. Reuses existing create_tokens() function
    6. Sets existing HttpOnly access_token and refresh_token cookies
    7. Redirects to Next.js user dashboard
    """
    # 1. Check for error parameters returned by Google
    error = request.query_params.get("error")
    if error:
        error_description = request.query_params.get("error_description", error)
        logger.warning(f"Google OAuth error returned: {error}")
        return RedirectResponse(
            url=f"{FRONTEND_URL}/login?error={quote_plus(error_description)}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    # 2. Exchange authorization code for token and validate CSRF state
    try:
        token = await oauth.google.authorize_access_token(request)
    except Exception as exc:
        logger.error(f"Failed to exchange authorization token or state mismatch: {exc}")
        return RedirectResponse(
            url=f"{FRONTEND_URL}/login?error={quote_plus('Invalid or expired OAuth state/code. Please try logging in again.')}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    # 3. Extract and validate userinfo from OpenID Connect id_token
    userinfo = token.get("userinfo")
    if not userinfo and "id_token" in token:
        try:
            userinfo = await oauth.google.parse_id_token(token)
        except Exception as exc:
            logger.error(f"Failed to parse OIDC ID token: {exc}")
            return RedirectResponse(
                url=f"{FRONTEND_URL}/login?error={quote_plus('Could not verify Google identity token.')}",
                status_code=status.HTTP_303_SEE_OTHER,
            )

    try:
        google_info = validate_and_extract_google_userinfo(userinfo)
    except HTTPException as exc:
        return RedirectResponse(
            url=f"{FRONTEND_URL}/login?error={quote_plus(exc.detail)}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    # 4. Find existing user, safely link, or create new user
    try:
        user = await get_or_create_google_user(session, google_info)
    except HTTPException as exc:
        return RedirectResponse(
            url=f"{FRONTEND_URL}/login?error={quote_plus(exc.detail)}",
            status_code=status.HTTP_303_SEE_OTHER,
        )

    # 5. Reuse existing JWT session token generation
    tokens = await create_tokens(session, user)

    # 6. Set existing HttpOnly cookies and redirect to Next.js user dashboard
    response = RedirectResponse(
        url=f"{FRONTEND_URL}/user",
        status_code=status.HTTP_303_SEE_OTHER
    )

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


@router.api_route("/logout", methods=["GET", "POST"], summary="Logout Google & Local Session")
async def google_logout(request: Request, session: SessionDep):
    refresh_token_cookie = request.cookies.get("refresh_token")
    if refresh_token_cookie:
        from app.account.utils import revoke_refresh_token
        await revoke_refresh_token(session, refresh_token_cookie)

    if request.method == "GET":
        response = RedirectResponse(url=f"{FRONTEND_URL}/", status_code=status.HTTP_303_SEE_OTHER)
    else:
        from fastapi.responses import JSONResponse
        response = JSONResponse(content={"message": "Logged out successfully"})

    response.delete_cookie(key="access_token", path="/", httponly=True, samesite="lax")
    response.delete_cookie(key="refresh_token", path="/", httponly=True, samesite="lax")
    response.delete_cookie(key="session", path="/")
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")
    response.delete_cookie(key="session")

    try:
        request.session.clear()
    except Exception:
        pass

    return response


# ==================================================
# TEST UI ENDPOINTS (Redirects to Next.js Frontend)
# ==================================================

@router.get("/test-ui/login", summary="Test UI: Login Page")
async def test_ui_login():
    """Redirects to Next.js Login Page."""
    return RedirectResponse(
        url=f"{FRONTEND_URL}/login",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/test-ui/profile", summary="Test UI: Profile Page")
async def test_ui_profile():
    """Redirects to Next.js User Dashboard."""
    return RedirectResponse(
        url=f"{FRONTEND_URL}/user",
        status_code=status.HTTP_303_SEE_OTHER
    )


@router.get("/test-ui/result", summary="Test UI: Result Page")
async def test_ui_result():
    """Redirects to Next.js Home."""
    return RedirectResponse(
        url=f"{FRONTEND_URL}/",
        status_code=status.HTTP_303_SEE_OTHER
    )
