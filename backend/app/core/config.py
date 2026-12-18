from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All app configuration lives here. Values come from environment variables or a .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "OpsPilot"
    environment: str = "local"   # local | staging | production
    log_level: str = "INFO"
    database_url: str

    knowledge_path: str = "../knowledge"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    embedding_cache_dir: str = "~/.cache/fastembed"


    llm_base_url: str = "http://localhost:4000"
    llm_api_key: str
    llm_model: str = "agent-main"
    shop_base_url: str = "http://localhost:8001"
    shop_log_path: str = "../logs/shoplite.jsonl"
    github_repo: str = ""
    github_token: str = ""
    github_deploy_path: str = "target_app"

    reranker_model: str = "Xenova/ms-marco-MiniLM-L-6-v2"
    rerank_min_score: float = 0.0 


@lru_cache
def get_settings() -> Settings:
    """Create Settings once, then reuse it everywhere."""
    return Settings()