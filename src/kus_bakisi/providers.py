"""Ücretsiz LLM sağlayıcıları ve yedekli zincir."""
from __future__ import annotations

import asyncio
import base64
from contextvars import ContextVar
import json
import os
from typing import AsyncIterator, Mapping, Protocol

import httpx

from .config import Settings


class ProviderError(Exception):
    pass


class RateLimited(ProviderError):
    def __init__(self, msg: str = "", retry_after: float | None = None):
        super().__init__(msg)
        self.retry_after = retry_after


# Planlayıcı zor cümlede "medium" yapar; düşünme yalnızca destekleyen modelde artar.
EFFORT: ContextVar[str] = ContextVar("kus_effort", default="low")


def reasoning_options(name: str, model: str) -> dict:
    """Düşünen modeller: planı geciktirmesin, düşünce metni komut sanılmasın."""
    if "gpt-oss" in model:
        return {"reasoning_effort": EFFORT.get(), **({"include_reasoning": False} if name == "groq" else {})}
    if name == "groq" and "qwen3" in model:
        return {"reasoning_effort": "none"}
    return {}


class ThinkFilter:
    """Akıştaki <think>…</think> bölümünü atar; etiket parçalara bölünmüş gelse de çalışır."""

    def __init__(self) -> None:
        self._buf, self._in = "", False

    def feed(self, chunk: str) -> str:
        self._buf += chunk
        out = ""
        while True:
            tag = "</think>" if self._in else "<think>"
            i = self._buf.find(tag)
            if i >= 0:
                if not self._in:
                    out += self._buf[:i]
                self._buf, self._in = self._buf[i + len(tag):], not self._in
                continue
            keep = next((k for k in range(min(len(tag) - 1, len(self._buf)), 0, -1) if tag.startswith(self._buf[-k:])), 0)
            cut = len(self._buf) - keep
            if not self._in:
                out += self._buf[:cut]
            self._buf = self._buf[cut:]
            return out

    def flush(self) -> str:
        rest = "" if self._in else self._buf
        self._buf = ""
        return rest


def _retry_after(headers) -> float | None:
    try:
        return max(0.0, float(headers.get("retry-after", "")))
    except ValueError:
        return None


class AllProvidersFailed(Exception):
    pass


class Provider(Protocol):
    name: str
    trains_on_data: bool

    def stream(self, system: str, user: str, image_png: bytes | None = None) -> AsyncIterator[str]: ...


class OpenAICompatProvider:
    def __init__(self, name: str, base_url: str, api_key: str, model: str,
                 trains_on_data: bool = False, transport: httpx.AsyncBaseTransport | None = None,
                 timeout: float = 8.0):
        self.name, self.base_url, self.api_key, self.model = name, base_url.rstrip("/"), api_key, model
        self.trains_on_data, self._transport, self._timeout = trains_on_data, transport, timeout

    async def stream(self, system: str, user: str, image_png: bytes | None = None) -> AsyncIterator[str]:
        content: object = user
        if image_png is not None:
            uri = "data:image/png;base64," + base64.b64encode(image_png).decode()
            content = [{"type": "text", "text": user}, {"type": "image_url", "image_url": {"url": uri}}]
        body = {"model": self.model, "stream": True, "temperature": 0,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}],
                **reasoning_options(self.name, self.model)}
        think = ThinkFilter()
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(transport=self._transport, timeout=self._timeout if EFFORT.get() == "low" else max(self._timeout, 20.0)) as client:
                async with client.stream("POST", f"{self.base_url}/chat/completions",
                                         json=body, headers=headers) as resp:
                    if resp.status_code == 429:
                        raise RateLimited(f"{self.name}: 429", _retry_after(resp.headers))
                    if resp.status_code >= 400:
                        raise ProviderError(f"{self.name}: HTTP {resp.status_code}")
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[5:].strip()
                        if data == "[DONE]":
                            break
                        try:
                            delta = json.loads(data)["choices"][0]["delta"].get("content")
                        except (ValueError, KeyError, IndexError):
                            continue
                        delta = think.feed(delta) if delta else ""
                        if delta:
                            yield delta
                    rest = think.flush()
                    if rest:
                        yield rest
        except httpx.HTTPError as e:
            raise ProviderError(f"{self.name}: {e}") from e


MAX_RATE_WAIT = 20.0        # ücretsiz dakika sınırı dolunca en çok bu kadar bekle (bir kez)


class ProviderChain:
    def __init__(self, providers: list[Provider], sleep=asyncio.sleep):
        self.providers, self._sleep = providers, sleep
        self.used: Provider | None = None

    async def stream(self, system: str, user: str, safe_user: str | None = None,
                     image_png: bytes | None = None) -> AsyncIterator[str]:
        """safe_user: eğitimde kullanan sağlayıcılara gidecek, ekran durumu içermeyen metin."""
        last: Exception | None = None
        providers = self.providers if image_png is None else [p for p in self.providers if getattr(p, "trains_on_data", None) is False]
        if not providers:
            raise AllProvidersFailed("görüntü için eğitimde kullanmayan sağlayıcı yok")
        waits: list[tuple[float, Provider]] = []
        queue = list(providers)
        retried = False
        while queue or (waits and not retried):
            if not queue:                       # hepsi dolu: en kısa bekleyeni bir kez yeniden dene
                delay, p = min(waits, key=lambda w: w[0])
                retried = True
                await self._sleep(delay)
            else:
                p = queue.pop(0)
            started = False
            try:
                u = safe_user if (getattr(p, "trains_on_data", None) is not False and safe_user is not None) else user
                extra = {} if image_png is None else {"image_png": image_png}
                async for chunk in p.stream(system, u, **extra):
                    started = True
                    self.used = p
                    yield chunk
            except ProviderError as e:
                if started:
                    raise
                last = e
                after = getattr(e, "retry_after", None)
                if after is not None and after <= MAX_RATE_WAIT:
                    waits.append((after, p))
                continue
            if started:
                return
        raise AllProvidersFailed(str(last) if last else "kullanılabilir sağlayıcı yok")


# Model adları sık değişir (son kontrol: 2026-12-22, sağlayıcıların kendi sayfaları); GROQ_MODEL vb. ile değiştirilebilir.
GROQ_ALTS = ["qwen/qwen3.8-27b", "openai/gpt-oss-20b"]

# Son alan: girdiyi ürün/model geliştirmede kullanabilir mi? True ise ekran, sayfa ve profil içeriği GÖNDERİLMEZ.
# NVIDIA API Trial Terms 3.3 buna izin veriyor; ücretsiz Gemini de öyle.
_SPECS = [
    ("groq", "groq_key", "https://api.groq.com/openai/v1", "openai/gpt-oss-120b", False),
    ("cerebras", "cerebras_key", "https://api.cerebras.ai/v1", "gpt-oss-120b", False),
    ("nvidia", "nvidia_key", "https://integrate.api.nvidia.com/v1", "openai/gpt-oss-120b", True),
    ("gemini", "gemini_key", "https://generativelanguage.googleapis.com/v1beta/openai",
     "gemini-3.5-flash-lite", True),
]


def build_chain(settings: Settings, env: Mapping[str, str] | None = None) -> ProviderChain:
    e = os.environ if env is None else env
    providers: list[Provider] = []
    for name, attr, base, model, trains in _SPECS:
        key = getattr(settings, attr)
        if key:
            providers.append(OpenAICompatProvider(name, base, key, e.get(f"{name.upper()}_MODEL", model), trains))
            if name == "groq" and f"{name.upper()}_MODEL" not in e:
                # Groq hız sınırı modele özeldir: 429'da sıradaki modele geçilir.
                for alt in GROQ_ALTS:
                    providers.append(OpenAICompatProvider(name, base, key, alt, trains))
    if settings.ollama_model:
        providers.append(OpenAICompatProvider("ollama", "http://localhost:11434/v1", "ollama",
                                              settings.ollama_model, timeout=30.0))
    return ProviderChain(providers)


# Ekran görüntüsü yalnızca Groq'a gider (NVIDIA deneme koşulları veriyi model geliştirmede kullanmaya izin verir).
_VISION_SPECS = [
    ("groq", "groq_key", "https://api.groq.com/openai/v1", "qwen/qwen3.8-27b"),
]


def build_vision_chain(settings: Settings, env: Mapping[str, str] | None = None) -> ProviderChain:
    e = os.environ if env is None else env
    providers: list[Provider] = []
    for name, attr, base, model in _VISION_SPECS:
        key = getattr(settings, attr)
        if key:
            providers.append(OpenAICompatProvider(name, base, key, e.get(f"{name.upper()}_VISION_MODEL", model), False, timeout=20.0))
    return ProviderChain(providers)
