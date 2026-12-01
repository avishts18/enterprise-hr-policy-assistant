"""Centralized Enterprise Configuration using Pydantic Settings."""
import os
from typing import Optional, Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App General Settings
    APP_ENV: str = Field(default="development", description="Application Environment")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    
    # LLM Settings
    LLM_PROVIDER: Literal["gemini", "azure_openai", "mock"] = Field(
        default="gemini",
        description="LLM Provider. Options: 'gemini', 'azure_openai', 'mock'"
    )
    PRIMARY_MODEL: str = Field(default="gemini-flash-lite-latest")
    FALLBACK_MODEL: str = Field(default="gemini-3.8-flash")
    TEMPERATURE: float = Field(default=0.1)
    MAX_TOKENS: int = Field(default=1024)
    
    # API Keys & Endpoints
    GEMINI_API_KEY: Optional[str] = Field(default=None)
    AZURE_OPENAI_ENDPOINT: Optional[str] = Field(default=None)
    AZURE_OPENAI_API_KEY: Optional[str] = Field(default=None)
    AZURE_OPENAI_DEPLOYMENT_NAME: Optional[str] = Field(default="gpt-4o-mini")
    AZURE_OPENAI_API_VERSION: str = Field(default="2024-06-01")
    
    # Embedding Settings
    EMBEDDING_MODEL: str = Field(default="all-MiniLM-L6-v2")
    EMBEDDING_DIMENSION: int = Field(default=384)
    
    # Qdrant Vector DB Settings
    QDRANT_MODE: Literal["local", "memory", "cloud"] = Field(default="local")
    QDRANT_LOCAL_PATH: str = Field(default="./data/qdrant_db")
    QDRANT_URL: Optional[str] = Field(default=None)
    QDRANT_API_KEY: Optional[str] = Field(default=None)
    QDRANT_COLLECTION_NAME: str = Field(default="hr_policy_embeddings")
    
    # Chunking Parameters
    CHUNK_SIZE: int = Field(default=600, description="Chunk size in characters")
    CHUNK_OVERLAP: int = Field(default=100, description="Chunk overlap in characters")
    
    # Hybrid Retrieval & Reranker
    RETRIEVAL_TOP_K_DENSE: int = Field(default=6)
    RETRIEVAL_TOP_K_BM25: int = Field(default=6)
    RERANK_TOP_K: int = Field(default=4)
    RERANKER_MODEL: str = Field(default="ms-marco-TinyBERT-L-2-v2")
    
    # AI Security & Guardrails
    ENABLE_MODEL_ARMOR: bool = Field(default=True)
    ENABLE_SCOPE_GUARDRAIL: bool = Field(default=True)
    ENABLE_SEMANTIC_CACHE: bool = Field(default=True)
    SEMANTIC_CACHE_SIMILARITY_THRESHOLD: float = Field(default=0.92)
    
    # Observability
    LANGCHAIN_TRACING_V2: bool = Field(default=False)
    LANGCHAIN_API_KEY: Optional[str] = Field(default=None)
    LANGCHAIN_PROJECT: str = Field(default="hr-policy-assistant")
    
    # Azure Identity / Key Vault
    AZURE_CLIENT_ID: Optional[str] = Field(default=None)
    AZURE_CLIENT_SECRET: Optional[str] = Field(default=None)
    AZURE_TENANT_ID: Optional[str] = Field(default=None)
    AZURE_KEY_VAULT_NAME: Optional[str] = Field(default=None)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


# Instantiate singleton settings
settings = Settings()

