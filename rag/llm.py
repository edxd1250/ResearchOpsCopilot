from __future__ import annotations
import os
import time
from typing import List, Dict, Any

from configs.logging import get_logger, log_event
from configs.settings import LLM_MODEL

logger = get_logger(__name__)


class LLMClient:
    def __init__(self, model: str = LLM_MODEL):
        self.model = model
        self.enabled = bool(os.getenv("OPENAI_API_KEY"))
        self._client = None
        if self.enabled:
            from openai import OpenAI

            self._client = OpenAI()

    def generate(self, question: str, contexts: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not self.enabled:
            return {
                "text": "LLM not configured.",
                "usage": None,
                "latency_ms": 0,
            }

        system = (
            "You are a precise assistant. Answer using only the provided context. "
            "If the context is insufficient, say 'I don't know'."
        )
        context_block = "\n\n".join(
            f"[chunk_id={c['chunk_id']}] {c['text']}" for c in contexts
        )
        user = f"Question: {question}\n\nContext:\n{context_block}"

        t0 = time.perf_counter()
        resp = self._client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
        )
        latency_ms = int((time.perf_counter() - t0) * 1000)

        text = resp.choices[0].message.content.strip()
        usage = getattr(resp, "usage", None)

        log_event(
            logger,
            "generation",
            model=self.model,
            latency_ms=latency_ms,
            prompt_tokens=getattr(usage, "prompt_tokens", None),
            completion_tokens=getattr(usage, "completion_tokens", None),
        )

        return {
            "text": text,
            "usage": usage,
            "latency_ms": latency_ms,
        }

