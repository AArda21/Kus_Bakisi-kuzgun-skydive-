import pytest

from kus_bakisi.commands import Command
from kus_bakisi.pipeline import Pipeline
from kus_bakisi.router import route
from kus_bakisi.state import ScreenState
from kus_bakisi.understanding import misread
from tests.test_pipeline import FakeDispatcher, FakePlanner, yes

TO_MODEL = [
    "ekranımı izle oradan arama kutusuna tıkla ve kedi videoları yaz",
    "ekrana bak arama kutusuna tıkla sonra kedi videoları yaz",
    "google'a gir ve yaz istanbul hava durumu sonra ilk sonuca tıkla",
    "yeni sekme aç wikipedia'ya git atatürk ara",
]
FAST = [
    "youtube'da tarkan kuzu kuzu ara ve ikinci videoyu aç",
    "not defterini aç merhaba yaz sonra hesap makinesini aç",
    "youtube'u aç", "google'da hava durumu ara", "sayfayı aşağı kaydır",
    "yaz merhaba ben birazdan geliyorum",
    "yaz yarın okula gelemeyeceğim ve sonra görüşürüz",
]


@pytest.mark.parametrize("s", TO_MODEL)
def test_long_sentence_goes_to_model(s):
    cmds = route(s)
    assert cmds is None or misread(s, cmds)      # None: zaten modele gider


@pytest.mark.parametrize("s", FAST)
def test_simple_sentence_stays_fast(s):
    cmds = route(s)
    assert cmds and not misread(s, cmds)


def test_explicit_dictation_is_kept():
    c = [Command("type_native", "kapıyı aç ve ışığı kapat")]
    assert misread("kapıyı aç ve ışığı kapat yaz", c)
    assert not misread("aynen yaz kapıyı aç ve ışığı kapat", c) and not misread('yaz "kapıyı aç ve ışığı kapat"', c)


async def test_users_sentence_is_never_typed_into_the_box():
    class W:
        def snapshot(self):
            return ScreenState([], [])
    plan = [[Command("click_name", "Ara"), Command("type_native", "kedi videoları"), Command("done")]]
    disp, planner = FakeDispatcher(), FakePlanner(plan)
    await Pipeline(route, planner, disp, W()).handle_text(TO_MODEL[0], yes)
    assert planner.calls >= 1
    assert disp.ran[:3] == [Command("list_controls"), Command("click_name", "Ara"), Command("type_native", "kedi videoları")]
