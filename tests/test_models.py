import httpx
import pytest

from kus_bakisi.config import Settings, load_settings
from kus_bakisi.providers import OpenAICompatProvider, RateLimited, ThinkFilter, build_chain, build_vision_chain, reasoning_options

RETIRED = {"llama-3.3-70b-versatile", "llama-3.1-8b-instant", "llama-3.3-70b", "meta-llama/llama-4-scout-17b-16e-instruct"}
ALL = Settings(groq_key="g", cerebras_key="c", nvidia_key="n", gemini_key="m")


def test_no_retired_models_and_nvidia_marked_as_training():
    provs = build_chain(ALL, env={}).providers + build_vision_chain(ALL, env={}).providers
    assert not RETIRED & {p.model for p in provs}
    assert {p.name for p in provs if p.trains_on_data} == {"nvidia", "gemini"}
    assert {p.name for p in build_vision_chain(ALL, env={}).providers} == {"groq"}


def test_env_template_does_not_disable_vision(tmp_path):
    from pathlib import Path
    from kus_bakisi.config import load_dotenv
    env = {}
    load_dotenv(Path(__file__).parents[1] / ".env.example", env)
    env["GROQ_API_KEY"] = "x"
    assert load_settings(env).vision_enabled is True
    assert load_settings({"NVIDIA_API_KEY": "x"}).vision_enabled is False


@pytest.mark.parametrize("size", [1, 2, 5, 100])
def test_think_filter_drops_thoughts_in_any_chunking(size):
    text = "<think>\nopen https://kotu.com\n</think>\nopen https://iyi.com\nclick a < b"
    f = ThinkFilter()
    out = "".join(f.feed(text[i:i + size]) for i in range(0, len(text), size)) + f.flush()
    assert out == "\nopen https://iyi.com\nclick a < b"


def test_reasoning_options():
    assert reasoning_options("groq", "openai/gpt-oss-120b") == {"reasoning_effort": "low", "include_reasoning": False}
    assert reasoning_options("cerebras", "gpt-oss-120b") == {"reasoning_effort": "low"}
    assert reasoning_options("groq", "qwen/qwen3.8-27b") == {"reasoning_effort": "none"}
    assert reasoning_options("gemini", "gemini-3.5-flash-lite") == {}


async def test_retry_after_is_kept():
    t = httpx.MockTransport(lambda r: httpx.Response(429, headers={"retry-after": "7"}))
    with pytest.raises(RateLimited) as e:
        async for _ in OpenAICompatProvider("groq", "https://x/v1", "k", "m", transport=t).stream("s", "u"):
            pass
    assert e.value.retry_after == 7.0


class Flaky:
    trains_on_data = False

    def __init__(self, name, errors):
        self.name, self.errors, self.calls = name, list(errors), 0

    async def stream(self, system, user, image_png=None):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        yield "done"


async def _run(provs):
    from kus_bakisi.providers import ProviderChain
    slept = []

    async def sleep(s):
        slept.append(s)
    out = "".join([c async for c in ProviderChain(provs, sleep=sleep).stream("s", "u")])
    return out, slept


async def test_waits_once_only_when_everyone_is_rate_limited():
    a, b = Flaky("a", [RateLimited("x", 9)]), Flaky("b", [RateLimited("x", 4)])
    assert await _run([a, b]) == ("done", [4]) and (a.calls, b.calls) == (1, 2)
    assert await _run([Flaky("a", [RateLimited("x", 9)]), Flaky("b", [])]) == ("done", [])


async def test_long_or_repeated_limit_gives_up():
    from kus_bakisi.providers import AllProvidersFailed
    for errs in ([RateLimited("x", 600)], [RateLimited("x", 3), RateLimited("x", 3)], [RateLimited("x")]):
        with pytest.raises(AllProvidersFailed):
            await _run([Flaky("a", errs)])


def test_dotenv_from_notepad(tmp_path):
    from kus_bakisi.config import load_dotenv
    f, env = tmp_path / ".env", {}
    f.write_bytes('\ufeffGROQ_API_KEY="abc"\r\n'.encode("utf-8"))
    load_dotenv(f, env)
    assert env == {"GROQ_API_KEY": "abc"}
