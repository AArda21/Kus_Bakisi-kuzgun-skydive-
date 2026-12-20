import json
import urllib.error
import urllib.request

import pytest

from kus_bakisi.webui import HTML, STATES, WebOverlay


def _post(o, path, body):
    req = urllib.request.Request(o.url + path, data=json.dumps(body).encode(), method="POST")
    return urllib.request.urlopen(req, timeout=3).status


@pytest.fixture
def ov():
    got = []
    o = WebOverlay(on_submit=lambda t: got.append(("submit", t)), on_stop=lambda: got.append("stop"),
                   on_confirm=lambda ok: got.append(("confirm", ok)), launch=False)
    o.got = got
    o.start_server()
    yield o
    o.close()


def test_html_exists_and_has_ui_parts():
    s = HTML.read_text(encoding="utf-8")
    for part in ("id=\"yes\"", "id=\"stop\"", "EventSource", "Kuş Bakışı", "id=\"cv\""):
        assert part in s


def test_page_requires_token(ov):
    assert "Kuş Bakışı" in urllib.request.urlopen(ov.url, timeout=3).read().decode("utf-8")
    for bad in (f"http://127.0.0.1:{ov.port}/", f"http://127.0.0.1:{ov.port}/yanlis/"):
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(bad, timeout=3)
        assert e.value.code == 403


def test_post_routes_call_handlers(ov):
    assert _post(ov, "submit", {"text": "  merhaba  "}) == 204
    _post(ov, "stop", {})
    _post(ov, "confirm", {"ok": True})
    _post(ov, "confirm", {"ok": False})
    assert ov.got == [("submit", "merhaba"), "stop", ("confirm", True), ("confirm", False)]


def test_empty_and_oversized_submit(ov):
    _post(ov, "submit", {"text": "   "})
    _post(ov, "submit", {"text": "x" * 5000})
    assert ov.got == [("submit", "x" * 2000)]


def test_wrong_token_post_is_rejected(ov):
    req = urllib.request.Request(f"http://127.0.0.1:{ov.port}/yanlis/stop", data=b"{}", method="POST")
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(req, timeout=3)
    assert ov.got == []


def test_set_keeps_last_state_and_normalizes(ov):
    ov.set("working", "x")
    assert ov._last == {"state": "working", "text": "x"}
    ov.set("saçma")
    assert ov._last["state"] == "idle" and "idle" in STATES


def test_bye_stops_work_and_closes(ov):
    _post(ov, "bye", {})
    assert ov.got == ["stop"] and ov._done.is_set()
