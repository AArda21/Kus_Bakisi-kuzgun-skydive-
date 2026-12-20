"""Spotify aracı: PKCE girişi (istemci sırrı yok), playlist okuma ve karma playlist oluşturma.

Yalnızca güncel (Şubat 2026) uç noktalar kullanılır: GET /me/playlists, GET /playlists/{id}/items,
POST /me/playlists, POST /playlists/{id}/items.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import random
import re
import secrets
import time
import webbrowser
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

from .commands import Command
from .executors import StepResult

API = "https://api.spotify.com/v1"
AUTH_URL = "https://accounts.spotify.com/authorize"
TOKEN_URL = "https://accounts.spotify.com/api/token"
SCOPES = ("playlist-read-private playlist-read-collaborative playlist-modify-private "
          "user-modify-playback-state user-read-playback-state user-read-currently-playing")
MAX_TRACKS = 10000
PAGE = 50
BATCH = 100
MERGED_PREFIX = "Karma "
MERGED_DESC = "Kuş Bakışı ile oluşturuldu"
MAX_RETRY_WAIT = 30.0
_MERGED_NAME = re.compile(r"^Karma \d{2}\.\d{2}\.\d{4}$")


class SpotifyError(Exception):
    pass


class SpotifyAuthError(SpotifyError):
    pass


def make_pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)[:96]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    return verifier, challenge


def authorize_url(client_id: str, redirect_uri: str, challenge: str, state: str) -> str:
    q = urlencode({"client_id": client_id, "response_type": "code", "redirect_uri": redirect_uri,
                   "code_challenge_method": "S256", "code_challenge": challenge, "state": state, "scope": SCOPES})
    return f"{AUTH_URL}?{q}"


def parse_callback_request(raw: str, state: str) -> str:
    line = raw.split("\r\n", 1)[0].split()
    if len(line) < 2:
        raise SpotifyAuthError("geçersiz yönlendirme")
    q = parse_qs(urlsplit(line[1]).query)
    if "error" in q:
        raise SpotifyAuthError(f"Spotify izni verilmedi: {q['error'][0]}")
    if q.get("state", [None])[0] != state:
        raise SpotifyAuthError("state eşleşmedi")
    code = q.get("code", [None])[0]
    if not code:
        raise SpotifyAuthError("kod gelmedi")
    return code


async def wait_for_code(port: int, state: str, timeout: float = 120.0) -> str:
    """127.0.0.1 üzerinde /callback isteğini bekler; başka istekleri (favicon vb.) yok sayar."""
    fut: asyncio.Future[str] = asyncio.get_running_loop().create_future()

    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            raw = (await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 5)).decode("latin-1")
            path = raw.split(" ", 2)[1] if " " in raw else ""
            if not path.startswith("/callback"):
                writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n\r\n")
            else:
                try:
                    code, body = parse_callback_request(raw, state), "Kuş Bakışı: Spotify bağlandı, bu sekmeyi kapatabilirsin."
                    if not fut.done():
                        fut.set_result(code)
                except SpotifyAuthError as e:
                    body = f"Hata: {e}"
                    if not fut.done():
                        fut.set_exception(e)
                data = body.encode()
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: "
                             + str(len(data)).encode() + b"\r\n\r\n" + data)
            await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", port)
    try:
        return await asyncio.wait_for(fut, timeout)
    except asyncio.TimeoutError as e:
        raise SpotifyAuthError("giriş zaman aşımına uğradı") from e
    finally:
        server.close()


def default_token_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "share")
    return Path(base) / "KusBakisi" / "spotify.json"


class TokenStore:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else default_token_path()

    def load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(data), encoding="utf-8")
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass


class SpotifyAuth:
    def __init__(self, client_id: str, redirect_uri: str, store: TokenStore, transport=None, open_browser=None,
                 wait_for_code=wait_for_code, clock=time.time, port: int = 8888):
        self.client_id, self.redirect_uri, self.store = client_id, redirect_uri, store
        self._transport, self._open = transport, open_browser or webbrowser.open
        self._wait, self._clock, self.port = wait_for_code, clock, port

    def invalidate(self) -> None:
        data = self.store.load()
        if data:
            data["expires_at"] = 0
            self.store.save(data)

    async def _post(self, form: dict) -> dict:
        async with httpx.AsyncClient(transport=self._transport, timeout=15) as c:
            r = await c.post(TOKEN_URL, data=form)
        if r.status_code != 200:
            raise SpotifyAuthError(f"Spotify token hatası ({r.status_code})")
        return r.json()

    def _save(self, tok: dict, old: dict) -> str:
        data = {"refresh_token": tok.get("refresh_token") or old.get("refresh_token"),
                "access_token": tok["access_token"],
                "expires_at": self._clock() + float(tok.get("expires_in", 3600)) - 60}
        self.store.save(data)
        return data["access_token"]

    async def access_token(self) -> str:
        data = self.store.load()
        if data.get("access_token") and data.get("expires_at", 0) > self._clock():
            return data["access_token"]
        if data.get("refresh_token"):
            try:
                tok = await self._post({"grant_type": "refresh_token", "refresh_token": data["refresh_token"],
                                        "client_id": self.client_id})
                return self._save(tok, data)
            except SpotifyAuthError:
                pass  # süresi dolmuş/iptal edilmiş: yeniden giriş
        return await self._login()

    async def _login(self) -> str:
        verifier, challenge = make_pkce()
        state = secrets.token_urlsafe(16)
        self._open(authorize_url(self.client_id, self.redirect_uri, challenge, state))
        code = await self._wait(self.port, state)
        tok = await self._post({"grant_type": "authorization_code", "code": code, "redirect_uri": self.redirect_uri,
                                "client_id": self.client_id, "code_verifier": verifier})
        return self._save(tok, {})


def merge_uris(lists: list[list[str]], shuffle: bool = True, rng: random.Random | None = None) -> list[str]:
    seen: dict[str, None] = {}
    for lst in lists:
        for u in lst:
            seen.setdefault(u, None)
    out = list(seen)[:MAX_TRACKS]
    if shuffle:
        (rng or random).shuffle(out)
    return out


@dataclass(frozen=True)
class MergeResult:
    playlist_id: str
    name: str
    playlists_used: int
    playlists_skipped: int
    tracks_total: int
    tracks_unique: int


def _is_ours(p: dict) -> bool:
    """Daha önce Kuş Bakışı'nın açtığı karma playlist mi? (kullanıcının kendi 'Karma ...' listesi kaynak kalır)"""
    desc = p.get("description")
    if desc is not None and desc != "":
        return desc == MERGED_DESC
    return bool(_MERGED_NAME.match(str(p.get("name", ""))))


class SpotifyClient:
    def __init__(self, auth, transport=None, today=date.today, sleep=asyncio.sleep):
        self.auth, self._transport, self._today, self._sleep = auth, transport, today, sleep

    async def _request(self, method: str, path: str, params: dict | None = None, body: dict | None = None):
        url = path if path.startswith("http") else API + path
        refreshed = False
        for attempt in range(4):
            token = await self.auth.access_token()
            async with httpx.AsyncClient(transport=self._transport, timeout=20) as c:
                r = await c.request(method, url, params=params, json=body, headers={"Authorization": f"Bearer {token}"})
            if r.status_code == 401 and not refreshed:
                refreshed = True
                self.auth.invalidate()
                continue
            if r.status_code == 429 and attempt < 3:
                wait = float(r.headers.get("Retry-After", "1"))
                if wait > MAX_RETRY_WAIT:
                    raise SpotifyError("Spotify çok yoğun, sonra dene")
                await self._sleep(wait)
                continue
            return r
        return r

    async def _json(self, method, path, params=None, body=None, ok=(200, 201)):
        r = await self._request(method, path, params, body)
        if r.status_code not in ok:
            raise SpotifyError(f"Spotify hatası {r.status_code}: {method} {urlsplit(path).path}")
        return r.json()

    async def _pages(self, path: str, params: dict):
        nxt: str | None = path
        first = True
        while nxt:
            data = await self._json("GET", nxt, params if first else None)
            first = False
            for it in data.get("items", []):
                yield it
            nxt = data.get("next")

    async def _player(self, method: str, path: str, body: dict | None = None):
        r = await self._request(method, path, body=body)
        if r.status_code in (200, 202, 204):
            return r
        if r.status_code == 404:
            raise SpotifyError("Etkin Spotify cihazı yok; Spotify'ı bir cihazda aç ve bir şey çal")
        if r.status_code == 403:
            raise SpotifyError("Spotify çalma kontrolü reddedildi (Premium gerekir ya da izin eksik: "
                               "token dosyasını silip yeniden giriş yap)")
        raise SpotifyError(f"Spotify hatası {r.status_code}: {method} {urlsplit(path).path}")

    async def pause(self):
        await self._player("PUT", "/me/player/pause")

    async def resume(self):
        await self._player("PUT", "/me/player/play")

    async def next(self):
        await self._player("POST", "/me/player/next")

    async def previous(self):
        await self._player("POST", "/me/player/previous")

    async def now_playing(self) -> str:
        r = await self._player("GET", "/me/player/currently-playing")
        if r.status_code == 204 or not r.content:
            return "Şu an bir şey çalmıyor"
        item = r.json().get("item") or {}
        artists = ", ".join(a.get("name", "?") for a in item.get("artists", []))
        return f"Çalan: {item.get('name', '?')}" + (f" — {artists}" if artists else "")

    async def search_play(self, query: str) -> str:
        data = await self._json("GET", "/search", {"q": query, "type": "playlist,track", "limit": 5})
        for p in (data.get("playlists") or {}).get("items") or []:
            if p and p.get("uri"):
                await self._player("PUT", "/me/player/play", {"context_uri": p["uri"]})
                return f"'{query}' playlisti çalıyor"
        uris = [t["uri"] for t in (data.get("tracks") or {}).get("items") or [] if t and t.get("uri")]
        if not uris:
            return ""
        await self._player("PUT", "/me/player/play", {"uris": uris})
        return f"'{query}' için şarkılar çalıyor"

    async def playlists(self) -> list[dict]:
        return [p async for p in self._pages("/me/playlists", {"limit": PAGE}) if p]

    async def playlist_track_uris(self, pid: str) -> list[str] | None:
        """None: bu playlist okunamıyor (403/404)."""
        uris: list[str] = []
        try:
            async for entry in self._pages(f"/playlists/{pid}/items", {"limit": PAGE}):
                item = entry.get("item") or entry.get("track")
                uri = (item or {}).get("uri", "")
                if uri.startswith("spotify:track:"):
                    uris.append(uri)
        except SpotifyError as e:
            if " 403" in str(e) or " 404" in str(e):
                return None
            raise
        return uris

    async def create_playlist(self, name: str, description: str = "") -> str:
        data = await self._json("POST", "/me/playlists", body={"name": name, "public": False, "description": description})
        return data["id"]

    async def add_items(self, pid: str, uris: list[str]) -> None:
        for i in range(0, len(uris), BATCH):
            await self._json("POST", f"/playlists/{pid}/items", body={"uris": uris[i:i + BATCH]})

    async def merge_playlists(self, name: str | None = None, shuffle: bool = True) -> MergeResult:
        name = name or f"{MERGED_PREFIX}{self._today():%d.%m.%Y}"
        sources = [p for p in await self.playlists() if not _is_ours(p)]
        lists, skipped = [], 0
        for p in sources:
            uris = await self.playlist_track_uris(p["id"])
            if uris is None:
                skipped += 1
            else:
                lists.append(uris)
        merged = merge_uris(lists, shuffle)
        if not merged:
            raise SpotifyError("Okunabilen hiç şarkı bulunamadı" + (f" ({skipped} playlist erişilemedi)" if skipped else ""))
        pid = await self.create_playlist(name, MERGED_DESC)
        await self.add_items(pid, merged)
        return MergeResult(pid, name, len(lists), skipped, sum(len(x) for x in lists), len(merged))


class SpotifyExecutor:
    def __init__(self, client_factory):
        self._factory, self._client = client_factory, None

    async def run(self, cmd: Command) -> StepResult:
        if self._factory is None:
            return StepResult(False, "Spotify için .env dosyasına SPOTIFY_CLIENT_ID yazılmalı")
        if self._client is None:
            self._client = self._factory()
        verb, _, rest = cmd.arg.partition(" ")
        try:
            if verb == "list":
                pls = await self._client.playlists()
                names = ", ".join(str(p.get("name", "?")) for p in pls[:40])
                text = f"{len(pls)} playlist: {names}"
                return StepResult(True, text, observation=text)
            if verb in {"pause", "next", "prev", "play"} and not rest.strip():
                c = self._client
                await {"pause": c.pause, "next": c.next, "prev": c.previous, "play": c.resume}[verb]()
                return StepResult(True)
            if verb == "now":
                text = await self._client.now_playing()
                return StepResult(True, text, observation=text)
            if verb == "play":
                text = await self._client.search_play(rest.strip())
                return StepResult(bool(text), text or "Spotify'da sonuç bulunamadı")
            if verb == "merge":
                r = await self._client.merge_playlists(rest.strip() or None)
                skip = f", {r.playlists_skipped} playlist erişilemedi" if r.playlists_skipped else ""
                return StepResult(True, f"'{r.name}' özel playlist oluşturuldu: {r.tracks_unique} şarkı, "
                                        f"{r.playlists_used} playlistten{skip}")
        except SpotifyError as e:
            return StepResult(False, str(e))
        except httpx.HTTPError as e:
            return StepResult(False, f"Spotify'a ulaşılamadı: {e.__class__.__name__}")
        return StepResult(False, f"bilinmeyen spotify komutu: {cmd.arg}")
