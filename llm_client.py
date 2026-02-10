"""OpenAI client wrapper with retries."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List
import os
import random
import time

from dotenv import load_dotenv
from openai import OpenAI, APIConnectionError, APITimeoutError, InternalServerError, RateLimitError


@dataclass
class OpenAIClientWrapper:
    """Wrapper for OpenAI chat completions with basic retry logic."""

    model: str | None = None
    max_retries: int = 5
    base_delay: float = 1.0

    def __post_init__(self) -> None:
        load_dotenv()
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY is not set. Add it to your environment or .env file.")
        if not self.model:
            self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.client = OpenAI(api_key=api_key)

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.2,
        max_tokens: int = 1000,
    ) -> str:
        """Send a chat completion request and return the assistant text."""
        last_err: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
                content = response.choices[0].message.content or ""
                return content.strip()
            except (RateLimitError, APIConnectionError, APITimeoutError, InternalServerError) as exc:
                last_err = exc
                sleep_s = self.base_delay * (2 ** attempt) + random.random()
                time.sleep(sleep_s)
        raise last_err if last_err else RuntimeError("OpenAI request failed after retries.")
