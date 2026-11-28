from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
import logging
import uuid
import aiosmtplib
import httpx
from decouple import config
from fastapi import HTTPException, status
from jose import ExpiredSignatureError, JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.account.models import RefreshToken, User

logger = logging.getLogger(__name__)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT & Expiry Configurations
JWT_SECRET_KEY = config("JWT_SECRET_KEY")
JWT_ALGORITHM = config("JWT_ALGORITHM")
JWT_ACCESS_TOKEN_TIME_MIN = config("JWT_ACCESS_TOKEN_TIME_MIN", cast=int)
JWT_REFRESH_TOKEN_TIME_DAY = config("JWT_REFRESH_TOKEN_TIME_DAY", cast=int)
EMAIL_VERIFICATION_TOKEN_TIME_HOUR = config("EMAIL_VERIFICATION_TOKEN_TIME_HOUR", cast=int)
EMAIL_PASSWORD_RESET_TOKEN_TIME_HOUR = config("EMAIL_PASSWORD_RESET_TOKEN_TIME_HOUR", cast=int)

# Mailtrap Configurations
EMAIL_HOST = config("EMAIL_HOST")
EMAIL_HOST_USER = config("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD")
EMAIL_PORT = config("EMAIL_PORT", cast=int)
EMAIL_SENDER = config("EMAIL_SENDER")

# Environment & Cookie Security:
# Production and any unspecified/non-development environment must default to SECURE_COOKIES=True.
# Local development must explicitly specify ENVIRONMENT=development and SECURE_COOKIES=False in .env.
ENVIRONMENT = config("ENVIRONMENT", default="production").strip().lower()
_is_dev_env = ENVIRONMENT in ("development", "dev", "local")
_default_secure_cookies = False if _is_dev_env else True
SECURE_COOKIES = config("SECURE_COOKIES", default=_default_secure_cookies, cast=bool)


def resolve_secure_cookies(env_name: str | None = None, secure_setting: str | bool | None = None) -> bool:
    """
    Evaluates whether cookies should have the Secure flag.
    - Production and any unspecified/non-development environment default to True.
    - If environment is 'development'/'dev'/'local' and secure_setting is omitted, defaults to False.
    - Explicit secure_setting overrides default.
    - If neither parameter is specified, reads from live runtime config.
    """
    if env_name is not None and secure_setting is None:
        env = env_name.strip().lower()
        is_dev = env in ("development", "dev", "local")
        return False if is_dev else True

    if secure_setting is not None:
        if isinstance(secure_setting, bool):
            return secure_setting
        val_str = str(secure_setting).strip().lower()
        if val_str in ("true", "1", "yes", "t"):
            return True
        if val_str in ("false", "0", "no", "f"):
            return False

    env = config("ENVIRONMENT", default="production").strip().lower()
    is_dev = env in ("development", "dev", "local")
    default_flag = False if is_dev else True
    return config("SECURE_COOKIES", default=default_flag, cast=bool)


import time
from collections import defaultdict

# Process-local in-memory rate limiting stores.
# Architectural note: This storage is strictly process-local; it resets on server reload/restart
# and does not provide coordinated distributed rate limiting across multi-process clusters.
_LOGIN_RATE_BUCKET: dict[str, list[float]] = defaultdict(list)
_RESEND_VERIFICATION_BUCKET: dict[str, list[float]] = defaultdict(list)


def check_rate_limit(bucket: dict[str, list[float]], key: str, max_requests: int, window_seconds: int) -> bool:
    """
    Sliding window in-memory rate limiter.
    Returns True if permitted, False if threshold exceeded within window_seconds.
    """
    now = time.time()
    cutoff = now - window_seconds
    timestamps = [t for t in bucket.get(key, []) if t > cutoff]
    if len(timestamps) >= max_requests:
        bucket[key] = timestamps
        return False
    timestamps.append(now)
    bucket[key] = timestamps
    return True



def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=JWT_ACCESS_TOKEN_TIME_MIN))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


async def create_tokens(session: AsyncSession, user: User) -> dict:
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token_str = str(uuid.uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(days=JWT_REFRESH_TOKEN_TIME_DAY)

    refresh_token = RefreshToken(
        user_id=user.id,
        token=refresh_token_str,
        expires_at=expires_at
    )
    session.add(refresh_token)
    await session.commit()

    return {
        "access_token": access_token,
        "refresh_token": refresh_token_str,
        "token_type": "bearer"
    }


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"}
        )


async def verify_and_revoke_refresh_token(session: AsyncSession, token: str) -> User | None:
    stmt = select(RefreshToken).where(RefreshToken.token == token)
    result = await session.scalars(stmt)
    db_refresh_token = result.first()

    if db_refresh_token and not db_refresh_token.revoked:
        expires_at = db_refresh_token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at > datetime.now(timezone.utc):
            db_refresh_token.revoked = True
            await session.commit()

            user_stmt = select(User).where(User.id == db_refresh_token.user_id)
            user_result = await session.scalars(user_stmt)
            return user_result.first()

    return None


async def revoke_refresh_token(session: AsyncSession, token: str) -> None:
    stmt = select(RefreshToken).where(RefreshToken.token == token)
    result = await session.scalars(stmt)
    db_refresh_token = result.first()

    if db_refresh_token:
        db_refresh_token.revoked = True
        await session.commit()


def create_email_verification_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=EMAIL_VERIFICATION_TOKEN_TIME_HOUR)
    to_encode = {"sub": str(user_id), "type": "verify_email", "exp": expire}
    return jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_password_reset_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=EMAIL_PASSWORD_RESET_TOKEN_TIME_HOUR)
    to_encode = {"sub": str(user_id), "type": "password_reset", "exp": expire}
    return jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def verify_email_token_and_get_user_id(token: str, token_type: str) -> int:
    payload = decode_token(token)
    if payload.get("type") != token_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token type"
        )
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token subject"
        )
    return int(user_id)


async def get_user_by_email(session: AsyncSession, email: str) -> User | None:
    stmt = select(User).where(User.email == email)
    result = await session.scalars(stmt)
    return result.first()


# Mailtrap background sending function using aiosmtplib and .env settings
async def send_email(subject: str, recipients: list[str], body: str, sender: str = EMAIL_SENDER) -> None:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = ", ".join(recipients)
    message["Subject"] = subject
    message.set_content(body)

    # Attempt dispatch using configured .env parameters
    # Includes fallback port 2525 if port 587 is blocked by ISP, and demo sender fallback if unverified domain is refused
    ports_to_try = [EMAIL_PORT]
    if EMAIL_PORT not in (2525, 25):
        ports_to_try.append(2525)

    last_error = None
    for port in ports_to_try:
        for current_sender in [sender, "no-reply@demomailtrap.co"]:
            try:
                if "From" in message:
                    message.replace_header("From", current_sender)
                else:
                    message["From"] = current_sender

                await aiosmtplib.send(
                    message,
                    hostname=EMAIL_HOST,
                    username=EMAIL_HOST_USER,
                    password=EMAIL_HOST_PASSWORD,
                    port=port,
                    start_tls=True,
                    timeout=3.0
                )
                logger.info(f"Verification email dispatched successfully to {recipients} via {EMAIL_HOST}:{port}")
                return
            except (aiosmtplib.errors.SMTPConnectTimeoutError, aiosmtplib.errors.SMTPConnectError, TimeoutError) as conn_err:
                last_error = conn_err
                logger.warning(f"Connection to {EMAIL_HOST}:{port} timed out/blocked. Trying alternate port...")
                break
            except aiosmtplib.errors.SMTPSenderRefused as sender_err:
                last_error = sender_err
                logger.warning(f"Sender {current_sender} refused by {EMAIL_HOST} ({sender_err}). Trying fallback sender...")
                continue
            except Exception as e:
                last_error = e
                logger.warning(f"SMTP dispatch attempt on {EMAIL_HOST}:{port} failed: {e}")
                break

    logger.error(f"Failed to dispatch email to {recipients}: {last_error}")