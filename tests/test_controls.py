import pytest

from kus_bakisi.commands import Command
from kus_bakisi.executors.controls import Candidate, Pick, options_text, pick, score
from kus_bakisi.executors.native import NativeExecutor
from tests.test_native import FakeBackend

B = lambda n, x=100, y=100, **k: Candidate(n, "Button", x, y, **k)  # noqa: E731


def test_scoring_order_exact_start_contains():
    assert score("kaydet", B("kaydet")) > score("kaydet", B("kaydet ve kapat")) > score("kaydet", B("dosyayı kaydet"))
    assert score("kaydet", Candidate("kaydet", "Text")) < score("kaydet", B("kaydet"))   # düğme önceliği


@pytest.mark.parametrize("bad", [dict(enabled=False), dict(offscreen=True), dict(password=True)])
def test_excluded_candidates(bad):
    assert score("tamam", B("tamam", **bad)) == 0 and pick("tamam", [B("tamam", **bad)]).kind == "none"


def test_single_strong_candidate_wins_over_weak_ones():
    p = pick("kaydet", [B("kaydet", 10, 10), B("farklı kaydet seçenekleri", 300, 10)])
    assert p.kind == "one" and p.chosen.x == 10


def test_three_identical_saves_are_ambiguous():
    p = pick("kaydet", [B("kaydet", 10, 10), B("kaydet", 200, 10), B("kaydet", 400, 10)])
    assert p.kind == "ambiguous" and len(p.options) == 3
    assert options_text(p.options).startswith("1) kaydet")


def test_duplicate_records_at_same_point_not_ambiguous():
    assert pick("tamam", [B("tamam", 100, 100), B("tamam", 101, 101)]).kind == "one"


def test_none_found():
    assert pick("sil", [B("tamam")]).kind == "none" and pick("", [B("tamam")]).kind == "none"


class AmbBackend(FakeBackend):
    def __init__(self, result):
        super().__init__()
        self.result = result

    def resolve(self, name):
        return self.result


async def test_executor_does_not_click_when_ambiguous():
    amb = Pick("ambiguous", None, (B("kaydet", 10, 10), B("kaydet", 300, 10)))
    b = AmbBackend(amb)
    r = await NativeExecutor(b).run(Command("click_name", "kaydet"))
    assert not r.ok and "birden fazla" in r.detail and "1)" in r.observation
    assert not any(c[0] == "click" for c in b.calls)


async def test_executor_clicks_single_resolved_candidate():
    b = AmbBackend(Pick("one", B("tamam", 321, 123)))
    r = await NativeExecutor(b).run(Command("click_name", "tamam"))
    assert r.ok and ("move", 321, 123) in b.calls and ("click", "left", 1) in b.calls


async def test_executor_not_found_message():
    r = await NativeExecutor(AmbBackend(Pick("none"))).run(Command("click_name", "yok"))
    assert not r.ok and "bulunamadı" in r.detail
