from urllib.parse import parse_qs, urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Validation errors normally echo the input, which would print secrets from .env.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    database_url: str
    # The owner's address, with the rights to change tables. Only migrations use it.
    migration_database_url: str = ""
    redis_url: str
    jwt_secret: SecretStr = Field(min_length=32)
    cookie_secure: bool = True
    encryption_key: SecretStr
    frontend_url: str = "http://localhost:5173"
    api_url: str = "http://localhost:8001"
    cron_secret: SecretStr = SecretStr("")
    run_worker: bool = False
    api_docs: bool = False
    client_ip_header: str = ""

    github_client_id: str = Field(min_length=1)
    github_client_secret: SecretStr = Field(min_length=1)
    # The name in the address of the app's public page on GitHub.
    github_app_slug: str = ""

    smtp_host: str = "127.0.0.1"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = "Orrery <no-reply@example.com>"
    smtp_tls: bool = False
    email_daily_limit: int = 100
    email_code_reserve: int = 20

    @field_validator("frontend_url")
    @classmethod
    def drop_last_slash(cls, url: str) -> str:
        # Browsers name a site without it, so a request would look like it came from elsewhere.
        return url.rstrip("/")

    @field_validator("encryption_key")
    @classmethod
    def use_url_safe_key(cls, key: SecretStr) -> SecretStr:
        # Render generates standard base64, but Fernet only takes the URL-safe kind.
        return SecretStr(key.get_secret_value().replace("+", "-").replace("/", "_"))

    @field_validator("redis_url")
    @classmethod
    def check_certificates(cls, url: str) -> str:
        # The job queue doesn't check a TLS server's certificate unless the URL asks for it.
        parts = urlsplit(url)
        if parts.scheme != "rediss" or "ssl_cert_reqs" in parse_qs(parts.query):
            return url
        return f"{url}{'&' if parts.query else '?'}ssl_cert_reqs=required"

    @field_validator("database_url", "migration_database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        # Hosts show the URL without the driver name that SQLAlchemy needs.
        scheme, separator, rest = url.partition("://")
        if scheme in ("postgres", "postgresql"):
            return f"postgresql+psycopg{separator}{rest}"
        return url

    @property
    def migration_url(self) -> str:
        return self.migration_database_url or self.database_url


settings = Settings()
