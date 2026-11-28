# LLM Gateway

A **cost-aware LLM gateway**: caching, model fallback and usage/cost metrics over any OpenAI-compatible endpoint.

![license](https://img.shields.io/badge/license-MIT-blue)
![python](https://img.shields.io/badge/python-3.11%2B-blue)
![CI](https://github.com/joshbarros/llm-gateway/actions/workflows/ci.yml/badge.svg)

## Why

Calling a model directly is easy. Doing it *in production* means caching repeats, failing over when a provider is down, and knowing what it costs. This gateway makes those three things explicit.

## What it does

- **Caching** — identical requests within `CACHE_TTL_SECONDS` are served from an in-memory cache.
- **Fallback** — if the primary model fails, it retries the backup model automatically.
- **Metrics** — requests, cache hits, fallbacks, total cost (USD) and avg latency, per model.

## API

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | liveness |
| POST | `/chat` | `{messages}` → `{answer, model, mode, cached, latency_ms}` |
| GET | `/metrics` | usage + cost summary |

## Run

```bash
cp .env.example .env   # add OPENROUTER_API_KEY
uv run uvicorn app.main:app --reload --port 8000
```

## The idea

Cost and latency are product requirements, not footnotes. This is the thin, boring layer that
keeps an LLM feature cheap and reliable — and the kind of thing a "production AI" team expects you
to have built.
