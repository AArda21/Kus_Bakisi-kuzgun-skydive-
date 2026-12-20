"""Küçük durum şeridi (her zaman üstte)."""
from __future__ import annotations

import queue

LABELS = {"idle": "Hazır", "listening": "Dinliyor", "working": "Çalışıyor", "confirm": "Onay", "error": "Hata"}
MAX_LEN = 80


def format_strip(state: str, text: str = "") -> str:
    if state not in LABELS:
        raise ValueError(f"bilinmeyen durum: {state}")
    out = f"{LABELS[state]}: {text}" if text else LABELS[state]
    return out if len(out) <= MAX_LEN else out[: MAX_LEN - 1] + "…"


class StatusStrip:
    def __init__(self) -> None:
        self._q: queue.Queue[str] = queue.Queue()

    def set(self, state: str, text: str = "") -> None:
        self._q.put(format_strip(state, text))  # iş parçacığı güvenli

    def run(self) -> None:
        """Ana iş parçacığında çağrılır (Tk bunu ister); pencere kapanana kadar bloklar."""
        import tkinter as tk
        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-alpha", 0.92)
        label = tk.Label(root, text=LABELS["idle"], font=("Segoe UI", 12), bg="#111111", fg="#eeeeee", padx=14, pady=6)
        label.pack()
        root.geometry(f"+{root.winfo_screenwidth() // 2 - 200}+{root.winfo_screenheight() - 90}")

        def poll() -> None:
            last = None
            while True:
                try:
                    last = self._q.get_nowait()
                except queue.Empty:
                    break
            if last is not None:
                label.config(text=last)
            root.after(50, poll)

        poll()
        root.mainloop()
