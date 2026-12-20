from kus_bakisi.config import Settings
from kus_bakisi.kontrol import render, run_checks

OK = lambda m: True   # noqa: E731
NO = lambda m: False  # noqa: E731


def test_secret_values_never_printed():
    s = Settings(groq_key="gsk_SUPERSECRET123", gemini_key="AIzaSECRET456")
    out = render(run_checks(s, has=OK, port_open=lambda p: True, browser=lambda: "x"))
    assert "SECRET" not in out and "gsk_" not in out and "AIza" not in out
    assert "Groq" in out and "Gemini" in out


def test_missing_key_reported_in_turkish():
    rows = run_checks(Settings(), has=NO, port_open=lambda p: False, browser=lambda: None)
    d = {n: ok for n, ok, _ in rows}
    assert d["Yapay zekâ anahtarı"] is False and d["Tarayıcı bulundu"] is False
    assert "EKSİK" in render(rows) and ".env" in render(rows)


def test_exit_code(monkeypatch):
    import kus_bakisi.kontrol as k
    monkeypatch.setattr(k, "run_checks", lambda s: [("a", True, ""), ("Chrome köprüsü (port 1)", False, "")])
    assert k.kontrol_main(Settings()) == 0
    monkeypatch.setattr(k, "run_checks", lambda s: [("a", False, "")])
    assert k.kontrol_main(Settings()) == 1
