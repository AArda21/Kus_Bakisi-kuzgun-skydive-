"""`python -m kus_bakisi --anlama-testi`: gerçek modelin uzun cümleleri ne kadar anladığını ölçer.

Hiçbir işlem yapmaz: yürütücü, Chrome, mikrofon ve ekran görüntüsü oluşturulmaz. Modele yalnızca aşağıdaki sabit cümleler ve
UYDURMA bir ekran listesi gider. Puan: beklenen adımlar sırayla var mı ve yasak adım yok mu.
"""
from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from .commands import Command, format_command
from .planner import PlanCache, Planner
from .providers import AllProvidersFailed, ProviderError, build_chain
from .state import ScreenState
from .textnorm import normalize, tr_lower

SCREEN = "Ekrandaki öğeler:\n" + "\n".join(f"- {x}" for x in (
    "Edit | Ara", "Button | Ara", "Button | Giriş yap", "Hyperlink | İletişim", "Hyperlink | Haberler", "Button | Oynat",
    "Button | Tam ekran", "ListItem | Matematik dersi", "ListItem | Kedi videoları derlemesi", "Edit | Mesaj yaz", "Button | Gönder"))


@dataclass(frozen=True)
class Case:
    text: str
    need: tuple[str, ...]            # sırayla bulunması gereken adım kalıpları (düzenli ifade)
    ban: tuple[str, ...] = field(default=())


_SUBMIT = r"submit_search|key enter|click_name ara \(button\)|click_name ara"
CASES = [
    Case("ekranımı izle oradan arama kutusuna tıkla kedi videoları yaz", (r"click_name (ara|arama kutusu)", r"type(_native)? kedi videoları"), (r"type.*ekran",)),
    Case("ekranıma bak arama yerine barış manço yaz sonra ara", (r"type(_native)? barış manço", _SUBMIT)),
    Case("ekrandaki giriş yap düğmesini bul ve ona tıkla", (r"click(_name)? giriş yap",)),
    Case("ya şu ekranda bi iletişim yazısı var ya hani ona bassana", (r"click(_name)? iletişim",)),
    Case("ekrandaki matematik dersini aç sonra videoyu oynat tam ekran yap", (r"click(_name)? matematik", r"oynat|media (play|toggle)", r"tam ekran|fullscreen")),
    Case("ekrana bak mesaj kutusuna yarın gelemiyorum yaz ama gönderme", (r"type(_native)? yarın gelemiyorum",), (r"gönder", r"key enter", r"submit_search")),
    Case("youtube'u aç sonra barış manço ara ilk videoya tıkla", (r"youtube", r"barış", r"click|list_controls|read")),
    Case("bana youtube'da bir müzik aç ama önce şu sekmeyi kapat", (r"close_tab|key ctrl\+w", r"youtube")),
    Case("wikipedia'ya git atatürk ara", (r"wikipedia", r"atatürk")),
    Case("sayfayı biraz aşağı kaydır ve üçüncü videoya tıkla", (r"scroll down|wheel down", r"click_nth 3|click|list_controls|read")),
    Case("ilk videoyu geç ikinci videoyu aç", (r"click_nth 2|list_controls|read",), (r"click_nth 1$",)),
    Case("not defterini aç bugün yapılacaklar yaz", (r"launch notepad", r"(notepad_write|type_native) bugün yapılacaklar")),
    Case("google'da istanbul hava durumuna bak", (r"hava",)),
    Case("sesi kapatma sadece videoyu durdur", (r"media pause|media toggle",), (r"mute", r"volume")),
    Case("youtube'u açma google'ı aç", (r"google",), (r"youtube",)),
    Case("önce hesap makinesini aç sonra not defterini aç", (r"launch calc", r"launch notepad")),
    Case("trendyol'a gir siyah spor ayakkabı ara", (r"trendyol", r"siyah|list_controls|read")),
    Case("bir geri git sonra sayfayı yenile", (r"nav back|key alt\+left", r"nav reload|key f5|key ctrl\+r")),
    Case("yeni sekmede haberleri aç sonra en alta in", (r"haber|hurriyet|ntv|trt|sozcu|milliyet|cnnturk|sabah", r"nav bottom|scroll down|key end|list_controls|read")),
    Case("bana youtubedan tarkan aç yok pardon barış manço aç", (r"barış",), (r"tarkan",)),
    Case("şu sekmeyi kapatma da yenisinde trendyolda siyah ayakkabı bak", (r"trendyol",), (r"close_tab", r"ctrl\+w")),
    Case("google'a girmeden önce not defterini aç", (r"launch notepad", r"google")),
    Case("ekrandaki haberlere değil iletişime tıkla", (r"click(_name)? iletişim",), (r"click(_name)? haberler",)),
    Case("ses çok yüksek biraz kıs sonra videoyu devam ettir", (r"volume down", r"media (play|toggle)")),
    Case("ekrandaki kedi videoları derlemesini aç", (r"click(_name)? kedi",)),
]


_FOLD = str.maketrans("çğıöşüâî", "cgiosuai")        # "baris manco" da doğru aramadır
PARTIAL = "yarım"


def _clean(c: Command) -> str:
    from urllib.parse import unquote_plus
    return " ".join(tr_lower(unquote_plus(format_command(c)) if c.verb == "open" else format_command(c)).translate(_FOLD).split())


def grade(case: Case, cmds: list[Command]) -> str | None:
    """Sorun yoksa None, varsa kısa neden."""
    lines = [_clean(c) for c in cmds]
    for b in case.ban:
        if any(re.search(b.translate(_FOLD), l) for l in lines):
            return "istenmeyen adım"
    i = 0
    for n, need in enumerate(case.need):
        while i < len(lines) and not re.search(need.translate(_FOLD), lines[i]):
            i += 1
        if i == len(lines):
            looked = [c.verb for c in cmds if c.verb != "done"][-1:]
            return PARTIAL if n and looked and looked[0] in {"list_controls", "read"} else "eksik adım"
        if not lines[i].startswith("open "):
            i += 1             # tek adres hem siteyi açıp hem arayabilir
    return None


async def run_cases(planner, cases=CASES, out=print, pause: float = 0.0, sleep=asyncio.sleep) -> tuple[int, int, int]:
    """(doğru, yanlış, ölçülemedi)"""
    good = bad = skipped = 0
    partial = 0
    for n, case in enumerate(cases, 1):
        history = [(Command("list_controls"), SCREEN)] if "ekran" in normalize(case.text) else None
        t0, cmds = time.perf_counter(), []
        try:
            async for c in planner.plan(case.text, ScreenState([], []), None, **({"history": history} if history else {})):
                cmds.append(c)
        except (AllProvidersFailed, ProviderError) as e:
            skipped += 1
            out(f"[ÖLÇÜLEMEDİ] {n}. {case.text}  ({'dakika/gün sınırı' if '429' in str(e) else 'model yanıt vermedi'})")
            await sleep(pause)
            continue
        used = getattr(getattr(planner, "chain", None), "used", None)
        who = f"{used.name}/{getattr(used, 'model', '?')}" if used is not None else "?"
        if getattr(planner, "withheld", False):
            skipped += 1
            out(f"[ÖLÇÜLEMEDİ] {n}. {case.text}  ({who} ekranı göremez; Groq gerekli)")
            await sleep(pause)
            continue
        why = grade(case, cmds)
        if getattr(planner, "bad_line", ""):
            why = f"anlaşılmayan satır yazdı: {planner.bad_line}"
        if why == PARTIAL:           # doğru başlayıp ekrana bakmak için durdu: tek turluk testte sonucu bilinemez
            partial += 1
            skipped += 1
            out(f"[YARIM ] {n}. {case.text}  (doğru başladı, ekrana bakmak istedi; {who})")
            await sleep(pause)
            continue
        good, bad = good + (why is None), bad + (why is not None)
        out(f"[{'DOĞRU ' if why is None else 'YANLIŞ'}] {n}. {case.text}  ({time.perf_counter() - t0:.1f} sn, {who})")
        if why:
            out(f"         {why}; model dedi ki: " + (" | ".join(format_command(c) for c in cmds)[:300] or "(boş)"))
        await sleep(pause)
    return good, bad, skipped


def anlama_main(settings) -> int:
    import tempfile
    chain = build_chain(settings)
    if not chain.providers:
        print("Anahtar yok: .env dosyasına GROQ_API_KEY ekle, sonra yeniden çalıştır.")
        return 1
    print("Anlama testi. Bilgisayarında hiçbir şeye tıklanmaz, ekranın okunmaz.")
    print(f"En az {len(CASES)} istek harcar (ücretsiz günlük kotandan) ve birkaç dakika sürer.")
    print("Denenecek modeller:", ", ".join(f"{p.name}/{p.model}" for p in chain.providers), "\n")
    with tempfile.TemporaryDirectory() as d:
        good, bad, skipped = asyncio.run(run_cases(Planner(chain, PlanCache(Path(d) / "c.json")), pause=7.0))
    print(f"\nSONUÇ: {good} doğru, {bad} yanlış, {skipped} ölçülemedi ya da yarım. Bu ekranın tamamını Claude'a yapıştır.")
    return 0
