import asyncio
import pytest
from kus_bakisi.commands import Command
from kus_bakisi.executors import StepResult
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.providers import AllProvidersFailed
from kus_bakisi.router import route
from kus_bakisi.state import ScreenState


class FakeWatcher:
    def snapshot(self):
        return ScreenState([], [])


class FakePlanner:
    def __init__(self, scripts=(), log=None, exc=None):
        self.scripts, self.calls, self.failures, self.log, self.exc = list(scripts), 0, [], log, exc

    async def plan(self, text, state, failure=None, history=None):
        self.calls += 1
        self.failures.append(failure)
        self.histories = getattr(self, "histories", []) + [list(history or [])]
        if self.exc:
            raise self.exc
        script = self.scripts[min(self.calls - 1, len(self.scripts) - 1)]
        for c in script:
            if self.log is not None:
                self.log.append(f"yield {c.verb}")
            yield c


class FakeDispatcher:
    def __init__(self, log=None, fail=(), delay=0.0, on_run=None):
        self.ran, self.log, self.fail, self.delay, self.on_run = [], log, set(fail), delay, on_run

    async def run(self, cmd):
        if self.delay:
            await asyncio.sleep(self.delay)
        self.ran.append(cmd)
        if self.log is not None:
            self.log.append(f"run {cmd.verb}")
        if self.on_run:
            self.on_run()
        return StepResult(cmd.verb not in self.fail, "hata" if cmd.verb in self.fail else "",
                          observation="SAYFA_METNI" if cmd.verb == "read" else "")


async def yes(reason):
    return True


async def no(reason):
    return False


def mk(planner=None, disp=None, events=None):
    planner = planner or FakePlanner([[Command("done")]])
    disp = disp or FakeDispatcher()
    return Pipeline(route, planner, disp, FakeWatcher(), on_event=(lambda s, t: events.append((s, t))) if events is not None else None), planner, disp


async def test_simple_sentence_never_calls_model():
    p, planner, disp = mk()
    r = await p.handle_text("Google'a git", yes)
    assert planner.calls == 0 and r.source == "router" and disp.ran == [Command("open", "https://www.google.com")]


async def test_first_command_runs_before_plan_finishes():
    log = []
    planner = FakePlanner([[Command("open", "https://a.com"), Command("search", "x")]], log)
    p, _, _ = mk(planner, FakeDispatcher(log))
    await p.handle_text("karmaşık bir iş yap lütfen", yes)
    assert log == ["yield open", "run open", "yield search", "run search"]


@pytest.mark.parametrize("t", ["", "hmm", "ııı", "ee"])
async def test_noise_does_nothing(t):
    p, planner, disp = mk()
    r = await p.handle_text(t, yes)
    assert r.source == "none" and r.steps == [] and planner.calls == 0 and disp.ran == []


async def test_risky_click_asks_confirmation_and_declined_stops():
    planner = FakePlanner([[Command("click", "Satın al"), Command("open", "https://a.com")]])
    asked = []

    async def confirm(reason):
        asked.append(reason)
        return False
    p, _, disp = mk(planner)
    r = await p.handle_text("şu ürünü bana al lütfen", confirm)
    assert len(asked) == 1 and disp.ran == [] and r.stopped is False and "onay" in r.message.lower()


async def test_risky_click_confirmed_runs():
    p, _, disp = mk(FakePlanner([[Command("click", "Satın al")]]))
    await p.handle_text("şu ürünü bana al lütfen", yes)
    assert disp.ran == [Command("click", "Satın al")]


async def test_deny_skips_step_and_continues():
    planner = FakePlanner([[Command("type", "parola 123"), Command("open", "https://a.com")]])
    p, _, disp = mk(planner)
    r = await p.handle_text("bir şeyler yap lütfen", yes)
    assert disp.ran == [Command("open", "https://a.com")] and "parola" in r.message


async def test_stop_between_steps():
    holder = {}
    planner = FakePlanner([[Command("open", "u1"), Command("open", "u2"), Command("open", "u3")]])
    disp = FakeDispatcher(on_run=lambda: holder["p"].stop())
    p, _, _ = mk(planner, disp)
    holder["p"] = p
    r = await p.handle_text("üç adımlık iş yap lütfen", yes)
    assert len(disp.ran) == 1 and r.stopped is True


async def test_dur_spoken_while_running():
    planner = FakePlanner([[Command("open", f"u{i}") for i in range(5)]])
    p, _, disp = mk(planner, FakeDispatcher(delay=0.05))
    task = asyncio.create_task(p.handle_text("beş adımlık iş yap lütfen", yes))
    await asyncio.sleep(0.07)
    stop_report = await p.handle_text("Dur!", yes)
    r = await task
    assert stop_report.stopped and r.stopped and 1 <= len(disp.ran) < 5


async def test_wait_is_interrupted_by_stop():
    planner = FakePlanner([[Command("wait", "5"), Command("open", "u")]])
    p, _, disp = mk(planner)
    task = asyncio.create_task(p.handle_text("bekle ve aç lütfen", yes))
    await asyncio.sleep(0.05)
    p.stop()
    r = await asyncio.wait_for(task, 1.0)
    assert r.stopped and disp.ran == []


async def test_all_providers_failed_is_survivable():
    p, planner, disp = mk(FakePlanner(exc=AllProvidersFailed("x")))
    r = await p.handle_text("karmaşık bir iş yap lütfen", yes)
    assert "Model şu an yok" in r.message and r.steps == []
    r2 = await p.handle_text("Google'a git", yes)
    assert disp.ran == [Command("open", "https://www.google.com")] and r2.source == "router"


async def test_single_replan_then_stop():
    planner = FakePlanner([[Command("click", "A")], [Command("click", "B")]])
    p, _, disp = mk(planner, FakeDispatcher(fail={"click"}))
    r = await p.handle_text("zor bir iş yap lütfen", yes)
    assert planner.calls == 2 and planner.failures[0] is None and "click A" in planner.failures[1]
    assert len(disp.ran) == 2 and "başarısız" in r.message.lower()


async def test_replan_success():
    planner = FakePlanner([[Command("click", "A")], [Command("open", "https://ok.com")]])
    disp = FakeDispatcher()
    orig = disp.run

    async def run(cmd):
        res = await orig(cmd)
        return StepResult(False, "yok") if cmd.verb == "click" else res
    disp.run = run
    p, _, _ = mk(planner, disp)
    r = await p.handle_text("zor bir iş yap lütfen", yes)
    assert planner.calls == 2 and disp.ran[-1] == Command("open", "https://ok.com") and "Tamam" in r.message


async def test_events_reported():
    ev = []
    p, _, _ = mk(events=ev)
    await p.handle_text("Google'a git", yes)
    assert ("working", "open https://www.google.com") in ev and ev[-1][0] == "idle"


class FakeVision:
    def __init__(self, enabled=True, cmds=()):
        self.enabled, self.cmds, self.calls = enabled, list(cmds), 0

    async def suggest(self, task, png):
        self.calls += 1
        return self.cmds


async def _png():
    return b"png"


async def test_vision_fallback_after_two_failed_plans():
    planner = FakePlanner([[Command("click", "A")], [Command("click", "B")]])
    disp = FakeDispatcher(fail={"click"})
    vision = FakeVision(cmds=[Command("open", "https://ok.com")])
    p = Pipeline(route, planner, disp, FakeWatcher(), vision=vision, screenshot_fn=_png)
    r = await p.handle_text("zor bir iş yap lütfen", yes)
    assert vision.calls == 1 and disp.ran[-1] == Command("open", "https://ok.com") and "Tamam" in r.message


async def test_vision_not_used_when_disabled_or_absent():
    for vision in (None, FakeVision(enabled=False, cmds=[Command("open", "https://ok.com")])):
        planner = FakePlanner([[Command("click", "A")], [Command("click", "B")]])
        p = Pipeline(route, planner, FakeDispatcher(fail={"click"}), FakeWatcher(), vision=vision, screenshot_fn=_png)
        r = await p.handle_text("zor bir iş yap lütfen", yes)
        assert "başarısız" in r.message.lower()
        if vision:
            assert vision.calls == 0


async def test_screenshot_failure_does_not_crash():
    async def boom():
        raise RuntimeError("pyautogui yok")
    planner = FakePlanner([[Command("click", "A")], [Command("click", "B")]])
    vision = FakeVision(cmds=[Command("open", "https://ok.com")])
    p = Pipeline(route, planner, FakeDispatcher(fail={"click"}), FakeWatcher(), vision=vision, screenshot_fn=boom)
    r = await p.handle_text("zor bir iş yap lütfen", yes)
    assert vision.calls == 0 and "başarısız" in r.message.lower()


async def test_observation_loop_replans_with_history():
    planner = FakePlanner([[Command("open", "https://a.com"), Command("read"), Command("click", "ZZZ")],
                           [Command("click", "Haberler"), Command("done")]])
    p, _, disp = mk(planner)
    r = await p.handle_text("sayfaya bak ve haberlere gir lütfen", yes)
    assert planner.calls == 2 and [c.verb for c in disp.ran] == ["open", "read", "click"]
    assert disp.ran[-1] == Command("click", "Haberler")
    assert (Command("read"), "SAYFA_METNI") in planner.histories[1] and "Tamam" in r.message


async def test_round_limit():
    planner = FakePlanner([[Command("read")]])
    p, _, disp = mk(planner)
    r = await p.handle_text("sonsuz gözlem döngüsü lütfen", yes)
    assert planner.calls == 8 and "sınır" in r.message.lower()


async def test_step_limit():
    planner = FakePlanner([[Command("scroll", "down")] * 25])
    p, _, disp = mk(planner)
    r = await p.handle_text("çok adımlı iş yap lütfen", yes)
    assert len(disp.ran) == 20 and "sınır" in r.message.lower()


def visual(outputs, fail=()):
    from kus_bakisi.providers import ProviderChain
    from kus_bakisi.vision import VisionFallback

    seen = []

    class Model:
        trains_on_data = False
        name = "fake"

        async def stream(self, system, user, image_png=None):
            seen.append((user, image_png))
            yield outputs[min(len(seen), len(outputs)) - 1]

    async def capture():
        return bytes([len(seen)])

    class Desktop(FakeDispatcher):
        async def run(self, cmd):
            if cmd.verb == "list_controls":
                return StepResult(True, observation=f"Button | Öğe {len(seen)}")
            return await super().run(cmd)

    disp = Desktop(fail=fail)
    vision = VisionFallback(ProviderChain([Model()]), enabled=True)
    return Pipeline(route, FakePlanner(), disp, FakeWatcher(), vision=vision, screenshot_fn=capture), disp, seen


async def test_fresh_observation_for_each_decision():
    p, d, seen = visual(["click_name Aç\nclick Sil", "done"])
    report = await p.handle_text("ekrana bak", yes)
    assert d.ran == [Command("click_name", "Aç")] and report.message == "Tamam"
    assert [png for _, png in seen] == [b"\0", b"\1"]
    assert "Öğe 1" in seen[1][0] and "click_name" in seen[1][0]


async def test_visual_retry_budget():
    p, d, seen = visual(["click_name Aç"], {"click_name"})
    r = await p.handle_text("ekrana bak", yes)
    assert len(seen) == len(d.ran) == 3 and "Öğe 2" in r.message and "Yapamadım" in r.message


async def test_visual_no_retry_on_decline():
    p, d, seen = visual(["click Sil"])
    await p.handle_text("ekrana bak", no)
    assert len(seen) == 1 and not d.ran


async def test_visual_round_limit():
    p, d, seen = visual(["click_name Aç"])
    r = await p.handle_text("ekrana bak", yes)
    assert len(seen) == len(d.ran) == 8 and "sınır" in r.message


async def test_router_limit():
    p, _, d = mk()
    await p.handle_text(", ".join(["tıkla"] * 21), yes)
    assert len(d.ran) == 20
