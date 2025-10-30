"""Configuration management for SQL Answer Engine."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration."""

    # Google API Configuration
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    MODEL_NAME: str = os.getenv("MODEL_NAME", "gemini-2.5-flash")

    # Metadata Store
    METADATA_DB_PATH: str = os.getenv("METADATA_DB_PATH", "./metadata.db")

    # Default Settings
    DEFAULT_SAMPLE_ROWS: int = int(os.getenv("DEFAULT_SAMPLE_ROWS", "5"))

    # Query Settings
    MAX_RETRY_ATTEMPTS: int = 3
    QUERY_TIMEOUT: int = 30  # seconds

    @classmethod
    def validate(cls) -> None:
        """Validate required configuration."""
        if not cls.GOOGLE_API_KEY:
            raise RuntimeError(
                "GOOGLE_API_KEY not set. Please set your Google API key in the .env file."
            )

    @classmethod
    def get_metadata_db_path(cls) -> Path:
        """Get the metadata database path as a Path object."""
        return Path(cls.METADATA_DB_PATH).resolve()


# Validate configuration on import
try:
    Config.validate()
except RuntimeError:
    # Don't fail on import, let commands handle validation
    pass
