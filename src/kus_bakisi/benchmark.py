"""Google arama kutusunun görünme süresi. python -m kus_bakisi.benchmark --bench [--voice]"""
from __future__ import annotations

import argparse
import asyncio
import math
import statistics
import time
from contextlib import aclosing
from dataclasses import dataclass
from pathlib import Path

from .commands import Command
from .config import load_dotenv, load_settings
from .executors.chrome import ChromeExecutor
from .router import is_stop_word, route

GOOGLE = Command("open", "https://www.google.com")
TARGET = "textarea[name=q], input[name=q]"


@dataclass(frozen=True)
class Sample:
    cold: bool
    speech_ms: float | None
    connection_ms: float
    page_ms: float
    total_ms: float


def stats(values):
    data = sorted(values)
    if not data:
        raise ValueError("Ölçüm yok")
    return statistics.median(data), data[math.ceil(.95 * len(data)) - 1]


class Browser:
    """Kullanıcının mevcut sekmelerinde gezinme. Yalnızca açtığımız sekmeyi kapat."""

    def __init__(self, chrome: ChromeExecutor):
        self.chrome = chrome
        self.page = None

    async def connect(self):
        await self.chrome.connect()

    async def run(self, cmd):
        self.previous = self.chrome._cur
        self.page = await self.chrome._ctx.new_page()
        self.chrome._cur = self.page
        return await self.chrome.run(cmd)

    async def visible(self):
        await self.page.locator(TARGET).first.wait_for(state="visible", timeout=10000)

    async def cleanup(self):
        if self.page is not None:
            self.chrome._cur = self.previous
            page, self.page = self.page, None
            await page.close()


async def measure(browser, speech=None, warm=30, clock=time.perf_counter):
    """İlk uygulama bağlantısı soğuk. Sıcak denemelerde aynı CDP bağlantısı açık."""
    rows = []
    for i in range(warm + 1):
        if speech:
            print(f"{i + 1}/{warm + 1} — Google'a git deyin. Çıkmak için dur deyin.")
            text, end = await speech()
            final = clock()
        else:
            text, end = "Google'a git", clock()
            final = end
        if is_stop_word(text):
            raise InterruptedError("Durduruldu")
        if route(text) != [GOOGLE]:
            raise ValueError("Beklenen Google komutu tanınmadı. Ölçüm iptal edildi.")
        if i == 0:
            await browser.connect()
            connected = clock()
        else:
            connected = final
        try:
            result = await browser.run(GOOGLE)
            if not result.ok:
                raise RuntimeError("Google açılamadı")
            await browser.visible()
            visible = clock()
        finally:
            await browser.cleanup()
        rows.append(Sample(i == 0, (final-end)*1000 if speech else None, (connected-final)*1000,
                           (visible-connected)*1000, (visible-end)*1000))
    return rows


def summary(rows):
    lines = [f"Soğuk (1), sıcak ({len(rows)-1}) — ms"]
    for field, label in [("speech_ms", "Konuşma sonu → kesin metin"),
                         ("connection_ms", "Kesin metin → bağlantı"),
                         ("page_ms", "Sekme açılışı → kutu görünür"), ("total_ms", "Toplam")]:
        cold = getattr(rows[0], field)
        if cold is None:
            lines.append(f"{label} ölçülmedi (metin modu)")
            continue
        med, high = stats(getattr(r, field) for r in rows[1:])
        lines.append(f"{label} — soğuk {cold:.1f}, sıcak medyan {med:.1f}, p95 {high:.1f}")
    return "\n".join(lines)


def microphone(settings):
    import numpy as np
    from .audio import Transcriber, mic_chunks, resolve_model_dir

    transcriber = Transcriber(resolve_model_dir(settings))

    async def once():
        end = None

        async def marked(chunks):
            nonlocal end
            async for chunk in chunks:
                # Son sesli 100 ms bloğunun alındığı an, akustik bitişin tahminidir.
                if np.sqrt(np.mean(chunk ** 2)) > .015:
                    end = time.perf_counter()
                yield chunk

        async with asyncio.timeout(20), aclosing(mic_chunks()) as chunks:
            async with aclosing(transcriber.stream(marked(chunks))) as results:
                async for text, final in results:
                    if final and end is not None:
                        return text, end
        raise ValueError("Konuşma sonu ölçülemedi")
    return once


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", action="store_true", required=True)
    parser.add_argument("--voice", action="store_true", help="31 kez canlı sesli komut al")
    args = parser.parse_args()
    load_dotenv(Path(".env"))
    settings = load_settings()
    chrome = ChromeExecutor(settings)
    try:
        rows = await measure(Browser(chrome), microphone(settings) if args.voice else None)
        print(summary(rows))
    finally:
        if chrome._pw is not None:
            await chrome._pw.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (ValueError, RuntimeError, InterruptedError, TimeoutError, KeyboardInterrupt) as e:
        raise SystemExit(str(e) or "Ölçüm tamamlanmadı") from None
