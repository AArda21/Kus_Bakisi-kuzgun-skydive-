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
