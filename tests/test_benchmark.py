import pytest

from kus_bakisi import benchmark as bench
from kus_bakisi.commands import Command
from kus_bakisi.executors import StepResult


def test_median_and_nearest_rank_p95():
    assert bench.stats(range(1, 31)) == (15.5, 29)
    with pytest.raises(ValueError):
        bench.stats([])


class FakeBrowser:
    def __init__(self):
        self.connects = 0
        self.log = []

    async def connect(self):
        self.connects += 1

    async def run(self, cmd):
        self.log.append(cmd)
        return StepResult(True)

    async def visible(self):
        self.log.append("visible")

    async def cleanup(self):
        self.log.append("close")


async def test_one_cold_then_thirty_warm_and_no_model():
    browser = FakeBrowser()
    ticks = iter(range(500))
    rows = await bench.measure(browser, clock=lambda: next(ticks))
    assert len(rows) == 31 and browser.connects == 1
    assert rows[0].cold and not any(r.cold for r in rows[1:])
    assert rows[0].speech_ms is None and rows[0].total_ms == 2000
    assert rows[1].connection_ms == 0 and rows[1].total_ms == 1000
    assert browser.log == [Command("open", "https://www.google.com"), "visible", "close"] * 31
    out = bench.summary(rows)
    assert "30" in out and "p95" in out and "medyan" in out


async def test_voice_measurement_includes_speech_and_connection():
    async def speech():
        return "Google'a git", 1.

    ticks = iter([1.25, 1.75, 2.5])
    row, = await bench.measure(FakeBrowser(), speech=speech, warm=0, clock=lambda: next(ticks))
    assert row.speech_ms == 250 and row.connection_ms == 500 and row.page_ms == 750
    assert row.total_ms == 1500


async def test_no_actions_for_misrecognition_or_stop():
    browser = FakeBrowser()

    async def speech():
        return "sil düğmesine bas", 0.

    with pytest.raises(ValueError):
        await bench.measure(browser, speech=speech)
    assert not browser.log and not browser.connects


async def test_missing_target_is_not_an_invented_measurement():
    browser = FakeBrowser()

    async def fail():
        raise TimeoutError

    browser.visible = fail
    with pytest.raises(TimeoutError):
        await bench.measure(browser)
    assert browser.log[-1] == "close"


async def test_own_tab_only_and_waits_for_google_input():
    class Page:
        def __init__(self):
            self.closed = False

        def locator(self, selector):
            assert "name=q" in selector
            return self

        @property
        def first(self):
            return self

        async def wait_for(self, state, timeout):
            assert state == "visible"
            self.waited = True

        async def close(self):
            self.closed = True

    class Chrome(FakeBrowser):
        async def new_page(self):
            self.temp = Page()
            return self.temp

    chrome = Chrome()
    chrome._ctx = chrome
    chrome._cur = user_page = Page()
    b = bench.Browser(chrome)
    await bench.measure(b, warm=0)
    assert chrome._cur is user_page and not user_page.closed
    assert chrome.temp.closed and chrome.temp.waited
