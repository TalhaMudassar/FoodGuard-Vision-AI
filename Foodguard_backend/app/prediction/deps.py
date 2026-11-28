"""
FastAPI dependency guards for prediction endpoints.
Delegates credit verification to app.credits.deps.
"""

from app.credits.deps import get_current_user_with_credit

__all__ = ["get_current_user_with_credit"]
