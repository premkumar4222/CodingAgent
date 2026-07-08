import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    # LLM Config
    OPENAI_API_KEY: str = Field(default="", validation_alias="openai_api_key")
    OPENAI_API_BASE: str = Field(default="https://api.openai.com/v1", validation_alias="openai_api_base")
    GEMINI_API_KEY: str = Field(default="", validation_alias="gemini_api_key")
    HUGGINGFACE_API_KEY: str = Field(default="", validation_alias="huggingface_api_key")
    
    DEFAULT_LLM_PROVIDER: str = Field(default="openai", validation_alias="default_llm_provider")
    DEFAULT_LLM_MODEL: str = Field(default="gpt-4o", validation_alias="default_llm_model")

    # Vector DB
    QDRANT_HOST: str = Field(default="localhost", validation_alias="qdrant_host")
    QDRANT_PORT: int = Field(default=6333, validation_alias="qdrant_port")
    QDRANT_API_KEY: str = Field(default="", validation_alias="qdrant_api_key")
    QDRANT_IN_MEMORY: bool = Field(default=True, validation_alias="qdrant_in_memory")

    # Neo4j Graph DB
    NEO4J_URI: str = Field(default="bolt://localhost:7687", validation_alias="neo4j_uri")
    NEO4J_USER: str = Field(default="neo4j", validation_alias="neo4j_user")
    NEO4J_PASSWORD: str = Field(default="password", validation_alias="neo4j_password")
    NEO4J_FALLBACK_IN_MEMORY: bool = Field(default=True, validation_alias="neo4j_fallback_in_memory")

    # SQL Metadata Database (default is local sqlite)
    DATABASE_URL: str = Field(default="sqlite:///./sttm_metadata.db", validation_alias="database_url")

    # Server Info
    HOST: str = Field(default="0.0.0.0", validation_alias="host")
    PORT: int = Field(default=8001, validation_alias="port")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

# Load global settings instance
settings = Settings()
