from kus_bakisi.textnorm import tr_lower, normalize


def test_tr_lower():
    assert tr_lower("GİT") == "git"
    assert tr_lower("IŞIK") == "ışık"


def test_normalize():
    assert normalize("Google'a git!") == "google git"
    assert normalize("  Aç,   ") == "aç"
