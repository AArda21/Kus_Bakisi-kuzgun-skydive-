"""Ses girişi: yerel akışlı Türkçe STT (sherpa-onnx), uyandırma sözü, bas-konuş."""
from __future__ import annotations

import asyncio
import os
import sys
import time
from pathlib import Path
from typing import AsyncIterator, Awaitable, Callable

from .config import Settings, load_settings
from .router import is_stop_word
from .safety import is_risky_name
from .textnorm import normalize

SAMPLE_RATE = 16000
TAIL_PAD_SECONDS = 0.66
REQUIRED_FILES = ("encoder.int8.onnx", "decoder.onnx", "joiner.int8.onnx", "tokens.txt")
BENCH_PHRASES = [
    "Google'a git", "kedi videoları ara", "ilk sonucu aç", "sekmeyi kapat", "aşağı kaydır",
    "YouTube'a git sonra müzik ara", "hesap makinesini aç", "GitHub'a git", "dur",
    "ikinci sonucu aç", "yukarı kaydır", "Vikipedi'ye git",
]


def strip_wake_word(text: str, words: tuple[str, ...]) -> str | None:
    """Metin uyandırma sözüyle başlıyorsa kalanı (orijinal yazımıyla), yoksa None."""
    toks = text.split()
    for w in sorted(words, key=lambda x: len(normalize(x).split()), reverse=True):
        want = normalize(w).split()
        if not want or len(toks) < len(want):
            continue
        # uyandırma sözü tek ya da çok kelime olabilir: ilk k belirteci birleştirerek karşılaştır
        for k in range(1, len(toks) + 1):
            if normalize(" ".join(toks[:k])).replace(" ", "") == "".join(want):
                return " ".join(toks[k:])
            if k >= len(want) + 1:
                break
    return None


def accept_text(text: str, wake_words: tuple[str, ...], ptt_recent: bool,
                bypass: Callable[[str], bool] | None = None) -> str | None:
    """Bitmiş cümleden hatta gidecek metni seç. `bypass` (Dur / bekleyen onay) sözsüz de geçer."""
    if bypass is not None and bypass(text):
        return text
    if ptt_recent:
        return text
    return strip_wake_word(text, wake_words) or None


def wer(ref: str, hyp: str) -> float:
    r, h = normalize(ref).split(), normalize(hyp).split()
    if not r:
        return 0.0 if not h else 1.0
    prev = list(range(len(h) + 1))
    for i, rw in enumerate(r, 1):
        cur = [i]
        for j, hw in enumerate(h, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (rw != hw)))
        prev = cur
    return prev[-1] / len(r)


def resolve_model_dir(settings: Settings) -> Path:
    if settings.stt_model_dir:
        return Path(settings.stt_model_dir)
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    return base / "KusBakisi" / "models" / settings.stt_model


class PushToTalk:
    """Bas-konuş tuşu durumu. hook=True ise `keyboard` kütüphanesine bağlanır."""

    def __init__(self, key: str, clock: Callable[[], float] = time.monotonic, hook: bool = True):
        self.key, self._clock = key, clock
        self.held = False
        self._released_at: float | None = None
        if hook:
            import keyboard
            keyboard.on_press_key(key, lambda e: self.press())
            keyboard.on_release_key(key, lambda e: self.release())

    def press(self) -> None:
        self.held = True

    def release(self) -> None:
        self.held = False
        self._released_at = self._clock()

    def recently_held(self, grace: float = 1.5) -> bool:
        if self.held:
            return True
        return self._released_at is not None and self._clock() - self._released_at <= grace


class Transcriber:
    """sherpa-onnx akışlı transducer (seda-v0.2 vb.). Dosyalar `model_dir` altında."""

    def __init__(self, model_dir: Path, lm_scale: float = 0.6, lodr_scale: float = -0.5):
        model_dir = Path(model_dir)
        missing = [f for f in REQUIRED_FILES if not (model_dir / f).exists()]
        if missing:
            raise FileNotFoundError(
                f"Model dosyaları eksik ({model_dir}): {', '.join(missing)}. README'deki indirme adımına bak.")
        import sherpa_onnx
        kw = dict(
            tokens=str(model_dir / "tokens.txt"), encoder=str(model_dir / "encoder.int8.onnx"),
            decoder=str(model_dir / "decoder.onnx"), joiner=str(model_dir / "joiner.int8.onnx"),
            num_threads=2, sample_rate=SAMPLE_RATE, feature_dim=80,
            enable_endpoint_detection=True, rule1_min_trailing_silence=2.4,
            rule2_min_trailing_silence=0.4, rule3_min_utterance_length=20.0)
        lm, fst = model_dir / "lm" / "rnnlm.int8.onnx", model_dir / "lm" / "2gram.fst"
        self._rec = None
        if lm.exists() and fst.exists():
            try:
                self._rec = sherpa_onnx.OnlineRecognizer.from_transducer(
                    decoding_method="modified_beam_search", max_active_paths=4,
                    lm=str(lm), lm_scale=lm_scale, lodr_fst=str(fst), lodr_scale=lodr_scale, **kw)
            except TypeError:
                self._rec = None  # kurulu sherpa-onnx sürümü LM parametrelerini bilmiyor
        if self._rec is None:
            self._rec = sherpa_onnx.OnlineRecognizer.from_transducer(decoding_method="greedy_search", **kw)

    def _text(self, stream) -> str:
        r = self._rec.get_result(stream)
        return (getattr(r, "text", r) or "").strip()

    def _decode(self, stream) -> None:
        while self._rec.is_ready(stream):
            self._rec.decode_stream(stream)

    async def stream(self, audio: AsyncIterator) -> AsyncIterator[tuple[str, bool]]:
        """float32 [-1,1] 16 kHz parçalar → (metin, son_mu)."""
        import numpy as np
        s = self._rec.create_stream()
        async for chunk in audio:
            s.accept_waveform(SAMPLE_RATE, chunk)
            self._decode(s)
            if self._rec.is_endpoint(s):
                s.accept_waveform(SAMPLE_RATE, np.zeros(int(TAIL_PAD_SECONDS * SAMPLE_RATE), dtype="float32"))
                self._decode(s)
                text = self._text(s)
                self._rec.reset(s)
                if text:
                    yield text, True
            else:
                text = self._text(s)
                if text:
                    yield text, False


async def mic_chunks(block_ms: int = 100) -> AsyncIterator:
    import sounddevice as sd
    loop = asyncio.get_running_loop()
    q: asyncio.Queue = asyncio.Queue()

    def cb(indata, frames, t, status):
        loop.call_soon_threadsafe(q.put_nowait, indata[:, 0].copy())

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32",
                        blocksize=SAMPLE_RATE * block_ms // 1000, callback=cb):
        while True:
            yield await q.get()


_OPEN_ENDS = ("ve", "sonra", "ardından", "oradan", "ordan", "ama", "ya", "da", "de", "önce", "şey", "bir de")


def join_delay(text: str) -> float:
    """Cümle bitmiş mi? Kısa komutta hızlı, uzun ya da yarım kalmış cümlede daha sabırlı (saniye; gerçek mikrofonda ölçülmedi)."""
    w = text.lower().split()
    if w and w[-1].strip(".,") in _OPEN_ENDS:
        return 1.8
    return 0.3 if len(w) <= 3 else 0.9


class UtteranceJoiner:
    """Nefes arasında bölünen cümleyi tek istek yapar. "Dur" ve onay cevapları beklemez."""

    MAX_SECONDS = 25.0        # F9 ile
    MAX_WAKE_SECONDS = 12.0   # uyandırma sözüyle (çevre sesi cümleyi sonsuza dek açık tutmasın)
    MAX_WAKE_GAP = 1.2        # sözsüz devam için en uzun ara

    def __init__(self, on_text: Callable[[str], Awaitable[None]], held: Callable[[], bool] = lambda: False,
                 delay: Callable[[str], float] = join_delay):
        self._on_text, self._held, self._delay = on_text, held, delay
        self._parts: list[str] = []
        self.by_wake = False
        self._task: asyncio.Task | None = None
        self._started = 0.0
        self._awake_until = 0.0

    def wake(self, seconds: float = 6.0) -> None:
        """Yalnızca "kuş bakışı" dendi: sıradaki cümle uyandırma sözsüz kabul edilir (bir kez)."""
        self._awake_until = asyncio.get_running_loop().time() + seconds

    @property
    def awake(self) -> bool:
        return asyncio.get_running_loop().time() < self._awake_until

    @property
    def open(self) -> bool:
        return bool(self._parts)

    def _arm(self) -> None:
        if self._task is not None:
            self._task.cancel()
        self._task = asyncio.create_task(self._fire())

    def partial(self) -> None:
        """Kullanıcı konuşmayı sürdürüyor: bekleyen cümleyi gönderme."""
        if self._parts:
            self._arm()

    def add(self, text: str, wake: bool = False) -> None:
        self._awake_until = 0.0
        if not self._parts:
            self._started, self.by_wake = asyncio.get_running_loop().time(), wake
        self._parts.append(text)
        self._arm()

    def _left(self) -> float:
        cap = self.MAX_WAKE_SECONDS if self.by_wake else self.MAX_SECONDS
        return max(0.0, self._started + cap - asyncio.get_running_loop().time())

    def clear(self) -> None:
        self._parts.clear()
        self._awake_until = 0.0
        if self._task is not None:
            self._task.cancel()
            self._task = None

    async def _fire(self) -> None:
        delay = self._delay(self._parts[-1])
        await asyncio.sleep(min(self._left(), min(delay, self.MAX_WAKE_GAP) if self.by_wake else delay))
        while self._held() and self._left() > 0:
            await asyncio.sleep(0.05)
        text = " ".join(self._parts)
        self._parts.clear()
        self._task = None
        await self._on_text(text)


async def listen(settings: Settings, on_text: Callable[[str], Awaitable[None]],
                 on_partial: Callable[[str], None] | None = None,
                 bypass: Callable[[str], bool] | None = None,
                 joiner: UtteranceJoiner | None = None, on_drop: Callable[[str], None] | None = None) -> None:
    """on_text: "dur" ve soru cevapları (hemen). Komutlar joiner'ın kendi geri çağrısına gider; onay cevabı sayılmaz."""
    tr = Transcriber(resolve_model_dir(settings))
    ptt = PushToTalk(settings.push_to_talk_key)
    joiner = joiner or UtteranceJoiner(on_text)
    joiner._held = lambda: ptt.held
    async for text, final in tr.stream(mic_chunks()):
        if not final:
            joiner.partial()
            if on_partial:
                on_partial(text)
            continue
        await route_final(text, settings.wake_words, ptt.recently_held(), bypass, joiner, on_text, on_drop)


async def route_final(text: str, wake_words, held: bool, bypass, joiner: UtteranceJoiner, on_text, on_drop=None) -> None:
    if bypass and bypass(text):                 # "dur" / onay cevabı: hemen, yarım cümle de iptal
        joiner.clear()
        await on_text(text)
        return
    accepted = accept_text(text, wake_words, held, None)
    if accepted and is_stop_word(accepted):    # "kuş bakışı dur"
        joiner.clear()
        await on_text(accepted)
    elif accepted:
        joiner.add(accepted, wake=not held)
    elif normalize(text) in {normalize(w) for w in wake_words}:
        joiner.wake()
    elif (joiner.open or joiner.awake) and text.strip():          # cümlenin nefes sonrası devamı: uyandırma sözü gerekmez
        if not joiner.open:
            joiner.add(text.strip(), wake=True)
        elif not joiner.by_wake:
            return                              # F9 cümlesi: tuş bırakıldıktan sonra konuşan başkası olabilir
        elif is_risky_name(text):               # sil/gönder/öde…: başkasının sözü olabilir, yarım iş de yapma
            joiner.clear()
            if on_drop:
                on_drop("Cümlenin devamında riskli bir iş duydum. F9'a basılı tutup hepsini tekrar söyle.")
        else:
            joiner.add(text.strip(), wake=True)


async def _demo() -> None:
    s = load_settings()

    async def show(t: str) -> None:
        print("SON:", t)
    await listen(s, show, on_partial=lambda t: print("...", t, end="\r"))


async def _bench() -> None:
    import numpy as np
    import sounddevice as sd
    s = load_settings()
    base = resolve_model_dir(s).parent
    cands = sorted(d for d in base.iterdir() if d.is_dir() and all((d / f).exists() for f in REQUIRED_FILES))
    if not cands:
        print("Model klasörü bulunamadı:", base)
        return
    clips = []
    for ph in BENCH_PHRASES:
        input(f'Enter\'a bas, sonra 3 saniye içinde söyle: "{ph}"')
        rec = sd.rec(int(3 * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
        sd.wait()
        clips.append((ph, rec[:, 0].copy()))
    for d in cands:
        tr = Transcriber(d)
        errs, lags = [], []
        for ph, audio in clips:
            async def gen():
                for i in range(0, len(audio), SAMPLE_RATE // 10):
                    yield audio[i:i + SAMPLE_RATE // 10]
                yield np.zeros(SAMPLE_RATE, dtype="float32")  # sessizlik: bitiş algılansın
            last_final, t_end = "", 0.0
            t0 = time.perf_counter()
            async for text, final in tr.stream(gen()):
                if final:
                    last_final = text
                    t_end = time.perf_counter()
            errs.append(wer(ph, last_final))
            lags.append((t_end - t0) * 1000 if t_end else float("nan"))
        print(f"{d.name}: ortalama WER {sum(errs)/len(errs):.2%}, ortalama işlem süresi {sum(lags)/len(lags):.0f} ms/klip")
    print("En düşük WER'li modeli .env içine STT_MODEL olarak yaz (klasör adı).")


if __name__ == "__main__":
    if "--bench" in sys.argv:
        asyncio.run(_bench())
    elif "--demo" in sys.argv:
        asyncio.run(_demo())
