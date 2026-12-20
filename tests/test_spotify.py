import asyncio
import base64
import hashlib
import json
import random
import socket
from datetime import date

import httpx
import pytest

from kus_bakisi.commands import Command
from kus_bakisi.config import Settings
from kus_bakisi.executors import Dispatcher, StepResult
from kus_bakisi.router import route
from kus_bakisi.safety import check
from kus_bakisi.spotify import (SpotifyAuth, SpotifyAuthError, SpotifyClient, SpotifyError, SpotifyExecutor,
                                TokenStore, authorize_url, make_pkce, merge_uris, parse_callback_request,
                                wait_for_code)


def test_pkce():
    v, c = make_pkce()
    assert 43 <= len(v) <= 128
    assert c == base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).decode().rstrip("=")
    assert "=" not in c


def test_authorize_url():
    u = authorize_url("CID", "http://127.0.0.1:8888/callback", "CH", "ST")
    for part in ("client_id=CID", "response_type=code", "code_challenge_method=S256", "code_challenge=CH", "state=ST",
                 "redirect_uri=http%3A%2F%2F127.0.0.1%3A8888%2Fcallback", "playlist-modify-private"):
        assert part in u


def test_parse_callback():
    ok = "GET /callback?code=abc&state=xyz HTTP/1.1\r\nHost: x\r\n\r\n"
    assert parse_callback_request(ok, "xyz") == "abc"
    with pytest.raises(SpotifyAuthError):
        parse_callback_request(ok, "başka")
    with pytest.raises(SpotifyAuthError):
        parse_callback_request("GET /callback?error=access_denied&state=xyz HTTP/1.1\r\n\r\n", "xyz")
    with pytest.raises(SpotifyAuthError):
        parse_callback_request("GET /callback?state=xyz HTTP/1.1\r\n\r\n", "xyz")


async def test_wait_for_code_real_socket():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    task = asyncio.create_task(wait_for_code(port, "ST", timeout=5))
    await asyncio.sleep(0.1)
    r, w = await asyncio.open_connection("127.0.0.1", port)
    w.write(b"GET /favicon.ico HTTP/1.1\r\nHost: x\r\n\r\n")
    await w.drain()
    await r.read(200)
    w.close()
    r, w = await asyncio.open_connection("127.0.0.1", port)
    w.write(b"GET /callback?code=KOD&state=ST HTTP/1.1\r\nHost: x\r\n\r\n")
    await w.drain()
    await r.read(500)
    w.close()
    assert await task == "KOD"


def test_merge_uris_dedupe_order_cap_shuffle():
    assert merge_uris([["a", "b"], ["b", "c"]], shuffle=False) == ["a", "b", "c"]
    big = [[f"u{i}" for i in range(12000)]]
    assert len(merge_uris(big, shuffle=False)) == 10000
    out = merge_uris([["a", "b", "c", "d", "e", "f"]], shuffle=True, rng=random.Random(1))
    assert sorted(out) == list("abcdef") and out != list("abcdef")


class FakeAuth:
    def __init__(self):
        self.n, self.invalidated = 0, 0

    async def access_token(self):
        self.n += 1
        return f"T{self.n}"

    def invalidate(self):
        self.invalidated += 1


def track(i, shape="item"):
    return {shape: {"uri": f"spotify:track:{i}"}}


def make_api():
    log = {"created": None, "added": [], "calls": []}

    def handler(req: httpx.Request) -> httpx.Response:
        path = req.url.path
        log["calls"].append((req.method, path))
        assert req.headers["authorization"].startswith("Bearer T")
        if req.method == "GET" and path == "/v1/me/playlists":
            if req.url.params.get("offset") == "1":
                return httpx.Response(200, json={"items": [
                    {"id": "D", "name": "Kilitli", "items": {"total": 5}},
                    {"id": "K", "name": "Karma 01.01.2026", "items": {"total": 9}}], "next": None})
            return httpx.Response(200, json={"items": [
                {"id": "A", "name": "Sabah", "items": {"total": 2}},
                {"id": "B", "name": "Koşu", "tracks": {"total": 4}}],
                "next": "https://api.spotify.com/v1/me/playlists?offset=1&limit=50"})
        if req.method == "GET" and path == "/v1/playlists/A/items":
            return httpx.Response(200, json={"items": [track(1), track(2)], "next": None})
        if req.method == "GET" and path == "/v1/playlists/B/items":
            return httpx.Response(200, json={"items": [track(2, "track"), track(3),
                                                       {"item": {"uri": "spotify:local:x"}}, {"item": None}, track(4)], "next": None})
        if req.method == "GET" and path == "/v1/playlists/D/items":
            return httpx.Response(403, json={"error": {"status": 403}})
        if req.method == "POST" and path == "/v1/me/playlists":
            log["created"] = json.loads(req.content)
            return httpx.Response(201, json={"id": "NEW"})
        if req.method == "POST" and path == "/v1/playlists/NEW/items":
            log["added"].append(json.loads(req.content)["uris"])
            return httpx.Response(201, json={"snapshot_id": "s"})
        return httpx.Response(404)
    return httpx.MockTransport(handler), log


async def test_merge_playlists_end_to_end():
    transport, log = make_api()
    c = SpotifyClient(FakeAuth(), transport=transport, today=lambda: date(2026, 12, 20))
    res = await c.merge_playlists(shuffle=False)
    assert log["created"]["name"] == "Karma 20.12.2026" and log["created"]["public"] is False
    assert log["added"] == [[f"spotify:track:{i}" for i in (1, 2, 3, 4)]]
    assert res.playlists_used == 2 and res.playlists_skipped == 1 and res.tracks_unique == 4 and res.tracks_total == 5
    assert not any(m == "GET" and p == "/v1/playlists/K/items" for m, p in log["calls"])  # eski Karma kaynak olmaz
    assert not any("/users/" in p or p.endswith("/tracks") for _, p in log["calls"])      # eski uç noktalar yok


async def test_add_items_batches_of_100():
    transport, log = make_api()
    c = SpotifyClient(FakeAuth(), transport=transport)
    await c.add_items("NEW", [f"spotify:track:{i}" for i in range(230)])
    assert [len(b) for b in log["added"]] == [100, 100, 30]


async def test_merge_with_no_tracks_raises():
    def handler(req):
        if req.url.path == "/v1/me/playlists":
            return httpx.Response(200, json={"items": [], "next": None})
        return httpx.Response(404)
    c = SpotifyClient(FakeAuth(), transport=httpx.MockTransport(handler))
    with pytest.raises(SpotifyError):
        await c.merge_playlists()


async def test_401_refreshes_once():
    calls = {"n": 0}

    def handler(req):
        calls["n"] += 1
        return httpx.Response(401) if calls["n"] == 1 else httpx.Response(200, json={"items": [], "next": None})
    auth = FakeAuth()
    c = SpotifyClient(auth, transport=httpx.MockTransport(handler))
    assert await c.playlists() == [] and auth.invalidated == 1 and calls["n"] == 2


async def test_429_honors_retry_after():
    calls, slept = {"n": 0}, []

    def handler(req):
        calls["n"] += 1
        return httpx.Response(429, headers={"Retry-After": "2"}) if calls["n"] == 1 else httpx.Response(200, json={"items": [], "next": None})

    async def sleep(s):
        slept.append(s)
    c = SpotifyClient(FakeAuth(), transport=httpx.MockTransport(handler), sleep=sleep)
    await c.playlists()
    assert slept == [2.0]


async def test_auth_refresh_and_cache(tmp_path):
    store = TokenStore(tmp_path / "sp.json")
    store.save({"refresh_token": "RT", "access_token": "OLD", "expires_at": 0})
    posts = []

    def handler(req):
        posts.append(req.content.decode())
        return httpx.Response(200, json={"access_token": "NEW", "expires_in": 3600})
    a = SpotifyAuth("CID", "http://127.0.0.1:8888/callback", store, transport=httpx.MockTransport(handler), clock=lambda: 1000.0)
    assert await a.access_token() == "NEW" and await a.access_token() == "NEW"
    assert len(posts) == 1 and "grant_type=refresh_token" in posts[0] and "refresh_token=RT" in posts[0]
    assert store.load()["refresh_token"] == "RT"  # yenileme yanıtı yeni anahtar vermezse eskisi korunur


async def test_auth_login_flow(tmp_path):
    store = TokenStore(tmp_path / "sp.json")
    opened, posts = [], []

    def handler(req):
        posts.append(req.content.decode())
        return httpx.Response(200, json={"access_token": "AT", "refresh_token": "RT2", "expires_in": 3600})

    async def fake_wait(port, state, timeout=120.0):
        assert f"state={state}" in opened[0]
        return "KOD"
    a = SpotifyAuth("CID", "http://127.0.0.1:8888/callback", store, transport=httpx.MockTransport(handler),
                    open_browser=lambda u: opened.append(u), wait_for_code=fake_wait, clock=lambda: 1000.0, port=8888)
    assert await a.access_token() == "AT"
    assert "grant_type=authorization_code" in posts[0] and "code=KOD" in posts[0] and "code_verifier=" in posts[0]
    assert store.load()["refresh_token"] == "RT2"


async def test_executor_missing_client_id():
    ex = SpotifyExecutor(None)
    r = await ex.run(Command("spotify", "merge"))
    assert not r.ok and "SPOTIFY_CLIENT_ID" in r.detail


async def test_executor_list_and_merge():
    class FakeClient:
        async def playlists(self):
            return [{"id": "A", "name": "Sabah", "items": {"total": 2}}, {"id": "B", "name": "Koşu", "tracks": {"total": 4}}]

        async def merge_playlists(self, name=None, shuffle=True):
            from kus_bakisi.spotify import MergeResult
            return MergeResult("NEW", name or "Karma", 2, 0, 6, 4)
    ex = SpotifyExecutor(lambda: FakeClient())
    r = await ex.run(Command("spotify", "list"))
    assert r.ok and "Sabah" in r.detail and "2 playlist" in r.detail
    r = await ex.run(Command("spotify", "merge"))
    assert r.ok and "4" in r.detail
    r = await ex.run(Command("spotify", "merge Yaz Listem"))
    assert r.ok and "Yaz Listem" in r.detail
    assert not (await ex.run(Command("spotify", "uç"))).ok


async def test_dispatcher_routes_spotify():
    class Rec:
        def __init__(self):
            self.calls = []

        async def run(self, c):
            self.calls.append(c)
            return StepResult(True)
    chrome, win, sp = Rec(), Rec(), Rec()
    d = Dispatcher(chrome, win, spotify=sp)
    await d.run(Command("spotify", "list"))
    assert sp.calls == [Command("spotify", "list")] and not chrome.calls


def test_router_spotify_phrases():
    assert route("Spotify'da tüm playlistlerimden karma playlist oluştur") == [Command("spotify", "merge")]
    assert route("tüm playlistlerimi birleştir") == [Command("spotify", "merge")]
    assert route("playlistlerimi incele") == [Command("spotify", "list")]
    assert route("spotify'a git, tüm playlistlerimi incele, karma playlist oluştur") == [
        Command("open", "https://open.spotify.com"), Command("spotify", "list"), Command("spotify", "merge")]


def test_safety_spotify():
    assert check(Command("spotify", "merge")).action == "confirm"
    assert check(Command("spotify", "list")).action == "allow"
    assert check(Command("spotify", "sil hepsi")).action == "deny"


async def test_429_long_retry_after_gives_up():
    def handler(req):
        return httpx.Response(429, headers={"Retry-After": "3600"})
    slept = []

    async def sleep(s):
        slept.append(s)
    c = SpotifyClient(FakeAuth(), transport=httpx.MockTransport(handler), sleep=sleep)
    with pytest.raises(SpotifyError, match="yoğun"):
        await c.playlists()
    assert slept == []


async def test_users_own_karma_playlist_stays_a_source():
    def handler(req):
        p = req.url.path
        if p == "/v1/me/playlists":
            return httpx.Response(200, json={"items": [
                {"id": "M", "name": "Karma Müzik", "description": ""},
                {"id": "O", "name": "Karma 01.01.2026", "description": ""},
                {"id": "Z", "name": "Eski", "description": "Kuş Bakışı ile oluşturuldu"}], "next": None})
        if p == "/v1/playlists/M/items":
            return httpx.Response(200, json={"items": [track(1)], "next": None})
        if p == "/v1/me/playlists" or req.method == "POST" and p == "/v1/me/playlists":
            return httpx.Response(201, json={"id": "NEW"})
        if req.method == "POST" and p == "/v1/playlists/NEW/items":
            return httpx.Response(201, json={})
        return httpx.Response(404)
    seen = []

    def h2(req):
        seen.append((req.method, req.url.path))
        if req.method == "POST" and req.url.path == "/v1/me/playlists":
            return httpx.Response(201, json={"id": "NEW"})
        return handler(req)
    c = SpotifyClient(FakeAuth(), transport=httpx.MockTransport(h2))
    res = await c.merge_playlists(shuffle=False)
    assert res.playlists_used == 1 and ("GET", "/v1/playlists/M/items") in seen
    assert ("GET", "/v1/playlists/O/items") not in seen and ("GET", "/v1/playlists/Z/items") not in seen


@pytest.mark.parametrize("answer", ["evet", "hayır", None])
async def test_spotify_spoken_acceptance_to_private_playlist(answer):
    from kus_bakisi.confirm import VoiceConfirm
    from kus_bakisi.pipeline import Pipeline

    transport, log = make_api()
    executor = SpotifyExecutor(lambda: SpotifyClient(FakeAuth(), transport=transport))
    p = Pipeline(route, None, Dispatcher(None, None, executor), None)
    voice = VoiceConfirm()
    assert voice.timeout == 15
    if answer is None:
        voice.timeout = .02
    task = asyncio.create_task(p.handle_text("Spotify'da tüm playlistlerimden karma playlist oluştur", voice))
    async with asyncio.timeout(1):
        while not voice.pending:
            await asyncio.sleep(0)
    assert log["calls"] == []
    if answer is not None:
        assert voice.feed(answer)
    r = await task
    if answer == "evet":
        assert r.status == "ok" and log["created"]["public"] is False and len(log["added"]) == 1
        assert "özel" in r.message and "4 şarkı" in r.message
    else:
        assert r.status == "declined" and log["calls"] == []
