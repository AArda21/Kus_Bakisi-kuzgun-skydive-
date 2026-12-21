"""Modelsiz yönlendirici: Türkçe cümleyi komut listesine çevirir."""
from __future__ import annotations

import ast
import operator
import re
from datetime import datetime
from urllib.parse import quote

from .commands import Command
from .safety import is_risky_name, secret_reason
from .shortcuts import PHRASES
from .textnorm import normalize, safety_text, tr_lower

SITES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
    "twitter": "https://x.com",
    "x": "https://x.com",
    "instagram": "https://www.instagram.com",
    "whatsapp web": "https://web.whatsapp.com",
    "whatsapp": "https://web.whatsapp.com",
    "vikipedi": "https://tr.wikipedia.org",
    "wikipedia": "https://www.wikipedia.org",
    "eba": "https://giris.eba.gov.tr",
    "spotify": "https://open.spotify.com",
    "tiktok": "https://www.tiktok.com",
    "shorts": "https://www.youtube.com/shorts",
    "reddit": "https://www.reddit.com",
    "twitch": "https://www.twitch.tv",
    "netflix": "https://www.netflix.com",
    "linkedin": "https://www.linkedin.com",
    "harita": "https://www.google.com/maps",
    "haritalar": "https://www.google.com/maps",
    "haritalara": "https://www.google.com/maps",
    "drive": "https://drive.google.com",
    "takvim": "https://calendar.google.com",
    "çeviri": "https://translate.google.com",
    "e okul": "https://e-okul.meb.gov.tr",
    "eokul": "https://e-okul.meb.gov.tr",
    "mebbis": "https://mebbis.meb.gov.tr",
}
SITE_SEARCH = {
    "youtube": "https://www.youtube.com/results?search_query={q}",
    "tiktok": "https://www.tiktok.com/search?q={q}",
    "reddit": "https://www.reddit.com/search/?q={q}",
    "twitch": "https://www.twitch.tv/search?term={q}",
    "netflix": "https://www.netflix.com/search?q={q}",
    "github": "https://github.com/search?q={q}",
    "haritalar": "https://www.google.com/maps/search/{q}",
}
MEDIA_PHRASES = {
    "sonraki video": "next", "sonraki": "next", "bir sonraki": "next", "bir sonraki video": "next",
    "sonrakine geç": "next", "sonraki videoya geç": "next", "sonrakini aç": "next",
    "önceki video": "prev", "önceki": "prev", "bir önceki": "prev", "bir önceki video": "prev",
    "öncekine geç": "prev", "önceki videoya geç": "prev",
    "duraklat": "pause", "videoyu duraklat": "pause", "videoyu durdur": "pause",
    "oynat": "play", "videoyu oynat": "play", "videoyu başlat": "play", "videoyu devam ettir": "play",
    "sesi kapat": "mute", "sessize al": "mute", "sessiz": "mute", "videoyu sustur": "mute",
    "sesi aç": "unmute", "sesi geri aç": "unmute",
    "ileri sar": "seek 10", "geri sar": "seek -10",
    "tam ekran": "fullscreen", "tam ekran yap": "fullscreen", "tam ekrana geç": "fullscreen",
}
NAV_PHRASES = {
    "geri git": "back", "geri dön": "back", "önceki sayfaya git": "back", "önceki sayfaya dön": "back",
    "ileri git": "forward", "sonraki sayfaya git": "forward",
    "yenile": "reload", "sayfayı yenile": "reload", "sayfayı tazele": "reload",
    "sayfanın başına git": "top", "en üste git": "top", "en başa git": "top", "yukarı çık": "top",
    "sayfanın sonuna git": "bottom", "en alta git": "bottom", "en sona git": "bottom",
}
SOCIAL_PHRASES = {
    "beğen": "like", "videoyu beğen": "like", "bunu beğen": "like", "gönderiyi beğen": "like",
    "takip et": "follow", "hesabı takip et": "follow", "abone ol": "follow", "kanala abone ol": "follow",
    "videoyu kaydet": "save", "favorilere ekle": "save", "gönderiyi kaydet": "save",
}
SNAP_PHRASES = {
    "pencereyi sola yasla": "win+left", "pencereyi sağa yasla": "win+right",
    "pencereyi büyüt": "win+up", "pencereyi küçült": "win+down",
}
_YT = "https://www.youtube.com/"
_URL_PHRASES = {
    "youtube abonelikleri": _YT + "feed/subscriptions", "youtube geçmişi": _YT + "feed/history",
    "izleme listemi": _YT + "playlist?list=WL", "daha sonra izle listemi": _YT + "playlist?list=WL",
    "beğendiğim videoları": _YT + "playlist?list=LL", "youtube kütüphane": _YT + "feed/library",
    "youtube studio": "https://studio.youtube.com", "claude": "https://claude.ai/new",
    "chatgpt": "https://chatgpt.com", "chat gpt": "https://chatgpt.com",
    "claude projeleri": "https://claude.ai/projects", "claude projeler": "https://claude.ai/projects",
    "claude sohbetleri": "https://claude.ai/recents",
}
EXTRA_PHRASES = {
    **{k: Command("open", u) for k, u in _URL_PHRASES.items()},
    **{k + " aç": Command("open", u) for k, u in _URL_PHRASES.items()},
    "hepsini seç": Command("key", "ctrl+a"), "tümünü seç": Command("key", "ctrl+a"),
    "geri al": Command("key", "ctrl+z"), "işlemi geri al": Command("key", "ctrl+z"), "yinele": Command("key", "ctrl+y"),
    "kaydet": Command("key", "ctrl+s"), "ekranın görüntüsünü al": Command("key", "win+printscreen"),
    "reklamı geç": Command("yt", "skip_ad"), "reklamı atla": Command("yt", "skip_ad"),
    "altyazıyı aç": Command("yt", "captions"), "altyazıyı kapat": Command("yt", "captions"),
    "sinema modu": Command("yt", "theater"), "mini oynatıcı": Command("yt", "mini"),
    "yorumlara in": Command("yt", "comments"), "yorumlara git": Command("yt", "comments"),
    "kanala git": Command("yt", "channel"),
    "sesi artır": Command("volume", "up 5"), "sesi yükselt": Command("volume", "up 5"),
    "sesi biraz kıs": Command("volume", "down 3"), "sesi biraz artır": Command("volume", "up 3"),
    "sesi kıs": Command("volume", "down 5"), "sesi azalt": Command("volume", "down 5"),
    "yeni sekme aç": Command("tab", "new"), "yeni sekme": Command("tab", "new"),
    "sonraki sekme": Command("tab", "next"), "sonraki sekmeye geç": Command("tab", "next"),
    "önceki sekme": Command("tab", "prev"), "önceki sekmeye dön": Command("tab", "prev"), "önceki sekmeye geç": Command("tab", "prev"),
    "yazıyı büyüt": Command("zoom", "in"), "yazıyı küçült": Command("zoom", "out"), "yakınlaştır": Command("zoom", "in"),
    "uzaklaştır": Command("zoom", "out"), "yakınlaştırmayı sıfırla": Command("zoom", "reset"),
    "masaüstünü göster": Command("key", "win+d"), "tüm pencereleri küçült": Command("key", "win+d"),
    "pencere değiştir": Command("key", "alt+tab"), "diğer uygulamaya geç": Command("key", "alt+tab"),
    "instagram bildirimleri": Command("open", "https://www.instagram.com/accounts/activity/"),
    "instagram bildirimlerini aç": Command("open", "https://www.instagram.com/accounts/activity/"),
    "mesajlarımı aç instagram": Command("open", "https://www.instagram.com/direct/inbox/"),
    "instagram mesajlarım": Command("open", "https://www.instagram.com/direct/inbox/"),
    "keşfet git": Command("open", "https://www.instagram.com/explore/"),
    "keşfete git": Command("open", "https://www.instagram.com/explore/"),
}
_ASK = re.compile(r"^(claude|chat ?gpt|gpt)\s*['’]?\s*(?:a|e|ye|ya)\s+(?:şunu |bunu )?(?:sor|yaz|söyle)\s*[:,]\s*(.+)$", re.I | re.S)
_ASK_SEL = re.compile(r"^(?:seçili (?:yazıyı|metni)|seçtiğim (?:yazıyı|metni))\s+(claude|chat ?gpt|gpt)\s*['’]?\s*(?:a|e|ye|ya)\s+(?:gönder|sor)$", re.I)
_ASK_PAGE = re.compile(r"^(?:bu sayfayı|sayfayı)\s+(claude|chat ?gpt|gpt)\s*['’]?\s*(?:a|e|ye|ya)\s+(?:özetlet|özetlet|sor|gönder)$", re.I)
_now = datetime.now
_RELAY = re.compile(r"^(?:claude|chat ?gpt|gpt) (?:ile|ve) (?:claude|chat ?gpt|gpt)(?: arası| arasında)? (?:iletişim kur|iletişim kursun|konuşsun|konuşsunlar|tartışsın|tartışsınlar|haberleşsin)(?:\s*[:,]\s*(.*))?$", re.I | re.S)
_PROJ_ADV = re.compile(r"^(?:(.+?) projesini|bu projeyi|şu projeyi|projeyi) ilerlet$", re.I)
_PROJ_NOTE1 = re.compile(r"^(?:proje belleğine ekle|projeye not ekle)\s*:\s*(.+?)\s*:\s*(.+)$", re.I | re.S)
_PROJ_NOTE2 = re.compile(r"^(.+?) projesine not ekle\s*:\s*(.+)$", re.I | re.S)
_PROJ_SET = re.compile(r"^aktif proje\s*:?\s*(.+)$", re.I)
_PROJ_SHOW = re.compile(r"^(?:(.+?) projesini (?:göster|oku)|proje belleğini (?:oku|göster))$", re.I)
_YT_SHORTS = re.compile(r"^(?:youtube|yt)\s*['’]?\s*(?:ta|da|te|de)?\s+(.+?)\s+(?:videolarını|videoları|shortslarını|shortsları)\s+(?:aç ve\s+)?kaydır$", re.I | re.S)
_SWIPE = re.compile(r"^(\d{1,2}) (?:tane )?(?:video )?kaydır(?: (\d{1,2}) saniyede bir)?$")
_DAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
_MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
_MATH_WORDS = {"artı": "+", "eksi": "-", "çarpı": "*", "kere": "*", "bölü": "/", "üssü": "**"}
_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}
_CALC_TAIL = re.compile(r"\s+(?:kaç eder|kaçtır|kaç yapar|eşittir|kaç)\s*\??$", re.I)
_LANGS = {"ingilizce": "en", "almanca": "de", "fransızca": "fr", "arapça": "ar", "türkçe": "tr", "ispanyolca": "es", "rusça": "ru"}
_TRANSLATE = re.compile(r"^['\"‘“]?(.+?)['\"’”]?(?:['’]?(?:yı|yi|yu|yü|ı|i|u|ü))?\s+(ingilizce|almanca|fransızca|arapça|türkçe|ispanyolca|rusça)\w*\s+çevir$", re.I | re.S)
_DIRECTIONS = re.compile(r"^(.+?)\s+(?:yol tarifi|rota)(?: al| göster| ver)?$")
_SEARCH_TAILS = ("hava durumu", "namaz vakitleri", "namaz vakti")
_SEARCH_FIXED = {"dolar kuru", "euro kuru", "altın fiyatları", "gram altın", "maç sonuçları", "puan durumu", "döviz kurları"}


def _pname(raw: str | None) -> str:
    return " ".join(tr_lower(raw or "").split())


def _calc(text: str) -> str | None:
    body = _CALC_TAIL.sub("", text.strip().lower())
    for w, o in _MATH_WORDS.items():
        body = re.sub(rf"\b{w}\b", f" {o} ", body)
    body = re.sub(r"(?<=\d),(?=\d)", ".", body).replace("x", " * ") if re.fullmatch(r"[\d\s.,+\-*/()x]+", body) else body
    if not re.fullmatch(r"[\d\s.+\-*/()]+", body) or not re.search(r"\d\s*(?:\*\*|[+\-*/])\s*\(?\s*\d", body):
        return None
    shown = " ".join(body.replace("**", "^").split())

    def ev(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            a, b = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6):
                raise OverflowError
            return _OPS[type(n.op)](a, b)
        raise ValueError

    try:
        res = ev(ast.parse(body.strip(), mode="eval").body)
    except ZeroDivisionError:
        return "Sıfıra bölünemez"
    except OverflowError:
        return "Sayı çok büyük"
    except (ValueError, SyntaxError, RecursionError):
        return None
    if abs(res) > 1e15:
        return "Sayı çok büyük"
    out = str(int(res)) if res == int(res) else str(round(res, 4)).replace(".", ",")
    return f"{shown} = {out}"
_CLOCK = re.compile(r"^(?:saat )?(\d{1,2})[:.](\d{2})\s*(?:'|’)?\s*(?:de|da|te|ta)?\s+(?:bana |beni )?(?:hatırlat|uyar)(?:\s*[:,]\s*(.+))?$", re.I | re.S)
_NOTE_ADD = re.compile(r"^(?:nota ekle|not al|not ekle|not düş)\s*[:,]\s*(.+)$", re.I | re.S)
_SP_PLAY = re.compile(r"^spotify (?:da )?(.+) çal$")
_PCT = re.compile(r"^(?:sesi yüzde (\d{1,3}) yap|yakınlaştır yüzde (\d{2,3}))$")
_TAB_N = re.compile(r"^(\S+) sekmeye (?:geç|git)$")
_UNITS = {"saniye": 1, "sn": 1, "dakika": 60, "dk": 60, "saat": 3600}
_TIMER = re.compile(r"^(\d{1,3}) (saniye|sn|dakika|dk|saat) sonra (.+)$", re.I | re.S)
_REMIND = re.compile(r"^(?:bana |beni )?(?:hatırlat|uyar)(?:\s*[:,]\s*(.+))?$", re.I | re.S)
_SEEK = re.compile(r"^(\d{1,3}) (?:saniye|sn) (ileri|geri)(?: sar)?$")
_SPEED = re.compile(r"^hız[ıi]? (\d)(?: (\d{1,2}))?(?: yap| olsun)?$")
OPEN_VERBS = {"git", "gir", "aç", "ac", "gidelim", "girelim", "gitsene", "girsene", "açsana", "geç", "başlat"}
SEARCH_VERBS = {"ara", "arat", "bul", "araştır", "arasana"}
APPS = {
    "hesap makinesi": "calc",
    "not defteri": "notepad",
    "dosya gezgini": "explorer",
    "chrome": "chrome",
    "ayarlar": "settings",
    "paint": "paint",
}
ORDINALS = {"ilk": 1, "birinci": 1, "ikinci": 2, "üçüncü": 3, "dördüncü": 4, "beşinci": 5}
_SITE_NAMES = {"google": "google", "youtube": "youtube", "internet": "google"}
_NUMBERS = {"bir": "1", "iki": "2", "üç": "3", "dört": "4", "beş": "5"}
_TOKENS = re.compile(
    r"""(?P<quote>"[^"]*"|“[^”]*”|(?<!\w)'[^']*'(?!\w)|‘[^’]*’)"""
    r"|[,;]|\s+(?:ve sonra|daha sonra|sonra|ardından|son olarak)\s+"
    r"|(?<=\bgir)\s+(?:ve\s+)?|(?<=\bgit)\s+(?:ve\s+)?|(?<=\baç)\s+(?:ve\s+)?"
    r"|(?<=\bara)\s+(?=(?:ve\s+)?(?:ilk|birinci|ikinci|üçüncü|\d))", re.I)
_LEAD = re.compile(r"^(?:(?:lütfen|sonra|ve|ardından|daha sonra|son olarak)\s+)+", re.I)
_STOP = {"dur", "iptal", "bırak", "stop", "vazgeç", "durdur", "yeter", "hepsini"}


_DEEDS = {"tıkla", "bas", "aç", "kapat", "git", "gir", "geç", "kaydır", "yaz", "ara", "seç", "oynat", "başlat"}
_SCROLL_WORDS = {"kaydır", "aşağı", "yukarı", "aşağıya", "yukarıya", "doğru", "sayfayı", "sayfa", "ekranı", "biraz", "az", "daha", "çok",
                 "birazcık", "iyice", "lütfen", "hemen", "şimdi", "bir", "tane", "bunu", "videoyu", "listeyi", "da", "de"}

_READ_REQUEST = re.compile(
    r"\b(?:ozetle(?:r|yin|sene|yebilir)?|oku(?:r|yun|sana|yabilir)?|bul(?:ur|un|sana|abilir)?|ozetini cikar|cevir(?:ir|in|sene|ebilir)?|acikla(?:r|yin|sana|yabilir)?)\b"
)


# Kullanıcı açıkça bir eylem de istediyse "bul" salt okuma sayılmaz (onay kuralları aynen geçerli).
_TARGET_DEEDS = {"tıkla", "tıklat", "bas", "aç", "başlat", "oynat", "çal", "seç", "gir", "yaz"}


_DESTROY = re.compile(r"\b(?:sil|gonder|ode|satin|indir|kaldir|siparis)")


def opens_then_reads(text: str) -> bool:
    """"gmail'i aç ilk maili oku": önce açma/arama, sonra okuma isteyen cümle."""
    w = normalize(text).split()
    deeds = [i for i, t in enumerate(w) if t in {"aç", "açıp", "git", "gidip", "gir", "girip", "ara", "arayıp", "tıkla", "tıklayıp"}]
    reads = [i for i, t in enumerate(w) if _READ_REQUEST.fullmatch(safety_text(t))]
    return bool(deeds and reads and deeds[0] < reads[-1]) and not _DESTROY.search(safety_text(text))


def is_read_only(text: str) -> bool:
    """Bu karar yalnızca ilk kullanıcı cümlesinden verilir."""
    hits = _READ_REQUEST.findall(safety_text(text))
    if hits and all(h.startswith("bul") for h in hits) and set(normalize(text).split()) & _TARGET_DEEDS and not _DESTROY.search(safety_text(text)):
        return False      # "arama kutusunu bul ve tıkla": bul burada okuma değil, hedefi bulmak
    return bool(hits)


def is_stop_word(text: str) -> bool:
    toks = normalize(text).split()
    return any(t in _STOP for t in toks) and all(t in _STOP | {"lütfen", "artık", "hemen", "et"} for t in toks)


def _parts(text: str):
    start = 0
    for m in _TOKENS.finditer(text):
        if m.lastgroup == "quote":
            continue
        raw = _LEAD.sub("", text[start:m.start()].strip())
        if not raw:
            continue
        # Tırnaksız "yaz ..." ve "panoya kopyala ..." satırın sonuna kadar veridir.
        if re.match(r"""(?:(?:aynen |harfi harfine )?yaz|panoya kopyala)\s+[^'"“‘]""", raw, re.I):
            break
        if normalize(raw) in OPEN_VERBS | SEARCH_VERBS:
            continue
        yield raw
        start = m.end()
    raw = _LEAD.sub("", text[start:].strip())
    if raw:
        yield raw


def _literal(raw: str) -> Command | None:
    for pat, verb in [(r"panoya kopyala\s+(.+)", "clipboard_set"), (r"(.+)\s+panoya kopyala", "clipboard_set"),
                      (r"(?:aynen |harfi harfine )?yaz\s+(.+)", "type_native"), (r"(.+)\s+yaz[.!]?", "type_native")]:
        m = re.fullmatch(pat, raw, re.I | re.S)
        if m:
            body = m.group(1).strip()
            if len(body) >= 2 and body[0] + body[-1] in {"''", '""', "“”", "‘’"}:
                body = body[1:-1]
            return Command(verb, body) if body else None
    return None


def only_dictated_reads(text: str) -> bool:
    """Her okuma fiili açık bir dikte komutunun metni içinde mi?"""
    for raw in _parts(text):
        if not is_read_only(raw):
            continue
        if _literal(raw) is None:
            return False
        if re.match(r"(?:yaz|panoya kopyala)\s+", raw, re.I):
            continue
        # Sondaki "yaz" okuma talebini geçersiz kılmaz. Metnin tamamı tırnaklı olmalı.
        m = _TOKENS.match(raw)
        if not m or m.lastgroup != "quote" or normalize(raw[m.end():]) not in {"yaz", "panoya kopyala"}:
            return False
    return True


def _desktop(raw: str) -> Command | None:
    s = " ".join(tr_lower(raw).split())
    for pattern, verb in [
        (r"pencereyi (-?\d+) (-?\d+) (?:konumuna )?taşı", "window_move"),
        (r"pencereyi (\d+)\s*(?:x|çarpı|×)\s*(\d+) boyutlandır", "window_resize"),
        (r"fareyi (-?\d+) (-?\d+) (?:konumuna )?(?:götür|taşı)", "mouse_move"),
        (r"(-?\d+) (-?\d+) konumundan (-?\d+) (-?\d+) konumuna sürükle", "drag"),
    ]:
        m = re.fullmatch(pattern, s)
        if m:
            return Command(verb, " ".join(m.groups()))
    m = re.fullmatch(r"(shift|ctrl|kontrolü?|alt|yukarı|aşağı|sağ|sol)(?: tuşunu)? (\w+) saniye basılı tut", s)
    if m:
        key, seconds = m.groups()
        key = {"kontrol": "ctrl", "kontrolü": "ctrl", "yukarı": "up", "aşağı": "down",
               "sağ": "right", "sol": "left"}.get(key, key)
        return Command("hold", f"{key} {_NUMBERS.get(seconds, seconds)}")
    return None


def _spoken(norm: str) -> str:
    norm = re.sub(r" (açar|gider|girer|açabilir) m[ıiuü]s[ıiuü]n$", " aç", norm)
    norm = re.sub(r"\b(google|youtube|internet) ?(?:a|e|ı|i|u|ü|yı|yi|ya|ye|da|de|ta|te)\b",
                  lambda m: _SITE_NAMES[m[1]], norm)
    words = norm.split()
    if words and words[-1] in {"tıkla", "bas"}:
        return " ".join(words)       # "ara butonuna tıkla": "ara" burada düğme adı
    if len(words) >= 2 and words[0] in OPEN_VERBS:
        words.append(words.pop(0))
    if len(words) >= 2 and words[0] in SEARCH_VERBS:
        words.append(words.pop(0))
    if len(words) >= 3 and words[-1] in {"google", "youtube"} and words[-2] in SEARCH_VERBS:
        words.insert(0, words.pop())
    if len(words) >= 3 and words[-2] in {"google", "youtube"} and words[-1] in SEARCH_VERBS:
        words.insert(0, words.pop(-2))
    return " ".join(words)


def _clause(norm: str, last_site: str | None) -> tuple[Command, str | None] | None:
    norm = re.sub(r"oynatma listeler?\w*", "playlist", norm)
    if norm in PHRASES:
        return Command("uia", PHRASES[norm]), last_site
    if norm in {"pencereyi kapat", "pencereyi kapa", "bu pencereyi kapat"}:
        return Command("window_close"), last_site
    if norm in {"yapıştır", "panodan yapıştır", "panoyu yapıştır"}:
        return Command("clipboard_paste"), last_site
    toks = norm.split()
    if not toks:
        return None
    # n. sonucu aç
    if (toks[0] in ORDINALS or toks[0].isdigit()) and len(toks) >= 2 and toks[1].startswith(("sonuç", "sonuc", "video")) and (
            len(toks) == 2 or (len(toks) == 3 and toks[-1] in OPEN_VERBS | {"tıkla"})):
        return Command("click_nth", str(ORDINALS.get(toks[0], toks[0]))), last_site
    if any(t.startswith("playlist") for t in toks):
        if toks[-1] in {"birleştir", "oluştur", "yap", "hazırla"}:
            return Command("spotify", "merge"), last_site
        if any(t.startswith(("incele", "listele", "göster")) for t in toks):
            return Command("spotify", "list"), last_site
        return None
    if norm in {"sekmeyi kapat", "sekme kapat", "sekmeyi kapa", "bu sekmeyi kapat"}:
        return Command("close_tab"), last_site
    if norm in {"şu düğmeye bas", "şu düğmeye tıkla", "şu butona bas", "şu butona tıkla"}:
        return Command("look"), last_site
    if norm in {"tıkla", "buraya tıkla", "tıklasana"}:
        return Command("click_at", "here"), last_site
    if norm in {"çift tık", "çift tıkla", "çift tıklasana", "iki kere tıkla"}:
        return Command("double_click_at", "here"), last_site
    if norm in {"sağ tıkla", "sağ tık"}:
        return Command("right_click_at", "here"), last_site
    if len(toks) >= 3 and toks[-1] in {"tıkla", "bas"} and toks[-2].startswith(("düğme", "buton")):
        if len(toks) > 6 or any(t.startswith("ekran") or t == "görünen" for t in toks[:-2]) or (
                len(toks) > 4 and set(toks[:-2]) & (_DEEDS | {"bak"})):
            return None          # "resme tıkla açılan menüden ayarlar butonuna bas": iki iş
        return Command("click_name", " ".join(toks[:-2])), last_site
    if len(toks) >= 3 and toks[-1] in {"geç", "geçsene"} and toks[-2].startswith("pencere"):
        return Command("focus_window", " ".join(toks[:-2])), last_site
    if norm in {"notlarımı oku", "notlarımı listele", "notlarımı göster", "notları oku"}:
        return Command("note_list"), last_site
    sp = {"spotify duraklat": "pause", "spotify durdur": "pause", "spotify devam et": "play", "spotify sonraki şarkı": "next",
          "spotify önceki şarkı": "prev", "spotify sonraki": "next", "spotify önceki": "prev", "şu an ne çalıyor": "now",
          "spotify ne çalıyor": "now"}
    if norm in sp:
        return Command("spotify", sp[norm]), last_site
    spm = _SP_PLAY.match(norm)
    if spm:
        return Command("spotify", f"play {spm.group(1)}"), last_site
    if norm == "ekran görüntüsü al":
        return Command("key", "win+printscreen"), last_site
    if norm in EXTRA_PHRASES:
        return EXTRA_PHRASES[norm], last_site
    pm = _PCT.match(norm)
    if pm:
        return (Command("volume", f"set {pm.group(1)}") if pm.group(1) else Command("zoom", pm.group(2))), last_site
    tn = _TAB_N.match(norm)
    if tn and (tn.group(1) in ORDINALS or tn.group(1).isdigit()):
        n = ORDINALS.get(tn.group(1), tn.group(1))
        return Command("tab", str(n)), last_site
    if norm in SOCIAL_PHRASES:
        return Command("social", SOCIAL_PHRASES[norm]), last_site
    if norm in SNAP_PHRASES:
        return Command("key", SNAP_PHRASES[norm]), last_site
    if len(toks) >= 3 and toks[-1] in {"aç", "tıkla", "seç", "bas"}:
        if toks[-2] in {"yazanı", "yazana", "yazan"}:
            return Command("click", " ".join(toks[:-2])), last_site
        if len(toks) >= 4 and toks[-3] == "başlıklı" and toks[-2].startswith(("video", "bağlantı", "link", "yazı")):
            return Command("click", " ".join(toks[:-3])), last_site
    if norm in MEDIA_PHRASES:
        return Command("media", MEDIA_PHRASES[norm]), last_site
    if norm in NAV_PHRASES:
        return Command("nav", NAV_PHRASES[norm]), last_site
    m = _SEEK.match(norm)
    if m:
        return Command("media", f"seek {'-' if m.group(2) == 'geri' else ''}{int(m.group(1))}"), last_site
    m = _SPEED.match(norm)
    if m:
        return Command("media", f"speed {m.group(1)}" + (f".{m.group(2)}" if m.group(2) else "")), last_site
    if "kaydır" in toks:
        if not set(toks) <= _SCROLL_WORDS:
            return None          # cümlede kaydırmadan başka iş var: model anlasın
        return Command("scroll", "up" if "yukarı" in toks else "down"), last_site
    if toks[-1] in OPEN_VERBS and len(toks) >= 2:
        rest = " ".join(toks[:-1])
        if rest in SITES:
            site = rest.split()[0]
            return Command("open", SITES[rest]), site if site in SITE_SEARCH else "google"
        for key, exe in APPS.items():
            if rest in {key, key+"ni", key+"nı", key+"u", key+"yi", key+"ı"}:
                return Command("launch", exe), last_site
        return None
    if toks[-1] in SEARCH_VERBS and len(toks) >= 2:
        q = toks[:-1]
        site = last_site
        if q[0] in SITES and len(q) > 1:
            site, q = q[0], q[1:]
        query = " ".join(q)
        if site in SITE_SEARCH:
            return Command("open", SITE_SEARCH[site].format(q=quote(query))), last_site
        return Command("search", query), last_site
    return None


def route(text: str) -> list[Command] | None:
    if normalize(text) in {"zamanlayıcıları iptal et", "hatırlatıcıları iptal et", "zamanlayıcıyı iptal et"}:
        return [Command("timers_cancel")]
    for rx, tail in ((_ASK, None), (_ASK_SEL, "@secili"), (_ASK_PAGE, "@sayfa")):
        am = rx.match(text.strip())
        if am:
            who = "claude" if am.group(1).lower() == "claude" else "chatgpt"
            return [Command("ask", f"{who} {tail or am.group(2).strip()}")]
    raw = text.strip()
    rm = _RELAY.match(raw)
    if rm:
        return [Command("relay", f"3||{(rm.group(1) or '').strip()}")]
    pm0 = _PROJ_ADV.match(raw)
    if pm0:
        return [Command("relay", f"3|{_pname(pm0.group(1))}|")]
    pn = _PROJ_NOTE1.match(raw) or _PROJ_NOTE2.match(raw)
    if pn:
        return [Command("project_note", f"{_pname(pn.group(1))}|{pn.group(2).strip()}")]
    ps = _PROJ_SET.match(raw)
    if ps:
        return [Command("project_set", _pname(ps.group(1)))]
    psh = _PROJ_SHOW.match(raw)
    if psh:
        return [Command("project_show", _pname(psh.group(1)))]
    ys = _YT_SHORTS.match(raw)
    if ys and len(ys.group(1)) <= 100 and not secret_reason(ys.group(1)):
        return [Command("yt_shorts", ys.group(1).strip()), Command("swipe", "10 6")]
    sw = _SWIPE.match(normalize(text))
    if sw:
        return [Command("swipe", f"{int(sw.group(1))} {sw.group(2) or 6}")]
    low = normalize(text)
    if low in {"saat kaç", "saat kaç oldu", "şu an saat kaç"}:
        return [Command("say", f"Saat {_now():%H:%M}")]
    if low in {"bugün günlerden ne", "bugünün tarihi ne", "bugün ayın kaçı", "tarih ne", "bugün günlerden ne"}:
        n = _now()
        return [Command("say", f"Bugün {n.day} {_MONTHS[n.month - 1]} {n.year} {_DAYS[n.weekday()]}")]
    if low in {"pomodoro başlat", "25 dakika odaklan", "odaklanmaya başla", "pomodoro"}:
        return [Command("later", "1500 notify Mola zamanı, 5 dakika dinlen"), Command("later", "1800 notify Mola bitti, çalışmaya dön")]
    calc = _calc(text)
    if calc:
        return [Command("say", calc)]
    tr = _TRANSLATE.match(text.strip())
    if tr:
        body = tr.group(1).strip()
        if secret_reason(body) or len(body) > 300:
            return None
        return [Command("open", f"https://translate.google.com/?sl=auto&tl={_LANGS[tr.group(2).lower()]}&text={quote(body)}&op=translate")]
    if low in _SEARCH_FIXED or any(low.endswith(t) and len(low) <= 60 for t in _SEARCH_TAILS):
        return [Command("search", low)]
    dm = _DIRECTIONS.match(low)
    if dm and len(dm.group(1)) <= 80 and not set(dm.group(1).split()) & (_DEEDS | {"sonra", "önce"}):
        return [Command("open", f"https://www.google.com/maps/dir/?api=1&destination={quote(dm.group(1))}")]
    cm = _CLOCK.match(text.strip())
    if cm and int(cm.group(1)) < 24 and int(cm.group(2)) < 60:
        now = _now()
        target = now.replace(hour=int(cm.group(1)), minute=int(cm.group(2)), second=0, microsecond=0)
        secs = int((target - now).total_seconds())
        if secs <= 0:
            secs += 86400
        return [Command("later", f"{secs} notify {(cm.group(3) or 'Süre doldu').strip()}")]
    nm = _NOTE_ADD.match(text.strip())
    if nm:
        return [Command("note_add", nm.group(1).strip())]
    tm = _TIMER.match(text.strip())
    if tm:
        secs = int(tm.group(1)) * _UNITS[tr_lower(tm.group(2))]
        rest = tm.group(3).strip()
        rm = _REMIND.match(rest)
        if rm:
            return [Command("later", f"{secs} notify {(rm.group(1) or 'Süre doldu').strip()}")]
        inner = route(rest)
        if inner and len(inner) == 1 and inner[0].verb in {"media", "nav", "open"}:
            return [Command("later", f"{secs} {inner[0].verb} {inner[0].arg}")]
        return None
    cmds: list[Command] = []
    last_site: str | None = None
    for raw in _parts(text):
        direct = _literal(raw) or _desktop(raw)
        if direct:
            if direct.verb == "type_native" and cmds and cmds[-1] == Command("launch", "notepad"):
                direct = Command("notepad_write", direct.arg)
            cmds.append(direct)
            continue
        norm = _spoken(normalize(raw))
        if ("playlist" in norm or "oynatma liste" in norm) and any(
                t in norm.split() for t in {"oluşturma", "birleştirme", "istemiyorum", "yapma"}):
            return []  # Açık olumsuzluğu modele aktarma.
        res = _clause(norm, last_site)
        if res is None:
            return None
        cmd, last_site = res
        cmds.append(cmd)
    return cmds or None


_FILLERS = {"hmm", "hım", "hımm", "ııı", "ıı", "ee", "eee", "eeee", "şey", "yani", "ah", "oh", "evet", "tamam"}


def is_noise(text: str) -> bool:
    """Boş, çok kısa ya da dolgu sesi mi? (hiçbir adım çalışmamalı)"""
    toks = normalize(text).split()
    if not toks:
        return True
    joined = "".join(toks)
    if len(joined) < 3 and not is_stop_word(text):
        return True
    return all(t in _FILLERS or len(set(t)) == 1 for t in toks) and not is_stop_word(text)
