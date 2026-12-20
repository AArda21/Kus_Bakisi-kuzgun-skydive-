"""python -m kus_bakisi"""
from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from .api import KusBakisi
from .audio import listen
from .config import load_dotenv, load_settings
from .confirm import VoiceConfirm
from .executors.desktop import init_dpi
from .router import is_stop_word
from .strip import StatusStrip


def partial_handler(app: KusBakisi, voice: VoiceConfirm, strip: StatusStrip):
    """Geçici metin yalnızca durdurabilir. Onay için kesinleşmiş metni bekle."""
    def on_partial(text: str) -> None:
        if is_stop_word(text):
            app.stop()
        elif not voice.pending:
            strip.set("listening", "")
    return on_partial


def main() -> None:
    load_dotenv(Path(".env"))
    settings = load_settings()
    init_dpi()
    strip = StatusStrip()
    voice = VoiceConfirm()

    def on_event(state: str, text: str) -> None:
        strip.set(state, f"{text} (evet/hayır?)" if state == "confirm" else text)

    app = KusBakisi(settings, on_event=on_event)

    async def run() -> None:
        try:
            await app.start()
            tasks: set[asyncio.Task] = set()

            async def on_text(text: str) -> None:
                if is_stop_word(text):          # Dur her zaman, kilitlenmeden
                    app.stop()
                    voice.feed(text)
                    return
                if voice.feed(text):             # bekleyen onay cevabı
                    return
                t = asyncio.create_task(app.handle_text(text, voice))
                tasks.add(t)
                t.add_done_callback(tasks.discard)
                t.add_done_callback(lambda f: f.cancelled() or f.exception() is None
                                    or strip.set("error", str(f.exception())))

            await listen(settings, on_text, on_partial=partial_handler(app, voice, strip),
                         bypass=lambda t: is_stop_word(t) or voice.pending)
        except Exception as e:  # noqa: BLE001 - kullanıcıya şeritte göster
            strip.set("error", str(e))
            print("HATA:", e)
        finally:
            await app.close()

    threading.Thread(target=lambda: asyncio.run(run()), daemon=True).start()
    strip.run()


if __name__ == "__main__":
    main()
