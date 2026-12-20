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
