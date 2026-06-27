"""Configuration management using pydantic-settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Discord
    discord_token: str

    # OpenAI
    openai_api_key: str

    # Pinecone
    pinecone_api_key: str
    pinecone_index_name: str = "pebble"

    # GitHub
    github_token: str = ""

    # Notion
    notion_token: str = ""

    # Google Docs
    google_credentials_path: str = ""

    # Weather
    openweather_api_key: str = ""

    # News
    news_api_key: str = ""

    # Bot settings
    bot_log_level: str = "INFO"
    conversation_max_messages: int = 20
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 200
    rag_top_k: int = 5

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
