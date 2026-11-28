from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserBase(BaseModel):
    email: EmailStr
    is_active: bool = True
    is_admin: bool = False
    is_verified: bool = False


class UserCreate(UserBase):
    password: str
    selected_district: Optional[str] = "Lahore"
    selected_tehsil: Optional[str] = "Lahore"


class UserOut(UserBase):
    id: int
    google_id: Optional[str] = None
    selected_district: Optional[str] = "Lahore"
    selected_tehsil: Optional[str] = "Lahore"
    credits_remaining: Optional[int] = 5
    daily_credits_remaining: Optional[int] = 5
    bonus_credits_remaining: Optional[int] = 0
    daily_limit: Optional[int] = 5

    model_config = {"from_attributes": True}


class UserLocationUpdate(BaseModel):
    selected_district: str = Field(..., description="Punjab District (e.g., 'Lahore', 'Faisalabad')")
    selected_tehsil: str = Field(..., description="Punjab Tehsil / Sub-city (e.g., 'Lahore', 'Jaranwala')")


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class PasswordChangeRequest(BaseModel):
    old_password: str = Field(...)
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_new_password_strength(cls, value: str) -> str:
        if value.lower() == value or value.upper() == value:
            raise ValueError("Password must contain both uppercase and lowercase letters")
        if not any(char.isdigit() for char in value):
            raise ValueError("Password must contain at least one digit")
        return value


class PasswordResetEmailRequest(BaseModel):
    email: EmailStr


class PasswordResetRequest(BaseModel):
    token: str 
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_new_password_strength(cls, value: str) -> str:
        if value.lower() == value or value.upper() == value:
            raise ValueError("Password must contain both uppercase and lowercase letters")
        if not any(char.isdigit() for char in value):
            raise ValueError("Password must contain at least one digit")
        return value


class ResendVerificationRequest(BaseModel):
    email: EmailStr