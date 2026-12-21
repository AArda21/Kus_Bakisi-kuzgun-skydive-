"""Ortam değişkenlerinden ayarlar."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class Settings:
    groq_key: str | None = None
    cerebras_key: str | None = None
    nvidia_key: str | None = None
    gemini_key: str | None = None
    ollama_model: str | None = None
    wake_words: tuple[str, ...] = ("kuş bakışı", "kuşbakışı")
    push_to_talk_key: str = "f9"
    chrome_port: int = 9222
    stt_model: str = "seda-v0.2"
    stt_model_dir: str | None = None
    vision_enabled: bool = False
    spotify_client_id: str | None = None
    spotify_port: int = 8888


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    e = os.environ if env is None else env

    def get(name: str) -> str | None:
        v = (e.get(name) or "").strip()
        return v or None

    words = get("KUS_WAKE_WORDS")
    return Settings(
        groq_key=get("GROQ_API_KEY"),
        cerebras_key=get("CEREBRAS_API_KEY"),
        nvidia_key=get("NVIDIA_API_KEY"),
        gemini_key=get("GEMINI_API_KEY"),
        ollama_model=get("OLLAMA_MODEL"),
        wake_words=tuple(w.strip() for w in words.split(",") if w.strip()) if words else Settings.wake_words,
        push_to_talk_key=get("KUS_PTT_KEY") or "f9",
        chrome_port=int(get("KUS_CHROME_PORT") or 9222),
        stt_model=get("STT_MODEL") or "seda-v0.2",
        stt_model_dir=get("STT_MODEL_DIR"),
        # Ekran görme: Groq/NVIDIA anahtarı varsa otomatik açık (yalnızca eğitimde kullanmayan sağlayıcılara gider); KUS_VISION=0 kapatır.
        vision_enabled=get("KUS_VISION") == "1" or (get("KUS_VISION") != "0" and bool(get("GROQ_API_KEY") or get("NVIDIA_API_KEY"))),
        spotify_client_id=get("SPOTIFY_CLIENT_ID"),
        spotify_port=int(get("SPOTIFY_PORT") or 8888),
    )


def load_dotenv(path, env: dict | None = None) -> None:
    """Basit .env okuyucu; mevcut ortam değişkenlerini ezmez."""
    from pathlib import Path
    target = os.environ if env is None else env
    p = Path(path)
    if not p.exists():
        return None
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip()
        if k and k not in target and v:
            target[k] = v
    return None
