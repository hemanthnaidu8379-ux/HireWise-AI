"""Google Gemini LLM client wrapper built with LangChain."""

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import get_settings


class AIConfigurationError(RuntimeError):
    """Raised when the Gemini API key is missing or still uses the placeholder."""


def get_gemini_llm(temperature: float = 0.2) -> ChatGoogleGenerativeAI:
    """Create a configured ChatGoogleGenerativeAI instance."""
    settings = get_settings()
    if not settings.is_gemini_configured:
        raise AIConfigurationError(
            "Google Gemini API key is not configured. "
            "Copy backend/.env.example to backend/.env and set GOOGLE_API_KEY "
            "to your key from Google AI Studio."
        )

    return ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.google_api_key,
        temperature=temperature,
    )
