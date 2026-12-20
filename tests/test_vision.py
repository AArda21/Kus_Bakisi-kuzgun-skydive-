import json
import httpx
from kus_bakisi.commands import Command
from kus_bakisi.config import Settings
from kus_bakisi.providers import OpenAICompatProvider, ProviderChain, build_vision_chain
from kus_bakisi.vision import VisionFallback


class Rec:
    def __init__(self, name, trains, out="click Kabul et\ndone\n"):
        self.name, self.trains_on_data, self.out, self.calls, self.image = name, trains, out, 0, None

    async def stream(self, system, user, image_png=None):
        self.calls += 1
        self.image = image_png
        yield self.out


async def test_disabled_sends_nothing():
    p = Rec("a", False)
    v = VisionFallback(ProviderChain([p]), enabled=False)
    assert await v.suggest("x", b"png") == [] and p.calls == 0


async def test_training_providers_never_get_image():
    p = Rec("gemini", True)
    v = VisionFallback(ProviderChain([p]), enabled=True)
    assert await v.suggest("x", b"png") == [] and p.calls == 0


async def test_eligible_provider_gets_image_and_returns_commands():
    bad, good = Rec("g", True), Rec("groq", False)
    v = VisionFallback(ProviderChain([bad, good]), enabled=True)
    cmds = await v.suggest("çerezleri kabul et", b"PNGBYTES")
    assert cmds == [Command("click", "Kabul et"), Command("done")]
    assert good.image == b"PNGBYTES" and bad.calls == 0


async def test_provider_sends_image_as_data_uri():
    seen = {}

    def handler(req):
        seen["body"] = json.loads(req.content)
        return httpx.Response(200, content=b"data: [DONE]\n\n")
    p = OpenAICompatProvider("t", "http://x/v1", "K", "m", transport=httpx.MockTransport(handler))
    [c async for c in p.stream("s", "u", image_png=b"\x89PNG")]
    content = seen["body"]["messages"][1]["content"]
    assert content[0]["type"] == "text" and content[1]["image_url"]["url"].startswith("data:image/png;base64,")


def test_vision_chain_excludes_gemini_and_text_only_providers():
    assert build_vision_chain(Settings(gemini_key="g", cerebras_key="c"), env={}).providers == []
    chain = build_vision_chain(Settings(groq_key="k", gemini_key="g"), env={"GROQ_VISION_MODEL": "my-vision"})
    assert [p.name for p in chain.providers] == ["groq"] and chain.providers[0].model == "my-vision"


def test_virtual_screen_uses_physical_origin_without_rescaling():
    from kus_bakisi.vision import ScreenCapture
    shot = ScreenCapture(b"PNG", -1920, -320, 4480, 1760)
    assert shot.desktop(Command("click_at", "10 400")) == Command("click_at", "-1910 80")
    assert shot.desktop(Command("drag", "100 100 2000 400")) == Command("drag", "-1820 -220 80 80")
    assert shot.desktop(Command("scroll", "up")) == Command("scroll", "up")
    assert shot.desktop(Command("click_at", "4480 100")) is None


async def test_unknown_training_policy_is_not_opt_in():
    unknown = Rec("unknown", None)
    v = VisionFallback(ProviderChain([unknown]), enabled=True)
    assert await v.suggest("oku", b"png", extra="ekran") == []
    assert unknown.calls == 0
