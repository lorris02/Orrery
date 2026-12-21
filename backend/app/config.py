from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Validation errors normally echo the input, which would print secrets from .env.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str
    redis_url: str
    jwt_secret: SecretStr = Field(min_length=32)
    cookie_secure: bool = True

    smtp_host: str = "127.0.0.1"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = "GitHub Tracker <no-reply@example.com>"
    smtp_tls: bool = False


settings = Settings()
