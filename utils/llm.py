"""LLM setup and configuration using Gemini."""

from pydantic_ai.models.google import GoogleModel
from pydantic_ai.providers.google import GoogleProvider
from config import Config


def get_gemini_model() -> GoogleModel:
    """Get configured Gemini model instance.

    Returns:
        GoogleModel instance configured with API key and model name

    Raises:
        RuntimeError: If GOOGLE_API_KEY is not set
    """
    # Validate configuration
    Config.validate()

    # Initialize provider with API key
    provider = GoogleProvider(api_key=Config.GOOGLE_API_KEY)

    # Create and return model
    model = GoogleModel(Config.MODEL_NAME, provider=provider)

    return model
