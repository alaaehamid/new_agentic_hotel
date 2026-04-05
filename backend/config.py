from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    """
    All project settings loaded from .env file
    Pydantic validates all values automatically!
    """

    # ── Azure OpenAI ──────────────────────
    AZURE_OPENAI_KEY        : str
    AZURE_OPENAI_ENDPOINT   : str
    AZURE_OPENAI_API_VERSION: str
    AZURE_OPENAI_DEPLOYMENT : str

    # ── Database ──────────────────────────
    DATABASE_URL: str

    # ── API ───────────────────────────────
    API_HOST: str = "127.0.0.1"
    API_PORT: int = 8000
    API_URL : str = "http://127.0.0.1:8000"

    # ── Langfuse ──────────────────────────
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_HOST      : str = "https://cloud.langfuse.com"

    class Config:
        env_file = ".env"

# single instance used everywhere
settings = Settings()