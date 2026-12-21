"""Sesli onay: riskli adımlarda 'evet/hayır' bekler."""
from __future__ import annotations

import asyncio

from .textnorm import normalize

ANSWER_GAP = 0.5       # soruyu okumadan verilen cevap cevap değildir (kısmi metin gecikmesi de bu payın içinde)
_YES = {"evet", "tamam", "onayla", "onaylıyorum", "olur", "yap"}


def is_yes(text: str) -> bool:
    toks = set(normalize(text).split())
    return bool(toks) and toks <= _YES


class VoiceConfirm:
    def __init__(self, timeout: float = 15.0):
        self.timeout = timeout
        self._fut: asyncio.Future | None = None
        self._opened = 0.0

    async def __call__(self, reason: str) -> bool:
        loop = asyncio.get_running_loop()
        self._fut, self._opened = loop.create_future(), loop.time()
        try:
            return await asyncio.wait_for(self._fut, self.timeout)
        except asyncio.TimeoutError:
            return False  # sessizlik = onaylanmadı
        finally:
            self._fut = None

    def opened_before(self, moment: float) -> bool:
        """Soru, `moment` anında (konuşma başlarken) zaten ekranda mıydı? Önce söylenen söz cevap sayılmaz."""
        return self.pending and self._opened + ANSWER_GAP <= moment

    @property
    def pending(self) -> bool:
        return self._fut is not None and not self._fut.done()

    def feed(self, text: str) -> bool:
        """Bekleyen onay varsa metni cevap sayar ve True döner."""
        if self._fut is None or self._fut.done():
            return False
        self._fut.set_result(is_yes(text))
        return True
