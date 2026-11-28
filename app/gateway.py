from __future__ import annotations

import hashlib
import threading
import time
from typing import Any

import httpx

from app.config import price, settings

_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_cache_lock = threading.Lock()
_metrics: dict[str, Any] = {
    "requests": 0,
    "cache_hits": 0,
    "fallbacks": 0,
    "total_cost": 0.0,
    "latency_ms": [],
    "by_model": {},
}


def _cache_key(messages: list[dict]) -> str:
    return hashlib.sha256(repr(messages).encode()).hexdigest()


def _cached(key: str) -> dict[str, Any] | None:
    with _cache_lock:
        if key in _cache:
            ts, val = _cache[key]
            if time.time() - ts < settings.cache_ttl:
                return val
            del _cache[key]
    return None


def _store(key: str, val: dict[str, Any]) -> None:
    with _cache_lock:
        _cache[key] = (time.time(), val)
        if len(_cache) > 256:
            for old in sorted(_cache, key=lambda k: _cache[k][0])[:64]:
                del _cache[old]


def _record(model: str, prompt_tokens: int, completion_tokens: int, latency_ms: float) -> None:
    cost = price(model, prompt_tokens, completion_tokens)
    _metrics["total_cost"] += cost
    _metrics["latency_ms"].append(latency_ms)
    m = _metrics["by_model"].setdefault(model, {"calls": 0, "cost": 0.0})
    m["calls"] += 1
    m["cost"] += cost


def _call(model: str, messages: list[dict]) -> tuple[str, int, int, float]:
    t0 = time.time()
    with httpx.Client(timeout=40) as client:
        resp = client.post(
            f"{settings.openrouter_base}/chat/completions",
            headers={"authorization": f"Bearer {settings.openrouter_api_key}", "content-type": "application/json"},
            json={"model": model, "messages": messages, "temperature": 0.3, "max_tokens": 400},
        )
        resp.raise_for_status()
        data = resp.json()
    latency = (time.time() - t0) * 1000
    usage = data.get("usage", {})
    return data["choices"][0]["message"]["content"], usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0), latency


def chat(messages: list[dict]) -> dict[str, Any]:
    key = _cache_key(messages)
    _metrics["requests"] += 1

    hit = _cached(key)
    if hit:
        _metrics["cache_hits"] += 1
        return {**hit, "cached": True, "mode": "cache"}

    # Try primary, then fall back to backup.
    for model in (settings.primary_model, settings.backup_model):
        try:
            content, pt, ct, latency = _call(model, messages)
            _record(model, pt, ct, latency)
            out = {"answer": content, "model": model, "cached": False, "mode": "llm", "latency_ms": round(latency, 1)}
            _store(key, out)
            return out
        except Exception as exc:  # noqa: BLE001
            if model == settings.primary_model:
                _metrics["fallbacks"] += 1
                continue
            return {"answer": f"All models unavailable: {type(exc).__name__}", "model": None, "mode": "error"}

    return {"answer": "No models configured.", "model": None, "mode": "error"}


def metrics() -> dict[str, Any]:
    lat = _metrics["latency_ms"]
    avg = round(sum(lat) / len(lat), 1) if lat else 0
    return {
        "requests": _metrics["requests"],
        "cache_hits": _metrics["cache_hits"],
        "fallbacks": _metrics["fallbacks"],
        "total_cost_usd": round(_metrics["total_cost"], 4),
        "avg_latency_ms": avg,
        "by_model": _metrics["by_model"],
    }
