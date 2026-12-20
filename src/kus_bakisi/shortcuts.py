"""Uygulamaya özgü, sınırları belli UIA hedefleri."""
from .textnorm import normalize

_APPS = {
    "notepad": ("notepad.exe",),
    "explorer": ("explorer.exe",),
    "settings": ("systemsettings.exe",),
    "calculator": ("calculatorapp.exe", "calculator.exe", "calc.exe"),
    "paint": ("mspaint.exe",),
}
_HOSTED = {"settings": {"ayarlar", "settings"}, "calculator": {"hesap makinesi", "calculator"}}
TARGETS = {
    "notepad.editor": ({"Document", "Edit"}, set()),
    "explorer.downloads": ({"TreeItem"}, {"indirilenler", "downloads"}),
    "explorer.documents": ({"TreeItem"}, {"belgeler", "documents"}),
    "settings.system": ({"ListItem", "Button", "Hyperlink", "TreeItem"}, {"sistem", "system"}),
    "calculator.history": ({"Button", "TabItem"}, {"geçmiş", "geçmişi göster", "history", "show history"}),
    "paint.brushes": ({"Button", "SplitButton", "MenuItem"}, {"fırçalar", "brushes"}),
}
PHRASES = {
    "indirilenler git": "explorer.downloads", "indirilenlere git": "explorer.downloads",
    "indirilenleri aç": "explorer.downloads", "indirilenler klasörünü aç": "explorer.downloads",
    "belgelerime git": "explorer.documents", "belgeleri aç": "explorer.documents",
    "sisteme git": "settings.system", "sistem ayarlarını aç": "settings.system",
    "geçmişi göster": "calculator.history", "fırçaları aç": "paint.brushes",
}


def same_app(action: str, window: tuple[int, str, str] | None) -> bool:
    if not window or not window[0] or action not in TARGETS:
        return False
    _, title, exe = window
    app = action.split(".")[0]
    return exe.lower() in _APPS[app] or (exe.lower() == "applicationframehost.exe"
                                       and normalize(title) in _HOSTED.get(app, set()))


def matches(action: str, kind: str, label: str) -> bool:
    types, labels = TARGETS[action]
    return kind in types and (not labels or normalize(label) in labels)
