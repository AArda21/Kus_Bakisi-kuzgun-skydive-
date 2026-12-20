from kus_bakisi.config import load_settings


def test_key_read():
    assert load_settings({"GROQ_API_KEY": "x"}).groq_key == "x"


def test_missing_key_none():
    s = load_settings({})
    assert s.groq_key is None and s.ollama_model is None


def test_wake_words_default_and_override():
    assert load_settings({}).wake_words == ("kuş bakışı", "kuşbakışı")
    assert load_settings({"KUS_WAKE_WORDS": "kuzgun, kuş"}).wake_words == ("kuzgun", "kuş")


def test_defaults():
    s = load_settings({})
    assert s.push_to_talk_key == "f9" and s.chrome_port == 9222 and s.stt_model == "seda-v0.2"


def test_load_dotenv(tmp_path):
    import os
    from kus_bakisi.config import load_dotenv
    f = tmp_path / ".env"
    f.write_text("# yorum\nGROQ_API_KEY=abc\nKUS_PTT_KEY = f8\nBOS=\n")
    env = {"KUS_PTT_KEY": "f1"}
    load_dotenv(f, env)
    assert env["GROQ_API_KEY"] == "abc" and env["KUS_PTT_KEY"] == "f1"  # mevcut değer ezilmez
    assert load_dotenv(tmp_path / "yok", env) is None
