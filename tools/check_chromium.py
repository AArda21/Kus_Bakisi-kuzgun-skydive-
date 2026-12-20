"""Yerel sayfa doğrulaması. Bir Chromium ikilisi gerekir. Web isteklerini sahte yanıtlarla karşılar."""
import argparse
import asyncio

from playwright.async_api import async_playwright

from kus_bakisi.commands import Command
from kus_bakisi.config import Settings
from kus_bakisi.executors import Dispatcher
from kus_bakisi.executors.chrome import ChromeExecutor
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.router import route


async def respond(request):
    body = """<textarea name="q">Merhaba</textarea><input type=password value="HIDDEN">
              <button id=b onclick="window.sent=true">Gönder</button>"""
    if "youtube" in request.request.url:
        body = "".join(
            f'<ytd-video-renderer><a id="video-title" href="/watch?v={i}">Video {i}</a></ytd-video-renderer>'
            for i in (1, 2)
        )
    await request.fulfill(status=200, content_type="text/html; charset=utf-8", body=body)


async def verify(browser):
    ctx = await browser.new_context(service_workers="block")
    await ctx.route("**/*", respond)
    chrome = ChromeExecutor(Settings())
    page = await ctx.new_page()
    chrome._adopt(ctx, "port")
    pipeline = Pipeline(route, None, Dispatcher(chrome, None), None)
    confirmations = []

    async def decline(reason):
        confirmations.append(reason)
        return False

    report = await pipeline.handle_text("Google'a git", decline)
    assert report.status == "ok" and await page.locator("[name=q]").is_visible()
    print("Yerel arama sayfası açıldı.")
    read = await chrome.run(Command("read"))
    assert read.ok and "HIDDEN" not in read.observation and "Gönder" in read.observation
    await page.locator("input").focus()
    assert (await chrome.preflight(Command("type", "test"))).action == "deny"
    assert not (await chrome.run(Command("type", "test"))).ok
    assert await page.locator("input").input_value() == "HIDDEN"
    await page.locator("textarea").focus()
    assert (await chrome.run(Command("type", "çğıöşü"))).ok
    assert "çğıöşü" in await page.locator("textarea").input_value()
    await page.locator("textarea").evaluate(
        """e => e.addEventListener('input', () => document.querySelector('input').focus(), {once: true})"""
    )
    changed = await chrome.run(Command("type", "abc"))
    assert not changed.ok and not changed.retryable
    assert await page.locator("input").input_value() == "HIDDEN"
    print("Türkçe metin yazıldı. Odak değişince kalan karakterler parola alanına gitmedi.")
    pipeline.router = lambda _: [Command("click", "Gönder")]
    result = await pipeline.handle_text("gönder", decline)
    assert result.status == "declined" and confirmations and not await page.evaluate("window.sent")
    print("Onay reddedildiğinde gönderilmedi.")
    pipeline.router = route
    result = await pipeline.handle_text("YouTube'a gir, lofi müzik ara, ikinci sonucu aç", decline)
    assert result.status == "ok" and chrome._cur.url.endswith("watch?v=2")
    print("Yerel video listesindeki ikinci bağlantı açıldı.")


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", help="Kurulu Chromium ikilisinin yolu")
    args = parser.parse_args()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=args.executable, headless=True)
        try:
            await verify(browser)
        finally:
            await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
