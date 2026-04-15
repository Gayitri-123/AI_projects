from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "mcs-agentic-ai"
    DATABASE_URL: str = "postgresql+psycopg2://ai:ai@db:5432/ai"
    REDIS_URL: str = "redis://redis:6379/0"
    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"
    REQUEST_SHARED_SECRET: str = "super-secret-change-me"

settings = Settings()
