"""Pluggable text-model interface for generation and answering.

Nothing here calls a hosted API. ``OpenAICompatibleModel`` targets a server the
user runs locally (llama.cpp ``server``, Ollama, vLLM) that exposes the
OpenAI-style ``/v1/chat/completions`` endpoint.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Protocol


class TextModel(Protocol):
    def complete(self, prompt: str) -> str: ...


class OpenAICompatibleModel:
    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:8080/v1",
        temperature: float = 0.0,
        timeout: float = 120.0,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.temperature = temperature
        self.timeout = timeout

    def complete(self, prompt: str) -> str:
        body = json.dumps(
            {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": self.temperature,
            }
        ).encode()
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            payload = json.loads(resp.read())
        return str(payload["choices"][0]["message"]["content"])
