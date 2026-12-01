from functools import lru_cache

from django.conf import settings
from openai import OpenAI


@lru_cache(maxsize=1)
def get_openai_client():

    if not settings.OPENAI_API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY is missing from the environment."
        )

    return OpenAI(
        api_key=settings.OPENAI_API_KEY
    )