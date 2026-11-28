from pydantic import BaseModel, EmailStr
from typing import Optional


class GoogleUserInfo(BaseModel):
    """Normalized and validated Google OpenID Connect user information."""
    sub: str
    email: EmailStr
    email_verified: bool = False
    name: Optional[str] = None
    picture: Optional[str] = None
