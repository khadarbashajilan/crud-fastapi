from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file.

    Keeps config in one place — change DATABASE_URL to point at Postgres later
    without touching any other file.
    """
    DATABASE_URL: str = "sqlite+aiosqlite:///./tasks.db"
    APP_TITLE: str = "Task Manager API"
    APP_VERSION: str = "1.0.0"

    model_config = {"env_file": ".env"}


settings = Settings()
