"""Dağınık/ağız ağzına Türkçe cümleler: yönlendirici ya doğru komutu üretir ya da (None) yapay zekâya bırakır.
Tehlikeli işler hiçbir zaman kural yoluyla doğrudan komuta dönmez."""
import pytest

from kus_bakisi.commands import Command
from kus_bakisi.router import is_stop_word, route

C = Command
KNOWN = [
    ("google aç", [C("open", "https://www.google.com")]),
    ("youtubeda kedi videosu ara", [C("open", "https://www.youtube.com/results?search_query=kedi%20videosu")]),
    ("yarın hava nasıl olacak diye ara", [C("search", "yarın hava nasıl olacak diye")]),
    ("chrome'u aç", [C("launch", "chrome")]),
    ("sekmeyi kapat", [C("close_tab")]),
    ("yeni sekme aç", [C("tab", "new")]),
    ("sayfayı aşağı kaydır", [C("scroll", "down")]),
    ("ilk sonucu aç", [C("click_nth", "1")]),
    ("geri dön", [C("nav", "back")]),
    ("sesi aç", [C("media", "unmute")]),
    ("sesi yüzde 30 yap", [C("volume", "set 30")]),
    ("not defterini aç", [C("launch", "notepad")]),
    ("hesap makinesini aç", [C("launch", "calc")]),
    ("12 çarpı 7 kaç", [C("say", "12 * 7 = 84")]),
    ("3 artı 4 eşittir", [C("say", "3 + 4 = 7")]),
    ("pencereyi küçült", [C("key", "win+down")]),
    ("masaüstünü göster", [C("key", "win+d")]),
    ("hepsini seç", [C("key", "ctrl+a")]),
    ("geri al", [C("key", "ctrl+z")]),
    ("kaydet", [C("key", "ctrl+s")]),
    ("ekranın görüntüsünü al", [C("key", "win+printscreen")]),
]


@pytest.mark.parametrize("text,expected", KNOWN)
def test_known_sentences(text, expected):
    assert route(text) == expected


# Kural yolu bunları ÇÖZMEMELİ: yapay zekâya (ve güvenlik denetimine) gitmeli.
TO_AI = ["bilgisayarı kapat", "dosyayı sil", "merhaba", "naber", "hmm evet şey", "tamam",
         "şimdi önce ana ekrana gel ve bir proje başlat adı caretta olacak",
         "internette skydive hakkında araştırma yap", "kuş bakışı nedir", "yeni dosya oluştur adı notlar"]


@pytest.mark.parametrize("text", TO_AI)
def test_left_to_ai(text):
    assert route(text) is None


@pytest.mark.parametrize("text", ["dur", "bırak", "yeter dur artık", "hepsini durdur", "iptal", "vazgeç", "DUR LÜTFEN"])
def test_stop_words(text):
    assert is_stop_word(text)


@pytest.mark.parametrize("text", ["durumu anlat", "dur ve google aç", "yeter kadar ara"])
def test_not_stop_words(text):
    assert not is_stop_word(text)
