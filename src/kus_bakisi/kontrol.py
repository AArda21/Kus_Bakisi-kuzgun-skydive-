"""`python -m kus_bakisi --kontrol`: kurulum sağlık kontrolü. Anahtar DEĞERLERİNİ asla yazmaz (yalnızca var/yok)."""
from __future__ import annotations

import importlib.util
import shutil
import socket
from typing import Callable

from .config import Settings

Row = tuple[str, bool, str]   # (ad, tamam, açıklama)


def _has(mod: str) -> bool:
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def _port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.4):
            return True
    except OSError:
        return False


def run_checks(settings: Settings, has: Callable[[str], bool] = _has, port_open: Callable[[int], bool] = _port_open,
               browser: Callable[[], str | None] | None = None) -> list[Row]:
    from .webui import find_browser
    rows: list[Row] = []
    keys = {"Groq": settings.groq_key, "Cerebras": settings.cerebras_key, "NVIDIA": settings.nvidia_key, "Gemini": settings.gemini_key}
    have = [k for k, v in keys.items() if v]
    rows.append(("Yapay zekâ anahtarı", bool(have or settings.ollama_model),
                 ("hazır: " + ", ".join(have + (["Ollama"] if settings.ollama_model else []))) if have or settings.ollama_model
                 else ".env dosyasına en az bir ücretsiz anahtar ekle (GROQ_API_KEY önerilir)"))
    rows.append(("Hızlı sağlayıcı (Groq/Cerebras)", bool(settings.groq_key or settings.cerebras_key),
                 "var" if settings.groq_key or settings.cerebras_key else "yok: yanıtlar yavaş olabilir"))
    rows.append(("Mikrofon/ses (sounddevice, sherpa-onnx)", has("sounddevice") and has("sherpa_onnx"),
                 "kurulu" if has("sounddevice") and has("sherpa_onnx") else "pip install -e .[audio]"))
    rows.append(("Windows kontrol (pywinauto)", has("pywinauto"), "kurulu" if has("pywinauto") else "pip install -e .[windows]"))
    rows.append(("Arayüz (tkinter)", has("tkinter"), "kurulu" if has("tkinter") else "yok: küçük şerit kullanılır"))
    rows.append(("Tarayıcı bulundu", bool((browser or find_browser)()), "Edge/Chrome var" if (browser or find_browser)() else "Edge/Chrome bulunamadı"))
    rows.append((f"Chrome köprüsü (port {settings.chrome_port})", port_open(settings.chrome_port),
                 "hazır" if port_open(settings.chrome_port) else "kapalı: Chrome --remote-debugging-port ile açılınca kullanılır (zorunlu değil)"))
    rows.append(("Ekran görüntüsü modu", True, "açık (görüntü yalnızca Groq'a gider)" if settings.vision_enabled and settings.groq_key else "kapalı: GROQ_API_KEY ekle ve .env içindeki KUS_VISION=0 satırını sil"))
    return rows


def render(rows: list[Row]) -> str:
    out = ["Kuş Bakışı sağlık kontrolü", ""]
    for name, ok, note in rows:
        out.append(f"  [{'TAMAM' if ok else 'EKSİK'}] {name}: {note}")
    bad = [r for r in rows if not r[1] and not r[0].startswith(("Chrome köprüsü", "Hızlı"))]
    out += ["", "Her şey hazır." if not bad else f"{len(bad)} eksik var; yukarıdaki notlara bak."]
    return "\n".join(out)


def kontrol_main(settings: Settings) -> int:
    rows = run_checks(settings)
    print(render(rows))
    return 0 if all(ok for n, ok, _ in rows if not n.startswith(("Chrome köprüsü", "Hızlı"))) else 1
