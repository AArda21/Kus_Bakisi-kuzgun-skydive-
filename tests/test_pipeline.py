import asyncio
import pytest
from kus_bakisi.commands import Command
from kus_bakisi.executors import StepResult
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.providers import AllProvidersFailed
from kus_bakisi.router import route
from kus_bakisi.safety import Decision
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


async def test_deny_from_planner_stops_plan():
    planner = FakePlanner([[Command("type", "parola 123"), Command("open", "https://a.com")]])
    p, _, disp = mk(planner)
    r = await p.handle_text("bir şeyler yap lütfen", yes)
    assert disp.ran == [] and "parola" in r.message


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
    assert planner.calls == 2 and disp.ran[-1] == Command("open", "https://ok.com") and r.status == "ok"


async def test_events_reported():
    ev = []
    p, _, _ = mk(events=ev)
    await p.handle_text("Google'a git", yes)
    assert ("working", "open https://www.google.com") in ev and ev[-1][0] == "idle"


class FakeVision:
    def __init__(self, enabled=True, cmds=()):
        self.enabled, self.cmds, self.calls = enabled, list(cmds), 0

    async def suggest(self, task, png, extra=""):
        self.calls += 1
        return self.cmds if self.calls == 1 else [Command("done")]


async def _png():
    return b"png"


async def test_vision_fallback_after_two_failed_plans():
    planner = FakePlanner([[Command("click", "A")], [Command("click", "B")]])
    disp = FakeDispatcher(fail={"click"})
    vision = FakeVision(cmds=[Command("open", "https://ok.com")])
    p = Pipeline(route, planner, disp, FakeWatcher(), vision=vision, screenshot_fn=_png)
    r = await p.handle_text("zor bir iş yap lütfen", yes)
    assert vision.calls == 2 and Command("open", "https://ok.com") in disp.ran and r.status == "ok"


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
    assert (Command("read"), "SAYFA_METNI") in planner.histories[1] and r.status == "ok"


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


class LookVision:
    enabled = True

    def __init__(self, script):
        self.script, self.extra, self.calls = list(script), [], 0

    async def suggest(self, task, png, extra=""):
        self.calls += 1
        self.extra.append(extra)
        return list(self.script[min(self.calls - 1, len(self.script) - 1)])


def look_pipe(script, disp=None, planner=None):
    vision = LookVision(script)
    p = Pipeline(route, planner or FakePlanner([[Command("look")]]), disp or FakeDispatcher(), FakeWatcher(),
                 vision=vision, screenshot_fn=_png)
    return p, vision


async def test_look_observes_again_after_every_action():
    p, vision = look_pipe([[Command("click_at", "5 5"), Command("key", "enter")], [Command("key", "tab")], [Command("done")]])
    r = await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert vision.calls == 3 and r.status == "ok"
    # yalnızca her turun İLK komutu çalışır; her turdan önce güncel öğe listesi alınır
    assert [c.verb for c in p.dispatcher.ran] == ["list_controls"] + ["list_controls", "click_at", "list_controls", "key", "list_controls"]


async def test_look_empty_answer_is_failure_not_success():
    p, vision = look_pipe([[]])
    r = await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert r.status != "ok"
    assert all(c.verb != "click_at" for c in p.dispatcher.ran)


async def test_look_without_vision_fails_with_hint():
    planner = FakePlanner([[Command("look")]])
    p = Pipeline(route, planner, FakeDispatcher(), FakeWatcher(), vision=None, screenshot_fn=_png)
    r = await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert "KUS_VISION" in r.message


async def test_look_drops_nested_look():
    p, vision = look_pipe([[Command("look"), Command("key", "enter")], [Command("done")]])
    await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert [c.verb for c in p.dispatcher.ran].count("look") == 0 and Command("key", "enter") in p.dispatcher.ran


async def test_look_round_limit():
    p, vision = look_pipe([[Command("scroll", "down")]])
    await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert len([c for c in p.dispatcher.ran if c.verb == "scroll"]) == 8 and vision.calls == 8


async def test_look_stop():
    disp = FakeDispatcher()
    p, vision = look_pipe([[Command("scroll", "down")]], disp=disp)
    disp.on_run = p.stop
    r = await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert r.stopped and len(disp.ran) <= 2


async def test_deny_from_model_stops_rest_of_plan():
    disp = FakeDispatcher()
    planner = FakePlanner([[Command("type_native", "4111 1111 1111 1111"), Command("key", "enter")]])
    p = Pipeline(route, planner, disp, FakeWatcher())
    r = await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert disp.ran == [Command("list_controls")] and "Atlandı" in r.message      # yalnızca zararsız gözlem


async def test_deny_from_vision_stops_look():
    p, vision = look_pipe([[Command("type_native", "4111 1111 1111 1111")], [Command("key", "enter")]])
    await p.handle_text("ekrana bakıp işi yap lütfen", yes)
    assert Command("key", "enter") not in p.dispatcher.ran and vision.calls == 1


class SeqPre:
    def __init__(self, decisions):
        self.decisions, self.ran = list(decisions), []

    async def preflight(self, cmd):
        return self.decisions.pop(0) if self.decisions else Decision("allow")

    async def run(self, cmd):
        self.ran.append(cmd)
        return StepResult(True)


async def test_preflight_rechecked_after_confirmation():
    d = SeqPre([Decision("confirm", "alan belirsiz"), Decision("deny", "parola alanı")])
    p = Pipeline(lambda t: [Command("type_native", "x")], None, d, FakeWatcher())
    r = await p.handle_text("bir şey yap bakalım", yes)
    assert d.ran == [] and "parola" in r.message


async def test_look_recovers_with_new_observation_and_feedback():
    p, v = look_pipe([[Command("click_name", "Aç")], [Command("scroll", "down")], [Command("done")]],
                     FakeDispatcher(fail={"click_name"}))
    report = await p.handle_text("şu düğmeye bas", yes)
    assert report.status == "ok" and v.calls == 3
    assert "click_name" in v.extra[1] and "başarısız" in v.extra[1]
    assert "scroll" in v.extra[2]


async def test_look_at_most_two_retries_and_reports_last_view():
    class Screen(FakeDispatcher):
        async def run(self, cmd):
            if cmd.verb == "list_controls":
                return StepResult(True, observation="Button | Dosya")
            return await super().run(cmd)

    p, v = look_pipe([[Command("scroll", "down")]], Screen(fail={"scroll"}))
    r = await p.handle_text("şu düğmeye bas", yes)
    assert v.calls == len(p.dispatcher.ran) == 3
    assert "Yapamadım" in r.message and "kaydır" in r.message and "Dosya" in r.message


async def test_look_capture_and_empty_answer_share_retry_budget():
    p, v = look_pipe([[], [Command("done")]])
    calls = 0

    async def capture():
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OSError()
        return b"png"

    p.screenshot_fn = capture
    r = await p.handle_text("ekrana bak", yes)
    assert r.status == "ok" and calls == 3


@pytest.mark.parametrize("cmd", [Command("click", "Gönder"), Command("click", "Öde"),
                                  Command("spotify", "merge"), Command("key", "enter")])
async def test_uncertain_action_is_never_replanned_or_replayed(cmd):
    planner = FakePlanner([[cmd]])
    p, v = look_pipe([[cmd]], FakeDispatcher(fail={cmd.verb}), planner)
    r = await p.handle_text("şu işlemi tamamla", yes)
    assert planner.calls == 1 and not v.calls and p.dispatcher.ran == [cmd]
    assert "tekrar" in r.message


async def test_look_does_not_retry_dynamically_confirmed_click():
    class Risk(FakeDispatcher):
        async def preflight(self, cmd):
            return Decision("confirm", "Öde") if cmd.verb == "click_at" else Decision("allow")

    p, v = look_pipe([[Command("click_at", "3 4")]], Risk(fail={"click_at"}))
    r = await p.handle_text("ekrana bak", yes)
    assert v.calls == 1 and "tekrar" in r.message


async def test_look_cannot_exceed_global_action_limit():
    planner = FakePlanner([[Command("scroll", "down")] * 19 + [Command("look")]])
    p, _ = look_pipe([[Command("scroll", "down")]], planner=planner)
    r = await p.handle_text("işi tamamla", yes)
    assert len(r.steps) == 20 and "sınır" in r.message


async def test_simple_commands_also_obey_action_limit():
    p, _, d = mk()
    r = await p.handle_text(", ".join(["tıkla"] * 21), yes)
    assert len(d.ran) == 20 and "sınır" in r.message


async def test_stop_preempts_model_and_second_request_cannot_replace_task():
    started = asyncio.Event()

    class Waiting:
        async def plan(self, *args):
            started.set()
            await asyncio.sleep(10)
            yield Command("click", "X")

    p, _, d = mk(Waiting())
    task = asyncio.create_task(p.handle_text("uzun bir işlem", yes))
    await started.wait()
    second = await p.handle_text("google aç", yes)
    p.stop()
    assert (await asyncio.wait_for(task, 0.5)).stopped and not d.ran
    assert second.source == "none" and second.message


async def test_stop_preempts_confirmation_even_without_voice_callback():
    pending = asyncio.Event()

    async def confirm(reason):
        pending.set()
        await asyncio.sleep(10)
        return True

    p, _, d = mk(FakePlanner([[Command("click", "Sil")]]))
    task = asyncio.create_task(p.handle_text("dosyayı kaldır", confirm))
    await pending.wait()
    await p.handle_text("dur", yes)
    assert (await asyncio.wait_for(task, .5)).stopped and not d.ran


async def test_changing_confirm_target_blocks_action():
    d = SeqPre([Decision("confirm", "Öde"), Decision("confirm", "Gönder")])
    p = Pipeline(lambda _: [Command("click_at", "here")], None, d, FakeWatcher())
    r = await p.handle_text("tıkla", yes)
    assert not d.ran and "değişti" in r.message


async def test_sensitive_request_never_reaches_model():
    p, planner, d = mk()
    r = await p.handle_text("şifrem abc bunu kutuya yaz", yes)
    assert not planner.calls and not d.ran and "abc" not in repr(r)


@pytest.mark.parametrize("request_text", ["özetle", "bu sayfayı oku", "sayfada başlığı bul",
                                           "buradaki bilgileri özetler misin", "bunu okur musun"])
@pytest.mark.parametrize("action", [Command("click", "Gönder"), Command("type_native", "metin"),
                                    Command("key", "enter"), Command("open", "https://a.com")])
async def test_read_only_is_a_capability_limit(request_text, action):
    p, planner, disp = mk(FakePlanner([[Command("read")], [action, Command("click_name", "Aç")]]))
    calls = []

    async def confirm(reason):
        calls.append(reason)
        return True

    report = await p.handle_text(request_text, confirm)
    assert disp.ran == [Command("read")] and not calls
    assert "Salt okuma" in report.message and planner.calls == 2


async def test_visual_read_only_denies_before_execution():
    p, v = look_pipe([[Command("click_at", "1 2")]])
    r = await p.handle_text("ekrandaki yazıyı oku", yes)
    assert v.calls == 1 and p.dispatcher.ran == [Command("list_controls")]
    assert "Salt okuma" in r.message


async def test_read_only_answer_is_terminal_text():
    p, _, d = mk(FakePlanner([[Command("read")], [Command("answer", "İlk başlık: Duyurular"),
                                                  Command("key", "enter")]]))
    r = await p.handle_text("sayfadaki başlığı bul", yes)
    assert r.message == "İlk başlık: Duyurular" and d.ran == [Command("read")]


async def test_read_only_never_reuses_mutating_router_chain():
    p, _, d = mk(FakePlanner([[Command("done")]]))
    await p.handle_text("şunu bul, sil düğmesine bas", yes)
    assert not d.ran


@pytest.mark.parametrize("cmd,detail,hint", [
    (Command("click_name", "gizli"), "'gizli' bulunamadı", "bulunamadı"),
    (Command("spotify", "merge"), "Spotify hatası 403: /me/playlists", "403"),
    (Command("spotify", "merge"), "SPOTIFY_CLIENT_ID eksik", "SPOTIFY_CLIENT_ID"),
    (Command("open", "https://example.org"), "Chrome'a bağlanılamadı", "Chrome"),
    (Command("notepad_write", "gizli"), "Not Defteri odağı doğrulanamadı", "odak"),
    (Command("type_native", "gizli"), "KeyError: gizli", "tekrar"),
])
async def test_short_failure_explanation_never_echoes_payload(cmd, detail, hint):
    class Failing:
        async def run(self, command):
            return StepResult(False, detail)

    p = Pipeline(lambda _: [cmd], None, Failing(), None)
    r = await p.handle_text("işlem yap", yes)
    assert hint in r.message and "gizli" not in r.message and len(r.message) <= 72


async def test_no_success_for_empty_plan_or_missing_summary():
    for script, text in [([], "garip bir istek"), ([Command("done")], "özetle")]:
        p, _, _ = mk(FakePlanner([script]))
        assert (await p.handle_text(text, yes)).status != "ok"


async def test_preflight_error_is_closed_and_explained():
    class Broken(FakeDispatcher):
        async def preflight(self, cmd):
            raise RuntimeError("özel veri")

    p, _, d = mk(disp=Broken())
    report = await p.handle_text("tıkla", yes)
    assert "denetlenemedi" in report.message and "özel" not in report.message and not d.ran


async def test_sensitive_screen_label_not_echoed_in_look_error():
    class Screen(FakeDispatcher):
        async def run(self, cmd):
            return StepResult(True, observation="Button | 4111 1111 1111 1111")

    p, _ = look_pipe([[]], Screen())
    r = await p.handle_text("ekrana bak", yes)
    assert "4111" not in r.message and "Yapamadım" in r.message


@pytest.mark.parametrize("label", ["Öde", "Satın al", "Gönder", "Sil", "İndir", "Ayarlar"])
async def test_risky_voice_actions_block_until_explicit_yes(label):
    from kus_bakisi.confirm import VoiceConfirm
    p, _, d = mk()
    for answer in ("hayır", "evet"):
        voice = VoiceConfirm()
        task = asyncio.create_task(p.handle_text(f"{label} düğmesine bas", voice))
        async with asyncio.timeout(.5):
            while not voice.pending and not task.done():
                await asyncio.sleep(0)
        assert not d.ran and voice.feed(answer)
        report = await task
        assert report.status == ("ok" if answer == "evet" else "declined")
    assert len(d.ran) == 1


async def test_unknown_confirm_error_does_not_send_or_leak_exception():
    p, _, d = mk()

    async def broken(reason):
        raise ValueError("gizli")

    result = await p.handle_text("Gönder düğmesine bas", broken)
    assert result.status == "declined" and not d.ran and "gizli" not in result.message


@pytest.mark.parametrize("phrase", ["SIL düğmesine bas", "INDIR düğmesine bas"])
async def test_ascii_voice_command_requires_confirmation(phrase):
    p, _, d = mk()
    assert (await p.handle_text(phrase, no)).status == "declined"
    assert not d.ran


@pytest.mark.parametrize("phrase", ["Şu sayfayı özetle ve cevabını yaz", "Önce oku sonra yaz",
                                     "Başlığı bul ve panoya kopyala", "Sayfayı özetle ve 'cevap' yaz"])
async def test_read_only_intent_survives_trailing_dictation_verb(phrase):
    p, _, d = mk(FakePlanner([[Command("answer", "Kısa yanıt")]]))
    r = await p.handle_text(phrase, yes)
    assert not d.ran and r.message == "Kısa yanıt"


@pytest.mark.parametrize("phrase", ["yaz ‘oku’", "‘oku’ yaz", "yaz oku", 'yaz "oku"', "'oku' yaz"])
async def test_quoted_or_explicit_dictation_of_read_verbs(phrase):
    p, _, d = mk()
    await p.handle_text(phrase, yes)
    assert d.ran == [Command("type_native", "oku")]


async def test_read_only_cannot_be_cancelled_by_literal_elsewhere():
    p, _, d = mk(FakePlanner([[Command("answer", "Özet")]]))
    r = await p.handle_text("Şu sayfayı özetle ve yaz, yaz ‘oku’", yes)
    assert not d.ran and r.message == "Özet"


@pytest.mark.parametrize("phrase", ["sayfayi ozetle", "su sayfanin ozetini cikar", "SAYFANIN OZETINI CIKAR"])
async def test_ascii_read_request_cannot_become_a_write(phrase):
    p, _, d = mk(FakePlanner([[Command("read")], [Command("type", "metin")]]))
    result = await p.handle_text(phrase, yes)
    assert result.status == "denied" and d.ran == [Command("read")]


def test_vision_default_follows_keys():
    from kus_bakisi.config import load_settings
    assert load_settings({"GROQ_API_KEY": "x"}).vision_enabled is True
    assert load_settings({"GROQ_API_KEY": "x", "KUS_VISION": "0"}).vision_enabled is False
    assert load_settings({"GEMINI_API_KEY": "x"}).vision_enabled is False      # Gemini ekran görüntüsü almaz
    assert load_settings({}).vision_enabled is False
