from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Gemini API Configuration
    GEMINI_API_KEY: str
    MODEL_NAME: str = "gemini-flash-lite-latest"

    # Infrastructure
    RABBITMQ_URL: str = "amqp://guest:guest@localhost:5672/"
    REDIS_URL: str = "redis://localhost:6379/0"

    # Logging
    LOG_LEVEL: str = "INFO"
    PORT: int = 8001

    # Google Custom Search API (for Deep Research)
    GOOGLE_SEARCH_API_KEY: str = ""
    GOOGLE_SEARCH_ENGINE_ID: str = ""

    # Vertex AI Configuration (Production)
    USE_VERTEX_AI: bool = False
    GCP_PROJECT_ID: str = ""
    GCP_REGION: str = "us-central1"

    # Environment
    ENVIRONMENT: str = "development"

    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignore extra fields in .env

settings = Settings()
