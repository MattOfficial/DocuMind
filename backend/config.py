"""Application configuration — loads .env and exposes a settings singleton."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Resolve paths relative to this file
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    """Central configuration object."""

    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    CHAT_MODEL: str = "gpt-4o-mini"

    # Chunking
    CHUNK_SIZE: int = 500       # tokens (approximate via chars ÷ 4)
    CHUNK_OVERLAP: int = 50

    # Retrieval
    DOC_TOP_K: int = 5
    MEMORY_TOP_K: int = 3

    # Paths
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    SQLITE_DB: Path = BASE_DIR / "documind.db"
    VECTOR_DIR: Path = BASE_DIR / "vector_data"

    def __init__(self) -> None:
        self.UPLOAD_DIR.mkdir(exist_ok=True)

    def validate(self) -> None:
        if not self.OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY is not set. "
                "Copy .env.example → .env and add your key."
            )


settings = Settings()
