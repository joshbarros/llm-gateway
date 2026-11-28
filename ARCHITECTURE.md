# Architecture — LLM Gateway

A cost-aware gateway in front of any OpenAI-compatible model: caching, fallback and metrics.

## Diagram

```mermaid
flowchart LR
  REQ[messages] --> H{"cache hit?"}
  H -- yes --> OUT["answer (cached)"]
  H -- no --> P["primary model"]
  P -- error --> B["backup model"]
  P --> OUT
  B --> OUT
  OUT --> M["metrics: cost · latency · by_model"]
  OUT -. store .-> C[(TTL cache)]
```

## Components

| Component | Responsibility |
|-----------|----------------|
| Cache | TTL + size-bounded, keyed by message hash |
| Router | Primary model, automatic backup on failure |
| Meter | Per-model token cost + latency |
| Metrics | `/metrics` for cost, cache-hit rate, fallbacks |

## Key decisions

- **Cache the cheap thing** — repeated prompts shouldn't hit the model twice.
- **Failover, not failure** — a provider outage degrades to the backup model.
- **Cost is a metric** — every call reports dollars, so a regression is visible.
