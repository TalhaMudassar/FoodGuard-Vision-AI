from typing import Optional
from fastapi import Request
from sqlalchemy import select
from app.db.config import SessionDep
from app.account.models import User
from app.account.utils import decode_token


async def get_optional_current_user(session: SessionDep, request: Request) -> Optional[User]:
    """Retrieves authenticated user from access_token cookie if present and valid; otherwise returns None."""
    token = request.cookies.get("access_token")
    if not token:
        return None
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            return None
        stmt = select(User).where(User.id == int(user_id))
        result = await session.scalars(stmt)
        user = result.first()
        if user and user.is_active:
            return user
        return None
    except Exception:
        return None
