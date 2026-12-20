"""Chrome yürütücüsü: CDP üzerinden açık Chrome'u kontrol eder."""
from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import Awaitable, Callable, Literal
from urllib.parse import quote, urlsplit

from ..commands import Command
from ..config import Settings
from ..state import TabInfo
from ..safety import Decision, check, is_risky_name
from . import StepResult

VIDEO_SELECTOR = "ytd-video-renderer a#video-title"
RESULT_SELECTOR = "#search a:has(h3)"
BLANK_URLS = ("about:blank", "chrome://newtab/", "chrome://new-tab-page/")
SCROLL_PX = 600
MEDIA_JS = """([action, value]) => { /*media*/
  const vids = [...document.querySelectorAll('video')].filter(v => v.readyState > 0 || !v.paused);
  if (!vids.length) return 'yok';
  const area = v => { const r = v.getBoundingClientRect(); return r.width * r.height; };
  const v = vids.find(x => !x.paused) || vids.sort((a, b) => area(b) - area(a))[0];
  if (action === 'play') v.play();
  else if (action === 'pause') v.pause();
  else if (action === 'toggle') { v.paused ? v.play() : v.pause(); }
  else if (action === 'mute') v.muted = true;
  else if (action === 'unmute') { v.muted = false; if (v.volume === 0) v.volume = 0.5; }
  else if (action === 'seek') v.currentTime = Math.max(0, v.currentTime + value);
  else if (action === 'speed') v.playbackRate = value;
  return 'ok';
}"""
SELECTION_JS = "(window.getSelection() || '').toString().slice(0, 3000)"
SOCIAL_LABELS = {
    "like": r"^(?:bunu |bu videoyu )?beğen(?!me)\b|^like(?: this video| video)?\b",
    "follow": r"^takip et\b|^follow\b|^abone ol\b|^subscribe\b",
    "save": r"^kaydet\b|^save\b|^favorilere ekle\b|^add to favorites\b",
}
YT_SKIP_SEL = ".ytp-skip-ad-button, .ytp-ad-skip-button, .ytp-ad-skip-button-modern"
YT_KEYS = {"captions": "c", "theater": "t", "mini": "i"}
AI_URLS = {"claude": "https://claude.ai/new", "chatgpt": "https://chatgpt.com"}
AI_BOX = 'div[contenteditable="true"], textarea'
REPLY_JS = """/*reply*/(who) => {
  const sel = who === 'chatgpt' ? '[data-message-author-role="assistant"]'
    : '.font-claude-message, .font-claude-response, [data-testid="assistant-message"]';
  const els = document.querySelectorAll(sel);
  const text = els.length ? els[els.length - 1].innerText : '';
  const busy = !!document.querySelector('button[data-testid="stop-button"], button[aria-label*="Stop" i], button[aria-label*="Durdur" i], [data-is-streaming="true"]');
  return {text: text.slice(0, 6000), busy};
}"""
PAGE_TEXT_JS = "(document.body.innerText || '').slice(0, 6000)"
SCROLL_TOP_JS = "window.scrollTo({top: 0})"
SCROLL_BOTTOM_JS = "window.scrollTo({top: document.documentElement.scrollHeight})"
# Sonraki/önceki video tuşları: (ana makine, yol önekı) -> (sonraki, önceki). Yalnızca bilinen siteler.
NEXT_PREV_KEYS = (
    ("youtube.com", "/shorts", "ArrowDown", "ArrowUp"),
    ("youtube.com", "/watch", "Shift+N", "Shift+P"),
    ("tiktok.com", "", "ArrowDown", "ArrowUp"),
)
MIN_AUTO_VERSION = 144
READ_TEXT_CHARS = 3000
READ_ITEMS = 40
WRITE_TYPES = {"text", "search", "email", "url", "tel", "textarea"}
FOCUS_JS = """original => {
  const el = document.activeElement;
  if (original && original !== el) return 'unknown';
  if (!el || !el.matches('input,textarea,[contenteditable=true]')) return 'unknown';
  const labels = [el.type, el.autocomplete, el.name, el.id, el.placeholder, el.getAttribute('aria-label')].join(' ');
  if (/password|passcode|parola|şifre|sifre|cc-number|cc-csc|cardnumber|tckn|one-time-code/i.test(labels)) return 'password';
  return el.isContentEditable ? 'text' : el.type;
}"""
TARGET_JS = """node => {
  const e = node.closest('button, a, [role=button], input') || node;
  const r = e.getBoundingClientRect();
  const label = [e.innerText, e.getAttribute('aria-label'), e.title].filter(Boolean).join(' ');
  return [label.slice(0, 250), e.href || '', e.hasAttribute('download') || e.type === 'submit',
          Math.round(r.left), Math.round(r.top)];
}"""
READ_JS = """() => {
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const items = [];
  for (const e of document.querySelectorAll('a,button,input,textarea,select,[role=button],[role=link]')) {
    if (!vis(e) || e.type === "password") continue;
    const t = (e.innerText || e.placeholder || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 80);
    if (t) items.push(e.tagName.toLowerCase() + (e.type ? ':' + e.type : '') + ' | ' + t);
    if (items.length >= 40) break;
  }
  return {title: document.title, url: location.href,
          text: (document.body ? document.body.innerText : '').replace(/\\s+/g, ' ').slice(0, 3000), items};
}"""


def format_observation(data: dict) -> str:
    items = "\n".join(f"- {i}" for i in (data.get("items") or [])[:READ_ITEMS])
    return (f"Sayfa: {data.get('title', '')} | {data.get('url', '')}\n"
            f"Metin: {str(data.get('text', ''))[:READ_TEXT_CHARS]}\nÖğeler:\n{items}")


def chrome_version() -> int | None:
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon") as k:
            value, _ = winreg.QueryValueEx(k, "version")
        return int(str(value).split(".")[0])
    except Exception:
        return None


def default_active_port_path() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Chrome" / "User Data" / "DevToolsActivePort"


def read_devtools_active_port(path: Path) -> str | None:
    try:
        lines = Path(path).read_text().split()
        return f"ws://127.0.0.1:{int(lines[0])}{lines[1]}"
    except (OSError, ValueError, IndexError):
        return None


def _is_dead(e: Exception) -> bool:
    msg = str(e).lower()
    return (isinstance(e, ConnectionError) or "targetclosed" in type(e).__name__.lower()
            or any(w in msg for w in ("closed", "disconnected", "connection")))


class ChromeExecutor:
    def __init__(self, settings: Settings, attach: Callable[[str], Awaitable] | None = None,
                 launch: Callable[[], Awaitable] | None = None,
                 version_fn: Callable[[], int | None] = chrome_version,
                 activeport_fn: Callable[[], str | None] | None = None):
        self.settings = settings
        self._attach = attach or self._default_attach
        self._launch = launch or self._default_launch
        self._version_fn = version_fn
        self._activeport_fn = activeport_fn or (lambda: read_devtools_active_port(default_active_port_path()))
        self.mode: Literal["auto", "port", "separate"] | None = None
        self._ctx = None
        self._cur = None
        self._pw = None
        self._approved = None

    # --- bağlantı ---
    async def _default_attach(self, endpoint: str):
        from playwright.async_api import async_playwright
        if self._pw is None:
            self._pw = await async_playwright().start()
        browser = await self._pw.chromium.connect_over_cdp(endpoint)
        ctx = browser.contexts[0] if browser.contexts else await browser.new_context()
        ctx.set_default_timeout(6000)
        return ctx

    async def _default_launch(self) -> None:
        candidates = [Path(p) / "Google/Chrome/Application/chrome.exe" for p in
                      (os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", ""),
                       os.environ.get("LOCALAPPDATA", ""))]
        exe = next((c for c in candidates if c.exists()), None)
        if exe is None:
            raise ConnectionError("Chrome bulunamadı")
        profile = Path(os.environ.get("LOCALAPPDATA", ".")) / "KusBakisi" / "profile"
        subprocess.Popen([str(exe), f"--remote-debugging-port={self.settings.chrome_port}",
                          f"--user-data-dir={profile}"])
        import httpx
        for _ in range(40):
            try:
                async with httpx.AsyncClient(timeout=1.0) as c:
                    if (await c.get(f"http://127.0.0.1:{self.settings.chrome_port}/json/version")).status_code == 200:
                        return
            except httpx.HTTPError:
                await asyncio.sleep(0.25)
        raise ConnectionError("Chrome uzaktan hata ayıklama portu açılmadı")

    def _adopt(self, ctx, mode) -> None:
        self._ctx, self.mode = ctx, mode
        self._cur = ctx.pages[-1] if ctx.pages else None

    async def connect(self) -> None:
        port_ep = f"http://127.0.0.1:{self.settings.chrome_port}"
        ver = self._version_fn()
        if ver and ver >= MIN_AUTO_VERSION:
            ws = self._activeport_fn()
            if ws:
                try:
                    self._adopt(await self._attach(ws), "auto")
                    return
                except Exception:
                    pass
        try:
            self._adopt(await self._attach(port_ep), "port")
            return
        except Exception:
            pass
        await self._launch()
        self._adopt(await self._attach(port_ep), "separate")

    async def disconnect(self) -> None:
        """CDP istemcisini bırak. Kullanıcının tarayıcısını veya sekmelerini kapatma."""
        pw, self._pw = self._pw, None
        self._ctx = self._cur = self.mode = None
        if pw is not None:
            await pw.stop()

    # --- komutlar ---
    async def _page(self):
        pages = self._ctx.pages
        if self._cur in pages:
            return self._cur
        self._cur = pages[-1] if pages else await self._ctx.new_page()
        return self._cur

    async def ai_open(self, who: str):
        page = await self._ctx.new_page()
        await page.goto(AI_URLS[who], wait_until="domcontentloaded")
        try:
            await page.wait_for_selector(AI_BOX, state="visible", timeout=20000)
        except Exception as e:  # noqa: BLE001
            raise RuntimeError(f"{who} yazı kutusu bulunamadı (oturum açık olmayabilir)") from e
        return page

    async def ai_send(self, page, text: str) -> None:
        await page.click(AI_BOX)
        await page.keyboard.insert_text(text)
        await page.keyboard.press("Enter")

    async def ai_read(self, page, who: str, timeout: float = 150.0) -> str:
        """Yanıt bitene (meşgul değil, metin iki ölçüm aynı) kadar bekler; süre dolarsa elindekini döndürür."""
        waited, last, text = 0.0, None, ""
        while waited <= timeout:
            await self._sleep(2)
            waited += 2
            data = await page.evaluate(REPLY_JS, who)
            text = str((data or {}).get("text", "")).strip()
            busy = bool((data or {}).get("busy"))
            if text and not busy and text == last:
                return text
            last = text
        return text

    async def _locate(self, page, cmd):
        if cmd.verb == "click":
            loc = page.get_by_text(cmd.arg, exact=False)
            for i in range(await loc.count()):
                element = loc.nth(i)
                if await element.is_visible():
                    return element
            return None
        video = urlsplit(page.url).hostname in {"youtube.com", "www.youtube.com"}
        loc = page.locator(VIDEO_SELECTOR if video else RESULT_SELECTOR)
        n = int(cmd.arg)
        if n <= 0:
            return None
        if await loc.count() < n and video:
            await loc.nth(n - 1).wait_for(state="visible")
        return loc.nth(n - 1) if await loc.count() >= n else None

    async def _target(self, page, element):
        label, href, submit, x, y = await element.evaluate(TARGET_JS)
        return (page, page.url, label, href, submit, x, y)

    async def preflight(self, cmd):
        if cmd.verb not in {"click", "click_nth", "type"}:
            return Decision("allow")
        if self._ctx is None:
            await self.connect()
        page = await self._page()
        if cmd.verb == "type":
            if await page.evaluate(FOCUS_JS) not in WRITE_TYPES:
                return Decision("deny", "parola veya doğrulanamayan alan")
            return Decision("allow")
        element = await self._locate(page, cmd)
        if element is None:
            self._approved = None
            return Decision("deny", "hedef bulunamadı")
        target = await self._target(page, element)
        self._approved = (cmd, target)
        _, _, label, href, submit, _, _ = target
        if href:
            link = check(Command("open", href))
            if link.action != "allow":
                return Decision(link.action, link.reason, target)
        if submit or is_risky_name(label):
            return Decision("confirm", "gönderme veya değişiklik yapabilen öğe seçildi", target)
        return Decision("allow", target=target)

    async def run(self, cmd: Command) -> StepResult:
        decision = check(cmd)
        if decision.action == "deny":
            return StepResult(False, decision.reason, retryable=False)
        try:
            if self._ctx is None:
                await self.connect()
            return await self._dispatch(cmd)
        except Exception as e:
            if cmd.verb in {"click", "click_nth", "type"}:
                return StepResult(False, "işlem sonucu belirsiz", retryable=False)
            if cmd.verb not in {"read", "search", "scroll"} or not _is_dead(e):
                return StepResult(False, str(e)[:200])
        try:
            await self.connect()
            return await self._dispatch(cmd)
        except Exception:
            return StepResult(False, "Chrome'a bağlanılamadı")

    async def _dispatch(self, cmd: Command) -> StepResult:
        v, arg = cmd.verb, cmd.arg
        if v == "open":
            if "://" not in arg:
                arg = "https://" + arg
            page = await self._page()
            destination = urlsplit(arg)
            same_video_search = (destination.hostname == urlsplit(page.url).hostname == "www.youtube.com"
                                 and destination.path == "/results")
            if page.url not in BLANK_URLS and not same_video_search:
                page = self._cur = await self._ctx.new_page()
            await page.goto(arg, wait_until="domcontentloaded")
        elif v == "search":
            await (await self._page()).goto(f"https://www.google.com/search?q={quote(arg)}")
        elif v == "read":
            data = await (await self._page()).evaluate(READ_JS)
            return StepResult(True, "", observation=format_observation(data if isinstance(data, dict) else {}))
        elif v in {"click", "click_nth"}:
            page = await self._page()
            approved, self._approved = self._approved, None
            element = await self._locate(page, cmd)
            if element is None:
                return StepResult(False, f"'{arg}' bulunamadı")
            if approved and (cmd, await self._target(page, element)) != approved:
                return StepResult(False, "hedef değişti", retryable=False)
            await element.click()
        elif v == "type":
            page = await self._page()
            # İlk karakterden sonra form başka bir alana odaklanabilir.
            original = await page.evaluate_handle("document.activeElement")
            try:
                for char in arg:
                    if await original.evaluate(FOCUS_JS) not in WRITE_TYPES:
                        return StepResult(False, "odak değişti veya parola alanı", retryable=False)
                    await page.keyboard.type(char)
            finally:
                await original.dispose()
        elif v == "scroll":
            await (await self._page()).mouse.wheel(0, SCROLL_PX if arg != "up" else -SCROLL_PX)
        elif v == "media":
            page = await self._page()
            action, _, value = arg.partition(" ")
            if action in ("next", "prev"):
                u = urlsplit(page.url)
                host = (u.hostname or "").removeprefix("www.").removeprefix("m.")
                for h, prefix, nxt, prv in NEXT_PREV_KEYS:
                    if (host == h or host.endswith("." + h)) and u.path.startswith(prefix):
                        await page.keyboard.press(nxt if action == "next" else prv)
                        return StepResult(True)
                return StepResult(False, "bu sitede sonraki/önceki video tuşu bilinmiyor")
            if action == "fullscreen":
                await page.keyboard.press("f")
                return StepResult(True)
            res = await page.evaluate(MEDIA_JS, [action, float(value) if value else None])
            if res == "yok":
                return StepResult(False, "sayfada oynatılan video bulunamadı")
        elif v == "selection":
            text = str(await (await self._page()).evaluate(SELECTION_JS) or "").strip()
            if not text:
                return StepResult(False, "seçili metin yok")
            return StepResult(True, "", observation=f"Seçili metin: {text}")
        elif v == "social":
            import re as _re
            page = await self._page()
            loc = page.get_by_role("button", name=_re.compile(SOCIAL_LABELS[arg], _re.I))
            for i in range(min(await loc.count(), 5)):
                el = loc.nth(i)
                if await el.is_visible():
                    await el.click()
                    return StepResult(True)
            return StepResult(False, "düğme bulunamadı (site yapısı değişmiş olabilir)", retryable=False)
        elif v == "nav":
            page = await self._page()
            if arg == "back":
                await page.go_back()
            elif arg == "forward":
                await page.go_forward()
            elif arg == "reload":
                await page.reload()
            else:
                await page.evaluate(SCROLL_TOP_JS if arg == "top" else SCROLL_BOTTOM_JS)
        elif v == "yt_shorts":
            page = await self._page()
            await page.goto(f"https://www.youtube.com/results?search_query={quote(arg + ' #shorts')}", wait_until="domcontentloaded")
            try:
                await page.wait_for_selector('a[href^="/shorts/"]', state="visible", timeout=10000)
            except Exception:  # noqa: BLE001
                return StepResult(False, "Short bulunamadı", retryable=False)
            loc = page.locator('a[href^="/shorts/"]')
            for i in range(min(await loc.count(), 5)):
                if await loc.nth(i).is_visible():
                    await loc.nth(i).click()
                    return StepResult(True)
            return StepResult(False, "Short bulunamadı", retryable=False)
        elif v == "swipe":
            n, sec = (int(x) for x in arg.split())
            page = await self._page()
            u = urlsplit(page.url)
            host = (u.hostname or "").removeprefix("www.").removeprefix("m.")
            key = next((nxt for h, prefix, nxt, _ in NEXT_PREV_KEYS
                        if (host == h or host.endswith("." + h)) and u.path.startswith(prefix) and prefix != "/watch"), None)
            if key is None:
                return StepResult(False, "bu sayfada video kaydırma tuşu bilinmiyor", retryable=False)
            for _ in range(n):
                await page.keyboard.press(key)
                await self._sleep(float(sec))
        elif v == "yt":
            page = await self._page()
            host = (urlsplit(page.url).hostname or "").removeprefix("www.").removeprefix("m.")
            if host != "youtube.com":
                return StepResult(False, "YouTube sayfasında değilsin", retryable=False)
            if arg in YT_KEYS:
                await page.keyboard.press(YT_KEYS[arg])
            elif arg == "skip_ad":
                loc = page.locator(YT_SKIP_SEL)
                for i in range(min(await loc.count(), 3)):
                    if await loc.nth(i).is_visible():
                        await loc.nth(i).click()
                        return StepResult(True)
                return StepResult(False, "geçilecek reklam yok", retryable=False)
            elif arg == "comments":
                await page.evaluate("document.querySelector('#comments')?.scrollIntoView()")
            elif arg == "channel":
                loc = page.locator("ytd-video-owner-renderer a, #owner a")
                if await loc.count() and await loc.nth(0).is_visible():
                    await loc.nth(0).click()
                else:
                    return StepResult(False, "kanal bağlantısı bulunamadı", retryable=False)
        elif v == "ask":
            from .. import safety as _s
            who, _, text = arg.partition(" ")
            text = text.strip()
            src = await self._page()
            if text == "@secili":
                text = str(await src.evaluate(SELECTION_JS) or "").strip()
                if not text:
                    return StepResult(False, "seçili metin yok", retryable=False)
            elif text == "@sayfa":
                body = str(await src.evaluate(PAGE_TEXT_JS) or "").strip()
                if not body:
                    return StepResult(False, "sayfada okunacak metin yok", retryable=False)
                text = "Bu sayfanın içeriğini Türkçe, kısaca özetle:\n\n" + body
            reason = _s.secret_reason(text)
            if reason:
                return StepResult(False, f"gönderilmez: {reason}", retryable=False)
            page = self._cur = await self._ctx.new_page()
            await page.goto(AI_URLS[who], wait_until="domcontentloaded")
            try:
                await page.wait_for_selector(AI_BOX, state="visible", timeout=15000)
            except Exception:  # noqa: BLE001
                return StepResult(False, "yazı kutusu bulunamadı (oturum açık olmayabilir)", retryable=False)
            await page.click(AI_BOX)
            await page.keyboard.insert_text(text)
            await page.keyboard.press("Enter")
        elif v == "tab":
            pages = list(self._ctx.pages)
            if arg == "new":
                page = self._cur = await self._ctx.new_page()
                await page.bring_to_front()
                return StepResult(True)
            i = pages.index(self._cur) if self._cur in pages else 0
            if arg == "next":
                target = pages[(i + 1) % len(pages)]
            elif arg == "prev":
                target = pages[(i - 1) % len(pages)]
            else:
                if int(arg) > len(pages):
                    return StepResult(False, f"{arg}. sekme yok ({len(pages)} sekme var)", retryable=False)
                target = pages[int(arg) - 1]
            await target.bring_to_front()
            self._cur = target
            return StepResult(True)
        elif v == "zoom":
            page = await self._page()
            pct = {"in": None, "out": None, "reset": 100}.get(arg, None if not arg.isdigit() else int(arg))
            await page.evaluate("""(a) => { const z = parseFloat(document.body.style.zoom || '1');
              const n = a[1] !== null ? a[1] / 100 : (a[0] === 'in' ? Math.min(3, z + 0.25) : Math.max(0.5, z - 0.25));
              document.body.style.zoom = String(n); }""", [arg, pct])
            return StepResult(True)
        elif v == "switch_tab":
            needle = arg.casefold()
            for p in self._ctx.pages:
                if needle in f"{await p.title()} {p.url}".casefold():
                    await p.bring_to_front()
                    self._cur = p
                    return StepResult(True)
            return StepResult(False, f"'{arg}' sekmesi bulunamadı")
        elif v == "close_tab":
            await (await self._page()).close()
            self._cur = None
        else:
            return StepResult(False, f"Chrome bu komutu yapamaz: {v}")
        return StepResult(True)

    async def tabs(self) -> list[TabInfo]:
        if self._ctx is None:
            return []
        return [TabInfo(await p.title(), p.url, p is self._cur) for p in self._ctx.pages]


async def _demo() -> None:
    from ..config import load_settings
    ex = ChromeExecutor(load_settings())
    await ex.connect()
    print("mode =", ex.mode)
    for c in (Command("open", "https://www.google.com"), Command("search", "kedi"), Command("click_nth", "1")):
        print(c, await ex.run(c))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        asyncio.run(_demo())
