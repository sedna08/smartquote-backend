from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Application settings
    APP_NAME: str = "SmartQuote API"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    # Database settings
    DATABASE_URL: str
    DATABASE_URL_DOCKER: Optional[str] = None  # Optional for Docker internal use

    # PostgreSQL settings (used by Docker Compose)
    POSTGRES_USER: Optional[str] = "smartquote_user"
    POSTGRES_PASSWORD: Optional[str] = "smartquote_password"
    POSTGRES_DB: Optional[str] = "smartquote_db"
    POSTGRES_HOST: Optional[str] = "localhost"
    POSTGRES_PORT: Optional[int] = 5432

    # Security settings
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS: int = 24

    # CORS settings
    FRONTEND_URL: str = "http://localhost:3000"

    # Email settings
    MAIL_USERNAME: str = ""
    MAIL_PASSWORD: str = ""
    MAIL_FROM: str = "noreply@smartquote.com"
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.gmail.com"
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False
    USE_CREDENTIALS: bool = True
    VALIDATE_CERTS: bool = True

    # Legacy SMTP settings (for backward compatibility)
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: Optional[int] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None

    # PgAdmin settings (used by Docker Compose)
    PGADMIN_EMAIL: Optional[str] = "admin@smartquote.com"
    PGADMIN_PASSWORD: Optional[str] = "admin123"

    # Logging settings
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env


settings = Settings()
