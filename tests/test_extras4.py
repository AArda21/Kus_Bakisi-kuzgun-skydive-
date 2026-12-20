from datetime import datetime

import pytest

import kus_bakisi.router as R
from kus_bakisi.commands import Command
from kus_bakisi.router import route
from kus_bakisi.safety import check
from test_extras import mkp, yes


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    monkeypatch.setattr(R, "_now", lambda: datetime(2026, 12, 20, 14, 5))


def test_time_and_date():
    assert route("saat kaç") == [Command("say", "Saat 14:05")]
    assert route("bugün günlerden ne") == [Command("say", "Bugün 20 Aralık 2026 Pazar")]
    assert route("bugünün tarihi ne") == [Command("say", "Bugün 20 Aralık 2026 Pazar")]


@pytest.mark.parametrize("text,out", [
    ("5 çarpı 3 kaç eder", "15"), ("12 bölü 4", "3"), ("2 artı 2 kaçtır", "4"), ("10 eksi 3,5", "6,5"),
    ("2 üssü 10 kaç eder", "1024"), ("(3 + 4) * 2 kaç eder", "14"), ("10 bölü 3 kaç eder", "3,3333"),
    ("yüzde 20 si 150 kaç eder", None),
])
def test_calc(text, out):
    got = route(text)
    if out is None:
        return
    assert len(got) == 1 and got[0].verb == "say" and got[0].arg.endswith(f" = {out}")


def test_calc_rejects_bad_math():
    assert route("5 bölü 0 kaç eder") == [Command("say", "Sıfıra bölünemez")]
    assert route("9999 üssü 9999 kaç eder") == [Command("say", "Sayı çok büyük")]


def test_say_safety():
    assert check(Command("say", "Saat 14:05")).action == "allow"
    assert check(Command("say", "x" * 501)).action == "deny"


def test_pomodoro():
    assert route("25 dakika odaklan") == [Command("later", "1500 notify Mola zamanı, 5 dakika dinlen"),
                                          Command("later", "1800 notify Mola bitti, çalışmaya dön")]
    assert route("pomodoro başlat") == route("25 dakika odaklan")


def test_translate_and_search_and_maps_and_school():
    assert route("merhaba dünya ingilizceye çevir") == [Command(
        "open", "https://translate.google.com/?sl=auto&tl=en&text=merhaba%20d%C3%BCnya&op=translate")]
    assert route("'günaydın'ı almancaya çevir")[0].arg.endswith("tl=de&text=g%C3%BCnayd%C4%B1n&op=translate")
    assert route("kartım 4111 1111 1111 1111 ingilizceye çevir") is None
    assert route("fatsa hava durumu") == [Command("search", "fatsa hava durumu")]
    assert route("dolar kuru") == [Command("search", "dolar kuru")]
    assert route("fatsa yol tarifi") == [Command("open", "https://www.google.com/maps/dir/?api=1&destination=fatsa")]
    assert route("e okul aç") == [Command("open", "https://e-okul.meb.gov.tr")]
    assert route("mebbis aç") == [Command("open", "https://mebbis.meb.gov.tr")]


async def test_say_in_pipeline():
    p, gate, slept, events = mkp()
    r = await p.handle_text("saat kaç", yes)
    assert r.status == "ok" and "Saat 14:05" in r.message
