from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)
    expires_in_mins: int | None = Field(default=60, alias="expiresInMins", ge=1, le=1440)

    model_config = ConfigDict(populate_by_name=True)


class LoginResponse(BaseModel):
    id: int | None = None
    username: str
    email: str | None = None
    first_name: str | None = Field(default=None, alias="firstName")
    last_name: str | None = Field(default=None, alias="lastName")
    gender: str | None = None
    image: str | None = None
    access_token: str = Field(alias="accessToken")
    refresh_token: str | None = Field(default=None, alias="refreshToken")

    model_config = ConfigDict(populate_by_name=True)
