import httpx
import pytest
from kus_bakisi.config import Settings
from kus_bakisi.providers import (AllProvidersFailed, OpenAICompatProvider, ProviderChain,
                                  ProviderError, RateLimited, build_chain)


class Fake:
    trains_on_data = False

    def __init__(self, name, chunks=(), exc=None, exc_after=None):
        self.name, self.chunks, self.exc, self.exc_after = name, list(chunks), exc, exc_after

    async def stream(self, system, user):
        if self.exc and self.exc_after is None:
            raise self.exc
        for i, c in enumerate(self.chunks):
            yield c
            if self.exc_after == i + 1:
                raise self.exc


async def collect(chain):
    return "".join([c async for c in chain.stream("s", "u")])


async def test_chain_falls_over_on_429():
    chain = ProviderChain([Fake("a", exc=RateLimited("429")), Fake("b", ["open https://a.com\n"])])
    assert await collect(chain) == "open https://a.com\n"


async def test_chain_all_fail():
    chain = ProviderChain([Fake("a", exc=RateLimited("x")), Fake("b", exc=ProviderError("y"))])
    with pytest.raises(AllProvidersFailed):
        await collect(chain)


async def test_empty_provider_falls_over():
    chain = ProviderChain([Fake("a", []), Fake("b", ["done\n"])])
    assert await collect(chain) == "done\n"


async def test_no_switch_after_first_chunk():
    chain = ProviderChain([Fake("a", ["open x\n"], exc=ProviderError("cut"), exc_after=1), Fake("b", ["zzz"])])
    with pytest.raises(ProviderError):
        await collect(chain)


def _sse(*texts):
    import json
    lines = [f"data: {json.dumps({'choices': [{'delta': {'content': t}}]})}\n\n" for t in texts]
    return "".join(lines) + "data: [DONE]\n\n"


async def test_provider_parses_sse():
    def handler(req):
        assert req.headers["authorization"] == "Bearer K"
        return httpx.Response(200, content=_sse("open ", "https://a.com\n").encode())
    p = OpenAICompatProvider("t", "http://x/v1", "K", "m", transport=httpx.MockTransport(handler))
    assert [c async for c in p.stream("s", "u")] == ["open ", "https://a.com\n"]


async def test_provider_429_and_500():
    p429 = OpenAICompatProvider("t", "http://x/v1", "K", "m", transport=httpx.MockTransport(lambda r: httpx.Response(429)))
    with pytest.raises(RateLimited):
        [c async for c in p429.stream("s", "u")]
    p500 = OpenAICompatProvider("t", "http://x/v1", "K", "m", transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(ProviderError):
        [c async for c in p500.stream("s", "u")]


def test_build_chain_skips_missing_keys():
    chain = build_chain(Settings(groq_key="g", gemini_key="m"), env={})
    names = [p.name for p in chain.providers]
    assert names[0] == "groq" and names[-1] == "gemini" and set(names[:-1]) == {"groq"}   # groq: birden çok model (429'da sıradaki)
    assert chain.providers[-1].trains_on_data is True and chain.providers[0].trains_on_data is False
    assert len({p.model for p in chain.providers if p.name == "groq"}) == len(names) - 1
    assert [p.name for p in build_chain(Settings(groq_key="g"), env={"GROQ_MODEL": "x"}).providers] == ["groq"]
    assert build_chain(Settings(), env={}).providers == []


async def test_chain_uses_safe_user_for_training_providers():
    seen = {}

    class Rec:
        def __init__(self, name, trains):
            self.name, self.trains_on_data = name, trains

        async def stream(self, system, user):
            seen[self.name] = user
            yield "done\n"

    for trains, expect in ((True, "SAFE"), (False, "FULL")):
        seen.clear()
        chain = ProviderChain([Rec("p", trains)])
        [c async for c in chain.stream("s", "FULL", safe_user="SAFE")]
        assert seen["p"] == expect
    seen.clear()
    [c async for c in ProviderChain([Rec("p", True)]).stream("s", "FULL")]
    assert seen["p"] == "FULL"  # safe_user verilmediyse eski davranış


class _P:
    def __init__(self, name, trains, out="ok"):
        self.name, self.trains_on_data, self.out, self.called = name, trains, out, 0

    async def stream(self, system, user, image_png=None):
        self.called += 1
        yield self.out


async def test_image_never_reaches_training_provider():
    a, b = _P("a", True), _P("b", False)
    chunks = [c async for c in ProviderChain([a, b]).stream("s", "u", image_png=b"png")]
    assert chunks == ["ok"] and a.called == 0 and b.called == 1


async def test_image_with_only_training_providers_fails():
    a = _P("a", True)
    with pytest.raises(AllProvidersFailed):
        [c async for c in ProviderChain([a]).stream("s", "u", image_png=b"png")]
    assert a.called == 0
