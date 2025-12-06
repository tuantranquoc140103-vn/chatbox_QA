"""
Application configuration settings.
"""
import os
from dotenv import load_dotenv
from typing import Optional

# Load environment variables from .env file
load_dotenv()

class Settings:
    """Application settings loaded from environment variables."""
    
    # Qdrant Configuration
    QDRANT_API_BASE: str = os.getenv("QDRANT_API_BASE", "http://localhost:6333")
    DEFAULT_TOP_K: int = int(os.getenv("DEFAULT_TOP_K", "8"))
    DEFAULT_SCORE_THRESHOLD: float = float(os.getenv("DEFAULT_SCORE_THRESHOLD", "0.25"))
    QDRANT_CLIENT_TIMEOUT: int = int(os.getenv("QDRANT_CLIENT_TIMEOUT", "300")) # New: Qdrant client timeout in seconds
    QDRANT_UPSERT_BATCH_SIZE = 100
    
    # OpenAI Embedding Configuration
    OPENAI_EMBEDDING_API_BASE: str = os.getenv("OPENAI_EMBEDDING_API_BASE", "https://api.openai.com/v1")
    OPENAI_EMBEDDING_API_KEY: Optional[str] = os.getenv("OPENAI_EMBEDDING_API_KEY")
    OPENAI_EMBEDDING_MODEL: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-ada-002")
    OPENAI_EMBEDDING_DIMENSIONS: int = int(os.getenv("OPENAI_EMBEDDING_DIMENSIONS", "1536"))
    
    # OpenAI LLM Configuration
    OPENAI_LLM_API_BASE: str = os.getenv("OPENAI_LLM_API_BASE", "https://api.openai.com/v1")
    OPENAI_LLM_API_KEY: Optional[str] = os.getenv("OPENAI_LLM_API_KEY")
    OPENAI_LLM_MODEL: str = os.getenv("OPENAI_LLM_MODEL", "gpt-4o")
    OPENAI_LLM_MAX_TOKENS: int = int(os.getenv("OPENAI_LLM_MAX_TOKENS", "1000"))
    OPENAI_LLM_TEMPERATURE: float = float(os.getenv("OPENAI_LLM_TEMPERATURE", "0.7"))
    
    # Application Configuration
    DEFAULT_CHUNK_SIZE: int = int(os.getenv("DEFAULT_CHUNK_SIZE", "1000"))
    DEFAULT_CHUNK_OVERLAP: int = int(os.getenv("DEFAULT_CHUNK_OVERLAP", "200"))
    
    # Validate required environment variables
    @classmethod
    def validate(cls):
        """Validate that required environment variables are set."""
        errors = []
        if not cls.OPENAI_EMBEDDING_API_KEY:
            errors.append("OPENAI_EMBEDDING_API_KEY is required")
        if not cls.OPENAI_LLM_API_KEY:
            errors.append("OPENAI_LLM_API_KEY is required")
        
        if errors:
            raise ValueError(f"Missing required environment variables: {', '.join(errors)}")

# Create a singleton instance
settings = Settings()
settings.validate()