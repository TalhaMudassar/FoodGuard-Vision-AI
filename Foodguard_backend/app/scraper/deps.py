"""
FastAPI dependency injections for the scraper module.
Seamlessly integrates with the existing authentication infrastructure in app/account/deps.py.
"""

from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.config import get_session, SessionDep
from app.account.deps import get_current_user, require_admin
from app.account.models import User

# Re-export for scraper routes
__all__ = [
    "get_session",
    "SessionDep",
    "get_current_user",
    "require_admin",
    "User",
]
