"""HTTP helpers with retry logic."""
from __future__ import annotations

from typing import Any

import requests
from tenacity import retry, stop_after_attempt, wait_exponential


class WebError(RuntimeError):
    """Raised when web fetching fails."""


@retry(wait=wait_exponential(multiplier=1, min=1, max=10), stop=stop_after_attempt(3))
def get_json(url: str, **kwargs: Any) -> Any:
    response = requests.get(url, timeout=10, **kwargs)
    response.raise_for_status()
    return response.json()


@retry(wait=wait_exponential(multiplier=1, min=1, max=10), stop=stop_after_attempt(3))
def get_text(url: str, **kwargs: Any) -> str:
    response = requests.get(url, timeout=10, **kwargs)
    response.raise_for_status()
    return response.text
