import logging
from authlib.integrations.starlette_client import OAuth
from decouple import config
from fastapi import HTTPException, status
from app.account.google_auth.schemas import GoogleUserInfo

logger = logging.getLogger(__name__)

# Retrieve Google OAuth parameters from environment variables (.env)
GOOGLE_CLIENT_ID = config("GOOGLE_CLIENT_ID", default="").strip()
GOOGLE_CLIENT_SECRET = config("GOOGLE_CLIENT_SECRET", default="").strip()
GOOGLE_REDIRECT_URI = config("GOOGLE_REDIRECT_URI", default="").strip()

if not GOOGLE_CLIENT_ID or not GOOGLE_CLIENT_SECRET:
    logger.warning("Google OAuth credentials are not fully configured in environment variables.")

# Setup Authlib OAuth registry
oauth = OAuth()
oauth.register(
    name="google",
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={
        # Request only minimal required scopes for identity
        "scope": "openid email profile"
    },
    authorize_params={
        "prompt": "select_account"
    }
)


def validate_and_extract_google_userinfo(claims: dict | None) -> GoogleUserInfo:
    """
    Validates Google's OpenID Connect claims according to security standards:
    - Verifies subject ('sub') exists and is non-empty
    - Verifies audience ('aud') matches GOOGLE_CLIENT_ID
    - Verifies issuer ('iss') is accounts.google.com
    - Verifies email is present
    """
    if not claims or not isinstance(claims, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing or invalid Google identity claims."
        )

    # 1. Subject validation (Google's unique, permanent user ID)
    sub = claims.get("sub")
    if not sub or not str(sub).strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google identity is missing subject identifier ('sub')."
        )

    # 2. Issuer validation (when claims include issuer)
    iss = claims.get("iss")
    if iss and iss not in ("https://accounts.google.com", "accounts.google.com"):
        logger.warning(f"Unexpected token issuer: {iss}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token issuer."
        )

    # 3. Audience validation (when claims include audience)
    aud = claims.get("aud")
    if aud and aud != GOOGLE_CLIENT_ID:
        logger.warning("Token audience mismatch.")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token audience does not match configured Client ID."
        )

    # 4. Email validation
    email = claims.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account did not provide an email address."
        )

    email_verified = bool(claims.get("email_verified", False))

    return GoogleUserInfo(
        sub=str(sub),
        email=str(email).strip().lower(),
        email_verified=email_verified,
        name=claims.get("name"),
        picture=claims.get("picture")
    )
