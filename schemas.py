from typing import Optional
from pydantic import BaseModel, Field, field_validator

EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

class User(BaseModel):
    username: str = Field(..., min_length=2,  max_length=100)
    email:    str = Field(..., pattern=EMAIL_PATTERN)
    password: str = Field(..., min_length=6,  max_length=100)

    @field_validator("username")
    @classmethod
    def username_no_spaces(cls, v: str) -> str:
        if " " in v:
            raise ValueError("Username must not contain spaces")
        return v.lower()

class LoginRequest(BaseModel):
    username: str
    password: str

class Student(BaseModel):
    student_id: str           = Field(..., min_length=1, max_length=20)
    name:       str           = Field(..., min_length=2, max_length=100)
    email:      str           = Field(..., pattern=EMAIL_PATTERN)
    grade:      str           = Field(..., min_length=1, max_length=10)
    phone:      Optional[str] = Field(None, max_length=20)

class StudentUpdate(BaseModel):
    name:  Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[str] = Field(None, pattern=EMAIL_PATTERN)
    grade: Optional[str] = Field(None, min_length=1, max_length=10)
    phone: Optional[str] = Field(None, max_length=20)

class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., pattern=EMAIL_PATTERN)

class ResetPasswordRequest(BaseModel):
    token:        str
    new_password: str = Field(..., min_length=6, max_length=100)

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password:     str = Field(..., min_length=6, max_length=100)
