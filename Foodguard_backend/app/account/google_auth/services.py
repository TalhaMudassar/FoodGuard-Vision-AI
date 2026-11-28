import logging
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.account.models import User
from app.account.google_auth.schemas import GoogleUserInfo

logger = logging.getLogger(__name__)


async def get_or_create_google_user(session: AsyncSession, google_info: GoogleUserInfo) -> User:
    """
    Safely finds or creates a local User based on validated Google OIDC identity.
    
    Security flow:
    1. Search for existing user with matching google_id ('sub').
       If found, log that user in.
    2. If no google_id match, check if an existing local user has the same verified email.
       Safely link google_id only if Google confirms email_verified is True.
       Never allow an unverified identity to link to an existing account.
    3. If no existing user exists:
       Create a new user with verified status, active, not admin, and no fake password.
    """
    # 1. Search by Google's permanent subject ID ('sub')
    stmt_google = select(User).where(User.google_id == google_info.sub)
    result_google = await session.scalars(stmt_google)
    user_by_google_id = result_google.first()

    if user_by_google_id:
        if not user_by_google_id.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User account is deactivated."
            )
        return user_by_google_id

    # 2. Check if a local user already exists with the same email
    stmt_email = select(User).where(User.email == google_info.email)
    result_email = await session.scalars(stmt_email)
    existing_user = result_email.first()

    if existing_user:
        # Require that Google's email is explicitly verified to prevent account takeover
        if not google_info.email_verified:
            logger.warning(f"Refusing to link unverified Google account for email {google_info.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Google account email is not verified. Account linking is not allowed."
            )

        # Check if already linked to a different Google account
        if existing_user.google_id and existing_user.google_id != google_info.sub:
            logger.warning(f"Email {google_info.email} is already linked to another Google ID.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This email is already linked to a different Google account."
            )

        # Safely link the Google identity to the existing account
        existing_user.google_id = google_info.sub
        # If the local user was unverified, verified Google email completes verification
        if not existing_user.is_verified:
            existing_user.is_verified = True

        session.add(existing_user)
        await session.commit()
        await session.refresh(existing_user)

        if not existing_user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User account is deactivated."
            )

        logger.info("Successfully linked Google identity to existing local account.")
        return existing_user

    # 3. No existing user found -> Create a new user
    if not google_info.email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account email is not verified. Registration cannot proceed."
        )

    new_user = User(
        email=google_info.email,
        google_id=google_info.sub,
        hashed_password=None,  # Google-only users have no local password
        is_verified=True,      # Google has verified this email
        is_active=True,
        is_admin=False,        # Never grant admin privilege automatically
        selected_district="Lahore",
        selected_tehsil="Lahore"
    )

    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)

    # Initialize wallet with 5 free daily credits
    from app.account.services import initialize_user_wallet
    await initialize_user_wallet(session, new_user.id)
    await session.commit()

    logger.info("Created new user from Google authentication and initialized 5 credits.")
    return new_user

