from typing import Annotated

from pydantic import BaseModel, EmailStr, Field, SecretStr

from .common import Input, Name


class Login(Input):
    email: Annotated[EmailStr, Field(max_length=254, examples=["maya@example.com"])]
    password: Annotated[str, Field(min_length=1, max_length=128, examples=["LocalDemoPass123!"])]


class Register(Login):
    name: Annotated[Name, Field(examples=["Maya Sharma"])]
    password: Annotated[str, Field(min_length=8, max_length=128, examples=["LocalDemoPass123!"])]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: Annotated[int, Field(description="Token lifetime in seconds.")]


class SessionTokens(Token):
    refresh_token: str


class RefreshRequest(Input):
    refresh_token: Annotated[SecretStr, Field(min_length=1, max_length=256)]
