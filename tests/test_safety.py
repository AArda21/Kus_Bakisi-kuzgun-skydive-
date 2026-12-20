import pytest
from kus_bakisi.commands import Command
from kus_bakisi.safety import check


def act(verb, arg=""):
    return check(Command(verb, arg)).action


def test_plain_open_allowed():
    assert act("open", "https://google.com") == "allow"


@pytest.mark.parametrize("t", ["Satın al", "Ödeme yap", "Gönder", "Sil", "Hesabı sil", "Ayarlar", "İndir", "SATIN AL"])
def test_risky_click_confirms(t):
    d = check(Command("click", t))
    assert d.action == "confirm" and d.reason


def test_safe_click_allowed():
    assert act("click", "Giriş yap") == "allow"
    assert act("click", "Devam") == "allow"


@pytest.mark.parametrize("u", ["https://x.com/a.exe", "https://x.com/setup.MSI", "https://x.com/a.zip", "chrome://settings", "chrome://settings/passwords"])
def test_download_and_settings_confirm(u):
    assert act("open", u) == "confirm"


@pytest.mark.parametrize("k", ["ctrl+shift+delete", "alt+f4", "Ctrl+Shift+Delete"])
def test_dangerous_keys_confirm(k):
    assert act("key", k) == "confirm"


def test_normal_key_allowed():
    assert act("key", "ctrl+t") == "allow"


@pytest.mark.parametrize("t", ["4111 1111 1111 1111", "4111-1111-1111-1111", "5500000000000004", "parola 12345", "Şifre: abc", "password hunter2"])
def test_type_secret_denied(t):
    assert act("type", t) == "deny"


def test_type_normal_allowed():
    assert act("type", "merhaba dünya") == "allow"
    assert act("type", "2026") == "allow"


@pytest.mark.parametrize("a", ["cmd", "powershell", "regedit", "PowerShell"])
def test_dangerous_launch_denied(a):
    assert act("launch", a) == "deny"


def test_calc_launch_allowed():
    assert act("launch", "calc") == "allow"


@pytest.mark.parametrize("t", ["kartım 4111111111111111", "4111 1111 1111 1111 son 12/30", "TC 12345678901"])
def test_numbers_anywhere_denied(t):
    assert act("type", t) == "deny"


@pytest.mark.parametrize("t", ["1234567890", "2026", "05321234567", "merhaba"])
def test_short_numbers_allowed(t):
    assert act("type", t) == "allow"


@pytest.mark.parametrize("k", ["win+r", "Win+X", "ctrl+alt+delete"])
def test_more_dangerous_keys(k):
    assert act("key", k) == "confirm"


@pytest.mark.parametrize("u", ["javascript:alert(1)", "file:///c:/x", "data:text/html,x", "chrome://flags", "foo bar"])
def test_non_http_open_denied(u):
    assert act("open", u) == "deny"


def test_schemeless_and_https_open_allowed():
    assert act("open", "google.com") == "allow"
    assert act("open", "https://a.com/x") == "allow"


@pytest.mark.parametrize("a", ["cmd.exe", "PowerShell.exe"])
def test_launch_exe_suffix_denied(a):
    assert act("launch", a) == "deny"


@pytest.mark.parametrize("shortcut", ["ctrl+v", "CTRL + C", "shift+insert", "win+v", "ctrl+x", "ctrl+shift+v"])
def test_keyboard_does_not_bypass_clipboard_policy(shortcut):
    assert act("key", shortcut) == "deny"


@pytest.mark.parametrize("verb", ["type", "type_native", "search", "clipboard_set"])
def test_sensitive_content_in_middle_and_with_separators(verb):
    assert act(verb, "benim şifrem abc") == "deny"
    assert act(verb, "TC 123 456 789 01") == "deny"


@pytest.mark.parametrize("shortcut", ["shift+enter", "ctrl+del", "space", "alt+enter", "ctrl+s"])
def test_shortcuts_cannot_submit_or_change_data_without_consent(shortcut):
    assert act("key", shortcut) == "confirm"


@pytest.mark.parametrize("text", ["İNDİR", "PAY", "Download", "SEND", "SİPARİŞİ ONAYLA", "Satın Al"])
def test_risky_labels_are_case_insensitive(text):
    assert act("click", text) == "confirm"


@pytest.mark.parametrize("label", ["SIL", "INDIR", "ODEME", "GONDER", "SATIN AL", "SİPARİŞ", "SIL düğmesine bas"])
def test_ascii_and_turkish_risk_labels_share_policy(label):
    from kus_bakisi.safety import is_risky_name
    assert is_risky_name(label)
    for verb in ("click", "click_name"):
        assert act(verb, label) == "confirm"


@pytest.mark.parametrize("value", ["SIFREM örnek yaz", "ŞIFRE abc", "Kartım: 4111,1111,1111,1111",
                                    "123,456,789,01", "4111\u200b1111\u200b1111\u200b1111"])
def test_folding_only_for_sensitive_data_checks(value):
    assert act("type_native", value) == act("clipboard_set", value) == "deny"


@pytest.mark.parametrize("url", ["https://example.org/?q=12345678901", "https://example.org/?q=SIFRE%20ornek",
                                  "https://example.org/?q=4111%2C1111%2C1111%2C1111",
                                  "https://user:example@example.org/"])
def test_sensitive_navigation_denied(url):
    assert act("open", url) == "deny"


@pytest.mark.parametrize("key", ["3", "x", "abc", "shift+7", "a+b+c", "num1", "ctrl+1+2"])
def test_key_is_not_a_text_channel(key):
    assert act("key", key) == "deny"


import pytest as _pt


@_pt.mark.parametrize("arg", ["next", "prev", "play", "pause", "toggle", "mute", "unmute", "fullscreen",
                              "seek 10", "seek -10", "speed 1.5", "speed 2"])
def test_media_valid_args_allowed(arg):
    assert check(Command("media", arg)).action == "allow"


@_pt.mark.parametrize("arg", ["evil", "seek 99999", "seek x", "speed 99", "speed 0", "speed -1", "next now"])
def test_media_bad_args_denied(arg):
    assert check(Command("media", arg)).action == "deny"


def test_nav_args():
    for a in ("back", "forward", "reload", "top", "bottom"):
        assert check(Command("nav", a)).action == "allow"
    assert check(Command("nav", "javascript:alert(1)")).action == "deny"
