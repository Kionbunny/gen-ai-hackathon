from pydantic_settings import BaseSettings
from pydantic import Field
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # starting with Azure AI Foundry settings
    azure_ai_endpoint: str = Field(default="", env="AZURE_AI_ENDPOINT")
    azure_ai_api_key: str = Field(default="", env="AZURE_AI_API_KEY")
    azure_ai_deployment: str = Field(default="claude-opus-4-8", env="AZURE_AI_DEPLOYMENT")

    # App
    app_env: str = Field(default="development", env="APP_ENV")
    app_port: int = Field(default=8000, env="APP_PORT")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

    # Knowledge Base
    chroma_persist_dir: str = Field(default="./data/chroma_db", env="CHROMA_PERSIST_DIR")
    embedding_model: str = Field(default="all-MiniLM-L6-v2", env="EMBEDDING_MODEL")

    # Agent thresholds
    auto_resolve_confidence_threshold: float = Field(default=0.75, env="AUTO_RESOLVE_CONFIDENCE_THRESHOLD")
    max_resolution_retries: int = Field(default=2, env="MAX_RESOLUTION_RETRIES")

    # ITSM
    itsm_base_url: str = Field(default="http://localhost:9000", env="ITSM_BASE_URL")
    itsm_api_key: str = Field(default="mock-key", env="ITSM_API_KEY")

    # Notifications
    slack_webhook_url: str = Field(default="", env="SLACK_WEBHOOK_URL")
    notification_email: str = Field(default="helpdesk@company.com", env="NOTIFICATION_EMAIL")

settings = Settings()
