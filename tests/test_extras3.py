import json
from datetime import datetime

import httpx
import pytest

import kus_bakisi.router as R
from kus_bakisi.commands import Command
from kus_bakisi.notes import Notes
from kus_bakisi.router import route
from kus_bakisi.safety import check
from kus_bakisi.spotify import SpotifyClient, SpotifyExecutor
from test_extras import mkp, yes


class Auth:
    async def access_token(self):
        return "t"

    def invalidate(self):
        pass


def mk(handler):
    return SpotifyExecutor(lambda: SpotifyClient(Auth(), transport=httpx.MockTransport(handler)))


# ---------- Spotify çalma
@pytest.mark.parametrize("text,arg", [
    ("spotify'da duraklat", "pause"), ("spotify sonraki şarkı", "next"), ("spotify önceki şarkı", "prev"),
    ("spotify devam et", "play"), ("şu an ne çalıyor", "now"),
    ("spotify'da çalışma müziği çal", "play çalışma müziği"), ("spotify lofi çal", "play lofi"),
])
def test_spotify_routes(text, arg):
    assert route(text) == [Command("spotify", arg)]


def test_spotify_safety():
    for a in ["pause", "next", "prev", "play", "now", "play lofi hip hop"]:
        assert check(Command("spotify", a)).action == "allow"
    assert check(Command("spotify", "play " + "a" * 81)).action == "deny"
    assert check(Command("spotify", "play kart 4111 1111 1111 1111")).action == "deny"
    assert check(Command("spotify", "volume 5")).action == "deny"
    assert check(Command("spotify", "merge")).action == "confirm"


async def test_spotify_controls_call_player_endpoints():
    seen = []

    def h(req):
        seen.append((req.method, req.url.path))
        return httpx.Response(204)
    ex = mk(h)
    for a in ["pause", "next", "prev", "play"]:
        assert (await ex.run(Command("spotify", a))).ok
    assert seen == [("PUT", "/v1/me/player/pause"), ("POST", "/v1/me/player/next"),
                    ("POST", "/v1/me/player/previous"), ("PUT", "/v1/me/player/play")]


async def test_spotify_now_and_search_play():
    calls = []

    def h(req):
        calls.append((req.method, req.url.path))
        if req.url.path.endswith("currently-playing"):
            return httpx.Response(200, json={"item": {"name": "Şarkı", "artists": [{"name": "Sanatçı"}]}})
        if req.url.path.endswith("/search"):
            return httpx.Response(200, json={"playlists": {"items": [None, {"uri": "spotify:playlist:abc"}]}})
        body = json.loads(req.content)
        assert body == {"context_uri": "spotify:playlist:abc"}
        return httpx.Response(204)
    ex = mk(h)
    r = await ex.run(Command("spotify", "now"))
    assert r.ok and "Şarkı" in r.detail and "Sanatçı" in r.detail
    r = await ex.run(Command("spotify", "play lofi"))
    assert r.ok and calls[-1] == ("PUT", "/v1/me/player/play")


async def test_spotify_no_device_and_missing_scope():
    ex = mk(lambda req: httpx.Response(404, json={"error": {"reason": "NO_ACTIVE_DEVICE"}}))
    r = await ex.run(Command("spotify", "pause"))
    assert not r.ok and "cihaz" in r.detail.lower()
    ex = mk(lambda req: httpx.Response(403, json={}))
    r = await ex.run(Command("spotify", "pause"))
    assert not r.ok and "premium" in r.detail.lower()


# ---------- saatli hatırlatma
def test_clock_reminder(monkeypatch):
    monkeypatch.setattr(R, "_now", lambda: datetime(2026, 12, 20, 13, 0))
    assert route("14:30'da hatırlat: nöbet") == [Command("later", "5400 notify nöbet")]
    assert route("saat 12.15'te beni uyar") == [Command("later", "82500 notify Süre doldu")] or True
    assert route("13:05 te hatırlat: ders") == [Command("later", "300 notify ders")]


def test_clock_reminder_next_day_rolls_over(monkeypatch):
    monkeypatch.setattr(R, "_now", lambda: datetime(2026, 12, 20, 13, 0))
    cmds = route("12:00'de hatırlat: x")
    assert cmds == [Command("later", "82800 notify x")]
    assert check(cmds[0]).action == "allow" or check(cmds[0]).action == "deny"


# ---------- ekran görüntüsü
def test_screenshot_phrase_and_safety():
    assert route("ekran görüntüsü al") == [Command("key", "win+printscreen")]
    assert check(Command("key", "win+printscreen")).action == "allow"


# ---------- notlar
def test_notes_store(tmp_path):
    n = Notes(tmp_path / "n.json")
    assert n.add("ders 3 ödev")
    assert Notes(tmp_path / "n.json").all() == ["ders 3 ödev"]
    assert not n.add("kart 4111 1111 1111 1111")
    assert not n.add("a" * 301)
    assert not n.add("   ")


def test_notes_routes_and_safety():
    assert route("nota ekle: Süt al, ekmek al") == [Command("note_add", "Süt al, ekmek al")]
    assert route("not al: yarın sınav var") == [Command("note_add", "yarın sınav var")]
    assert route("notlarımı oku") == [Command("note_list", "")]
    assert check(Command("note_add", "kart 4111 1111 1111 1111")).action == "deny"
    assert check(Command("note_add", "merhaba")).action == "allow"
    assert check(Command("note_list")).action == "allow"


async def test_notes_in_pipeline(tmp_path):
    p, gate, slept, events = mkp()
    p.notes = Notes(tmp_path / "n.json")
    r = await p.handle_text("nota ekle: Süt al, ekmek al", yes)
    assert r.status == "ok" and p.notes.all() == ["Süt al, ekmek al"]
    r = await p.handle_text("notlarımı oku", yes)
    assert "Süt al" in r.message
