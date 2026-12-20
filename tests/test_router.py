import pytest
from kus_bakisi.commands import Command
from kus_bakisi.router import route, is_stop_word

G = Command("open", "https://www.google.com")


@pytest.mark.parametrize("t", ["Google'a git", "Google'a gir", "google aç", "GOOGLE'A GİT"])
def test_open_synonyms(t):
    assert route(t) == [G]


def test_multi_step():
    assert route("Google'a git, kedi videoları ara, ilk sonucu aç") == [
        G, Command("search", "kedi videoları"), Command("click_nth", "1")]


def test_search_follows_last_site():
    assert route("youtube'a git sonra müzik ara") == [
        Command("open", "https://www.youtube.com"),
        Command("open", "https://www.youtube.com/results?search_query=m%C3%BCzik")]


def test_simple_commands():
    assert route("sekmeyi kapat") == [Command("close_tab")]
    assert route("aşağı kaydır") == [Command("scroll", "down")]
    assert route("hesap makinesini aç") == [Command("launch", "calc")]
    assert route("ikinci sonucu aç") == [Command("click_nth", "2")]


@pytest.mark.parametrize("t", ["", "hmm", "ııı", "blabla.xyz'ye git", "bugün hava güzel"])
def test_unknown_returns_none(t):
    assert route(t) is None


def test_partial_understanding_returns_none():
    assert route("google'a git, sonra bilinmeyen bir şey yap") is None


def test_stop_word():
    assert is_stop_word("DUR!") is True
    assert is_stop_word("dur dur") is True
    assert is_stop_word("google'a git") is False


@pytest.mark.parametrize("t", ["", "  ", "hmm", "ııı", "Ee", "eee", "şey", "a"])
def test_is_noise_true(t):
    from kus_bakisi.router import is_noise
    assert is_noise(t) is True


@pytest.mark.parametrize("t", ["google'a git", "dur", "kedi videoları ara"])
def test_is_noise_false(t):
    from kus_bakisi.router import is_noise
    assert is_noise(t) is False


@pytest.mark.parametrize("t", ["İlk SONUCU aç", "İLK SONUCU AÇ", "ilk sonucu aç"])
def test_ordinal_uppercase(t):
    assert route(t) == [Command("click_nth", "1")]


@pytest.mark.parametrize("text", ["googlea git", "Google a gir", "aç Google'ı", "Lütfen Google'ı açar mısın?",
                                  "internete git", "Google’a geç", "Google'ı açabilir misin"])
def test_spoken_site_variants(text):
    assert route(text) == [G]


@pytest.mark.parametrize("text", ["şunu ara Google'da", "Google da şunu arat", "Google'da şunu ara",
                                  "ara şunu google'da", "şunu googleda ara", "şunu araştır"])
def test_inverted_search(text):
    assert route(text) == [Command("search", "şunu")]


@pytest.mark.parametrize("text", ["YouTube'a gir, lofi müzik ara, ikinci sonucu aç",
                                  "youtube'a gir ve lofi müzik ara ardından 2. videoya tıkla",
                                  "YouTube a gir lofi müzik ara ikinci sonucu aç"])
def test_spoken_youtube_sequence(text):
    assert route(text) == [Command("open", "https://www.youtube.com"),
                           Command("open", "https://www.youtube.com/results?search_query=lofi%20m%C3%BCzik"),
                           Command("click_nth", "2")]


@pytest.mark.parametrize("raw,body", [("'merhaba dünya' yaz", "merhaba dünya"), ("Merhaba Dünya yaz", "Merhaba Dünya"),
                                      ("“Çığ, sonra ŞÜ!” yaz", "Çığ, sonra ŞÜ!"),
                                      ('yaz "Ve sonra, sil"', "Ve sonra, sil"),
                                      ("yaz Merhaba, sonra tıkla", "Merhaba, sonra tıkla")])
def test_dictation_not_reparsed_as_instructions(raw, body):
    assert route("Not defterini aç, " + raw) == [Command("launch", "notepad"), Command("notepad_write", body)]


@pytest.mark.parametrize("text,cmd", [
    ("pencereyi kapat", Command("window_close")), ("Pencereyi -320 25 konumuna taşı", Command("window_move", "-320 25")),
    ("pencereyi 800 x 600 boyutlandır", Command("window_resize", "800 600")),
    ("shift tuşunu 2 saniye basılı tut", Command("hold", "shift 2")),
    ("kontrolü bir saniye basılı tut", Command("hold", "ctrl 1")),
    ("panoya kopyala ÇĞİ", Command("clipboard_set", "ÇĞİ")),
    ("panodan yapıştır", Command("clipboard_paste")), ("Tamam butonuna bas", Command("click_name", "tamam")),
    ("oynatma listelerimi birleştir", Command("spotify", "merge")),
    ("çift tık", Command("double_click_at", "here")), ("şu butona tıkla", Command("look")),
    ("fareyi -30 40 konumuna götür", Command("mouse_move", "-30 40")),
    ("10 20 konumundan 30 40 konumuna sürükle", Command("drag", "10 20 30 40")),
])
def test_native_phrases(text, cmd):
    assert route(text) == [cmd]


def test_search_conjunction_and_stop_during_compound():
    assert route("matematik ve fizik ara") == [Command("search", "matematik ve fizik")]
    assert is_stop_word("lütfen dur")
    assert is_stop_word("dur artık")
    assert route("not defteri hakkında haber aç") is None


@pytest.mark.parametrize("text", ["karma playlist oluşturma", "playlistlerimi birleştirme", "playlist oluşturmak istemiyorum"])
def test_no_merge_on_negation(text):
    assert Command("spotify", "merge") not in (route(text) or [])


import pytest as _pt2
from kus_bakisi.commands import Command as _C
from kus_bakisi.router import route as _route


@_pt2.mark.parametrize("text,expected", [
    ("sonraki video", [_C("media", "next")]),
    ("Bir sonraki", [_C("media", "next")]),
    ("sonrakine geç", [_C("media", "next")]),
    ("önceki video", [_C("media", "prev")]),
    ("duraklat", [_C("media", "pause")]),
    ("videoyu durdur", [_C("media", "pause")]),
    ("oynat", [_C("media", "play")]),
    ("sesi kapat", [_C("media", "mute")]),
    ("sessize al", [_C("media", "mute")]),
    ("sesi aç", [_C("media", "unmute")]),
    ("10 saniye ileri sar", [_C("media", "seek 10")]),
    ("30 saniye geri sar", [_C("media", "seek -30")]),
    ("geri sar", [_C("media", "seek -10")]),
    ("ileri sar", [_C("media", "seek 10")]),
    ("hızı 1.5 yap", [_C("media", "speed 1.5")]),
    ("hızı 2 yap", [_C("media", "speed 2")]),
    ("tam ekran", [_C("media", "fullscreen")]),
    ("geri git", [_C("nav", "back")]),
    ("ileri git", [_C("nav", "forward")]),
    ("sayfayı yenile", [_C("nav", "reload")]),
    ("yenile", [_C("nav", "reload")]),
    ("sayfanın başına git", [_C("nav", "top")]),
    ("en alta git", [_C("nav", "bottom")]),
    ("TikTok'a git", [_C("open", "https://www.tiktok.com")]),
    ("Shorts'a git", [_C("open", "https://www.youtube.com/shorts")]),
    ("Reddit'e git", [_C("open", "https://www.reddit.com")]),
    ("Netflix'e gir", [_C("open", "https://www.netflix.com")]),
    ("haritalara git", [_C("open", "https://www.google.com/maps")]),
    ("Twitch'e gir", [_C("open", "https://www.twitch.tv")]),
])
def test_media_nav_and_sites(text, expected):
    assert _route(text) == expected


def test_dur_still_stops_but_durdur_pauses():
    from kus_bakisi.router import is_stop_word
    # çıplak "durdur" güvenli tarafta kalıp işi keser; "videoyu durdur" videoyu duraklatır
    assert is_stop_word("dur") and is_stop_word("durdur") and not is_stop_word("videoyu durdur")


def test_multi_step_with_media():
    assert _route("YouTube'a git, lofi ara, sonraki video") is not None
    assert _route("TikTok'a git, sonraki video, sonraki video") == [
        _C("open", "https://www.tiktok.com"), _C("media", "next"), _C("media", "next")]
