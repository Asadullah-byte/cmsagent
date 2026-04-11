from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "CMS Agent"
    PREFIX: str = "/api"
    API_VERSION: str = "v1"
    SUPABASE_URL: str
    SUPABASE_KEY: str
    DATABASE_URL: str
    ALLOWED_IP: str
    REDIS_URL: str
    GOOGLE_GENAI_USE_VERTEXAI: bool
    GOOGLE_API_KEY: str
    HASH_STR: str
    SESSION_SECRET_KEY: str
    SESSION_ALGORITHM: str
    ZENDESK_SUBDOMAIN: str
    ZENDESK_EMAIL: str
    ZENDESK_API_TOKEN: str
    ZENDESK_TIMEOUT_SECONDS: int | None = 15
    PAGEINDEX_API_KEY: str
    @property
    def API_V1_STR(self) -> str:
        return f"{self.PREFIX}/{self.API_VERSION}"

    class Config:
        env_file = ".env"


try:
    settings = Settings()
except Exception as e:
    raise RuntimeError(f"Failed to load settings: {e}") from e
