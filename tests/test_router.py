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
