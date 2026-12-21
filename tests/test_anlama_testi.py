from kus_bakisi.anlama_testi import CASES, Case, grade, run_cases
from kus_bakisi.commands import Command, parse_line
from kus_bakisi.providers import AllProvidersFailed


def cmds(s):
    return [parse_line(x) for x in s.split("|")]


def test_grading():
    c = CASES[0]
    assert grade(c, cmds("click_name Ara (Edit)|type_native kedi videoları|done")) is None
    assert grade(c, cmds("type_native kedi videoları|click_name Ara")) == "eksik adım"
    assert grade(c, cmds("type_native ekranımı izle kedi videoları")) == "istenmeyen adım"
    keep = next(x for x in CASES if "gönderme" in x.text)
    assert grade(keep, cmds("click_name Mesaj yaz|type_native yarın gelemiyorum|done")) is None
    assert grade(keep, cmds("type_native yarın gelemiyorum|click_name Gönder")) == "istenmeyen adım"


async def test_counts_and_unmeasured_are_separate():
    class P:
        n = 0

        async def plan(self, text, state, failure, history=None):
            self.n += 1
            if self.n == 1:
                yield Command("open", "https://google.com")
            elif self.n == 2:
                yield Command("done")
            else:
                raise AllProvidersFailed("groq: 429")
    lines = []

    async def nosleep(_):
        pass
    r = await run_cases(P(), [Case("a", ("google",)), Case("b", ("google",)), Case("c", ("x",))], out=lines.append, sleep=nosleep)
    assert r == (1, 1, 1) and "sınırı" in lines[-1]


def test_module_builds_no_executor():
    import inspect
    from kus_bakisi import anlama_testi
    src = inspect.getsource(anlama_testi)
    assert "Dispatcher" not in src and "KusBakisi(" not in src and "screenshot" not in src


def test_fair_to_equivalent_plans():
    by = lambda part: next(c for c in CASES if part in c.text)
    for part, plan in [
        ("iletişim", "click_name İletişim|done"), ("giriş yap", "click_name GİRİŞ YAP|done"),
        ("barış manço ara", "open https://www.youtube.com/results?search_query=Barış+Manço|click_nth 1|done"),
        ("trendyol", "open https://www.trendyol.com/sr?q=siyah%20spor%20ayakkabı|done"),
        ("şu sekmeyi kapat", "key ctrl+w|open https://www.youtube.com"), ("şu sekmeyi kapat", "close_tab|open https://youtube.com"),
        ("geri git", "nav back|key ctrl+r"), ("wikipedia", "open https://tr.wikipedia.org/wiki/Atatürk|done")]:
        assert grade(by(part), cmds(plan)) is None, plan
    assert grade(by("wikipedia"), cmds("open https://www.wikipedia.org|done")) == "eksik adım"


def test_partial_and_ascii():
    by = lambda part: next(c for c in CASES if part in c.text)
    assert grade(by("trendyol"), cmds("open https://www.trendyol.com|list_controls")) in (None, "yarım")
    assert grade(by("wikipedia"), cmds("open https://www.wikipedia.org|list_controls")) == "yarım"
    assert grade(by("wikipedia"), cmds("list_controls")) == "eksik adım"
    assert grade(by("barış manço ara"), cmds("open https://www.youtube.com/results?search_query=baris+manco|click_nth 1")) is None
