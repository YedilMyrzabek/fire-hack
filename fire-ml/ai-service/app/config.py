from openai import AsyncOpenAI
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str
    openai_model: str = "gpt-4o"
    batch_concurrency: int = 10
    max_retries: int = 3
    retry_min_wait: float = 1.0
    retry_max_wait: float = 10.0
    max_description_length: int = 5000
    max_image_size_bytes: int = 15_000_000
    max_images_per_ticket: int = 5
    ocr_languages: str = "rus+kaz+eng"
    log_level: str = "INFO"
    log_file: str = "logs/app.log"
    redis_url: str = "redis://redis:6379/0"
    redis_ttl_seconds: int = 3600
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""
    sms_priority_threshold: int = 7


settings = Settings()
openai_client = AsyncOpenAI(api_key=settings.openai_api_key)
