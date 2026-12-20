"""Ücretsiz LLM sağlayıcıları ve yedekli zincir."""
from __future__ import annotations

import json
import os
from typing import AsyncIterator, Mapping, Protocol

import httpx

from .config import Settings


class ProviderError(Exception):
    pass


class RateLimited(ProviderError):
    pass


class AllProvidersFailed(Exception):
    pass


class Provider(Protocol):
    name: str
    trains_on_data: bool

    def stream(self, system: str, user: str) -> AsyncIterator[str]: ...


class OpenAICompatProvider:
    def __init__(self, name: str, base_url: str, api_key: str, model: str,
                 trains_on_data: bool = False, transport: httpx.AsyncBaseTransport | None = None,
                 timeout: float = 8.0):
        self.name, self.base_url, self.api_key, self.model = name, base_url.rstrip("/"), api_key, model
        self.trains_on_data, self._transport, self._timeout = trains_on_data, transport, timeout

    async def stream(self, system: str, user: str) -> AsyncIterator[str]:
        body = {"model": self.model, "stream": True, "temperature": 0,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=self._timeout) as client:
                async with client.stream("POST", f"{self.base_url}/chat/completions",
                                         json=body, headers=headers) as resp:
                    if resp.status_code == 429:
                        raise RateLimited(f"{self.name}: 429")
                    if resp.status_code >= 400:
                        raise ProviderError(f"{self.name}: HTTP {resp.status_code}")
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            return
                        try:
                            delta = json.loads(data)["choices"][0]["delta"].get("content")
                        except (ValueError, KeyError, IndexError):
                            continue
                        if delta:
                            yield delta
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: {e}") from e


class ProviderChain:
    def __init__(self, providers: list[Provider]):
        self.providers = providers

    async def stream(self, system: str, user: str, safe_user: str | None = None) -> AsyncIterator[str]:
        """safe_user: eğitimde kullanan sağlayıcılara gidecek, ekran durumu içermeyen metin."""
        last: Exception | None = None
        for p in self.providers:
            started = False
            try:
                u = safe_user if (p.trains_on_data and safe_user is not None) else user
                async for chunk in p.stream(system, u):
                    started = True
                    yield chunk
            except ProviderError as e:
                if started:
                    raise
                last = e
                continue
            if started:
                return
        raise AllProvidersFailed(str(last) if last else "kullanılabilir sağlayıcı yok")


# Model adları sık değişir: ortam değişkeniyle (GROQ_MODEL vb.) değiştirilebilir, okulda doğrula.
_SPECS = [
    ("groq", "groq_key", "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile", False),
    ("cerebras", "cerebras_key", "https://api.cerebras.ai/v1", "llama-3.3-70b", False),
    ("nvidia", "nvidia_key", "https://integrate.api.nvidia.com/v1", "meta/llama-3.3-70b-instruct", False),
    ("gemini", "gemini_key", "https://generativelanguage.googleapis.com/v1beta/openai",
     "gemini-2.5-flash-lite", True),
]


def build_chain(settings: Settings, env: Mapping[str, str] | None = None) -> ProviderChain:
    e = os.environ if env is None else env
    providers: list[Provider] = []
    for name, attr, base, model, trains in _SPECS:
        key = getattr(settings, attr)
        if key:
            providers.append(OpenAICompatProvider(name, base, key, e.get(f"{name.upper()}_MODEL", model), trains))
    if settings.ollama_model:
        providers.append(OpenAICompatProvider("ollama", "http://localhost:11434/v1", "ollama",
                                              settings.ollama_model, timeout=30.0))
    return ProviderChain(providers)
