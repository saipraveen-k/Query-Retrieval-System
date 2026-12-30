from functools import lru_cache

from openai import AsyncOpenAI

from app.core.config import settings


@lru_cache
def get_openai() -> AsyncOpenAI:
    """One shared client, created on first use so the app can start without a key."""
    return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
