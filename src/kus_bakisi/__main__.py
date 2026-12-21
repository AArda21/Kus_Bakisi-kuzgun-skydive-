"""python -m kus_bakisi"""
from __future__ import annotations

import asyncio
import threading
from pathlib import Path

from .api import KusBakisi
from .audio import UtteranceJoiner, listen
from .config import load_dotenv, load_settings
from .confirm import VoiceConfirm
from .executors.desktop import init_dpi
from .router import is_stop_word
from .strip import StatusStrip


def make_ui(on_submit, on_stop, on_confirm):
    """Varsayılan: Skydive tarzı yüzen HUD (tkinter). KUS_UI=panel → web paneli, KUS_UI=strip → küçük şerit."""
    import os
    mode = os.environ.get("KUS_UI", "hud").lower()
    if mode == "strip":
        return StatusStrip()
    if mode == "panel":
        from .webui import WebOverlay, find_browser
        if find_browser():
            return WebOverlay(on_submit=on_submit, on_stop=on_stop, on_confirm=on_confirm)
    try:
        import tkinter  # noqa: F401
        from .hud import HudOverlay
        return HudOverlay(on_submit=on_submit, on_stop=on_stop, on_confirm=on_confirm)
    except ImportError:
        return StatusStrip()


class SpeechGate:
    """Konuşmanın ne zaman başladığını tutar: soru açılmadan başlayan söz o sorunun cevabı olamaz."""

    def __init__(self, voice: VoiceConfirm):
        self.voice, self._start = voice, None

    def partial(self) -> None:
        if self._start is None:
            self._start = asyncio.get_running_loop().time()

    def final(self) -> bool:
        """Bu kesinleşen söz bekleyen sorunun cevabı mı? (konuşma başlangıcını sıfırlar)"""
        start, self._start = self._start, None
        return start is not None and self.voice.opened_before(start)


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
    import sys
    if "--kontrol" in sys.argv:
        from .kontrol import kontrol_main
        raise SystemExit(kontrol_main(settings))
    if "--anlama-testi" in sys.argv:
        from .anlama_testi import anlama_main
        raise SystemExit(anlama_main(settings))
    init_dpi()
    voice = VoiceConfirm()
    holder: dict = {}

    def submit(text: str) -> None:
        loop, app_ = holder.get("loop"), holder.get("app")
        if loop is not None and app_ is not None:
            def go() -> None:
                if is_stop_word(text):
                    app_.stop()
                elif not voice.feed(text):
                    t = asyncio.ensure_future(app_.handle_text(text, voice))
                    t.add_done_callback(lambda f: f.cancelled() or f.exception() is None or strip.set("error", str(f.exception())))
            loop.call_soon_threadsafe(go)

    def stop_all() -> None:
        if holder.get("app") is not None:
            holder["app"].stop()
        loop, joiner = holder.get("loop"), holder.get("joiner")
        if loop is not None and joiner is not None:
            loop.call_soon_threadsafe(joiner.clear)      # beklettiğimiz yarım cümle de iptal

    def confirm_click(ok: bool) -> None:
        loop = holder.get("loop")
        if loop is not None:
            loop.call_soon_threadsafe(voice.feed, "evet" if ok else "hayır")

    strip = make_ui(submit, stop_all, confirm_click)

    def on_event(state: str, text: str) -> None:
        strip.set(state, f"{text} (evet/hayır?)" if state == "confirm" else text)

    app = KusBakisi(settings, on_event=on_event)
    holder["app"] = app

    async def run() -> None:
        try:
            holder["loop"] = asyncio.get_running_loop()
            await app.start()
            tasks: set[asyncio.Task] = set()

            async def on_text(text: str) -> None:
                if is_stop_word(text):          # Dur her zaman, kilitlenmeden
                    app.stop()
                    voice.feed(text)
                    return
                if app.pipeline.choice_index(text) is not None and not voice.pending:
                    await on_command(text)
                    return
                voice.feed(text)                 # yalnızca soru ekrandayken başlayan söz buraya gelir

            async def on_command(text: str) -> None:
                """Birleştirilmiş cümle: her zaman yeni istek, hiçbir zaman onay cevabı değil."""
                if voice.pending:                # önce ekrandaki soru yanıtlanmalı
                    strip.set("confirm", "Önce soruyu yanıtla: tekrar evet ya da hayır de")
                    return
                strip.set("working", text)       # ne duyduğumuz çalışmadan önce görünsün
                t = asyncio.create_task(app.handle_text(text, voice))
                tasks.add(t)
                t.add_done_callback(tasks.discard)
                t.add_done_callback(lambda f: f.cancelled() or f.exception() is None
                                    or strip.set("error", str(f.exception())))

            gate = SpeechGate(voice)
            show = partial_handler(app, voice, strip)
            joiner = holder["joiner"] = UtteranceJoiner(on_command)

            def on_partial(text: str) -> None:
                gate.partial()
                show(text)

            def direct(text: str) -> bool:
                answer = gate.final()            # her kesin sözde bir kez: başlangıcı sıfırlar
                return is_stop_word(text) or answer or app.pipeline.choice_index(text) is not None

            await listen(settings, on_text, on_partial=on_partial, bypass=direct, joiner=joiner,
                         on_drop=lambda m: strip.set("error", m))
        except Exception as e:  # noqa: BLE001 - kullanıcıya şeritte göster
            strip.set("error", str(e))
            print("HATA:", e)
        finally:
            await app.close()

    threading.Thread(target=lambda: asyncio.run(run()), daemon=True).start()
    strip.run()


if __name__ == "__main__":
    main()
