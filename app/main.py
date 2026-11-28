from __future__ import annotations

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, Field

from app.gateway import chat, metrics

app = FastAPI(title="LLM Gateway", version="0.1.0")


class Message(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(BaseModel):
    messages: list[Message] = Field(default_factory=list)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "service": "llm-gateway"}


@app.get("/metrics")
def get_metrics() -> dict:
    return metrics()


@app.post("/chat")
def chat_endpoint(req: ChatRequest) -> dict:
    return chat([m.model_dump() for m in req.messages])
