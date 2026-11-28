from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

# Rough $ per 1M tokens (input, output) for cost estimation.
PRICE_PER_1M = {
    "deepseek/deepseek-chat": (0.14, 0.28),
    "meta-llama/llama-3.3-70b-instruct": (0.25, 0.4),
}


@dataclass(frozen=True)
class Settings:
    openrouter_api_key: str | None
    openrouter_base: str
    primary_model: str
    backup_model: str
    cache_ttl: int


def get_settings() -> Settings:
    return Settings(
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
        openrouter_base=os.getenv("OPENROUTER_BASE", "https://openrouter.ai/api/v1"),
        primary_model=os.getenv("PRIMARY_MODEL", "deepseek/deepseek-chat"),
        backup_model=os.getenv("BACKUP_MODEL", "meta-llama/llama-3.3-70b-instruct"),
        cache_ttl=int(os.getenv("CACHE_TTL_SECONDS", "300")),
    )


settings = get_settings()


def price(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    ip, op = PRICE_PER_1M.get(model, (0.5, 0.5))
    return (prompt_tokens / 1_000_000) * ip + (completion_tokens / 1_000_000) * op
