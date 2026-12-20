"""Skydive tarzı HUD: masaüstünün üstünde yüzen logo + altında cevap yazısı. Sohbet penceresi DEĞİL.

- Çerçevesiz, her zaman üstte; Windows'ta arka plan rengi şeffaf yapılır (`-transparentcolor`), yani
  yalnızca logo ve cevap kartı görünür, geri kalanı masaüstü/uygulama görünür kalır.
- Yalnızca düz, dolu şekiller çizilir (kenar yumuşatma/yarı saydamlığa güvenilmez) → her zeminde okunur.
- Cevap kartı yazı bitince birkaç saniye sonra kendiliğinden kaybolur; yazı kutusu yalnızca logoya
  tıklayınca ya da bir tuşa basınca açılır (ses esas yoldur).
Yalnızca standart kütüphane (tkinter). `set()` her iş parçacığından güvenle çağrılır.
"""
from __future__ import annotations

import math
import queue
import time
from typing import Callable

from .ui import (BIRD_BODY, BIRD_TAIL, BIRD_WING_L, BIRD_WING_R, DIM, FONT, INK, bird_points, style_for,
                 typewriter_step, wrap_lines)

KEY = "#010203"          # şeffaf yapılan anahtar renk (arayüzde başka hiçbir yerde kullanılmaz)
CARD, CARD_LINE = "#0E1426", "#26304D"
W, H = 520, 430
MAX_LINES, WRAP = 6, 46
HIDE_AFTER = 14.0        # sn: cevap bittikten sonra kart kaybolur


def visible_tail(lines: list[str], n: int = MAX_LINES) -> list[str]:
    """Uzun cevapta son n satırı göster (kart taşmasın)."""
    return lines[-n:] if len(lines) > n else lines


def card_height(n_lines: int) -> int:
    return 28 + 22 * max(1, min(n_lines, MAX_LINES))


def should_hide(now: float, finished_at: float | None, state: str) -> bool:
    return state == "idle" and finished_at is not None and now - finished_at > HIDE_AFTER


class HudOverlay:
    def __init__(self, on_submit: Callable[[str], None] | None = None, on_stop: Callable[[], None] | None = None,
                 on_confirm: Callable[[bool], None] | None = None):
        self.on_submit, self.on_stop, self.on_confirm = on_submit, on_stop, on_confirm
        self._q: queue.Queue = queue.Queue()

    def set(self, state: str, text: str = "") -> None:
        self._q.put((state, text))

    def run(self) -> None:
        import tkinter as tk

        root = tk.Tk()
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        try:
            root.attributes("-transparentcolor", KEY)      # Windows
        except tk.TclError:
            pass
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        root.geometry(f"{W}x{H}+{(sw - W) // 2}+{max(0, sh - H - 60)}")
        root.configure(bg=KEY)
        cv = tk.Canvas(root, width=W, height=H, bg=KEY, highlightthickness=0)
        cv.pack()

        entry = tk.Entry(root, font=(FONT, 12), bg=CARD, fg=INK, insertbackground=INK, relief="flat",
                         highlightthickness=1, highlightbackground=CARD_LINE, highlightcolor="#FF6F61")
        st = {"state": "idle", "text": "", "shown": 0, "t0": time.time(), "done_at": None, "typing": False}
        drag = {}

        def show_entry(_=None):
            st["typing"] = True
            entry.place(x=70, y=H - 44, width=W - 140, height=32)
            entry.focus_force()

        def hide_entry():
            st["typing"] = False
            entry.place_forget()

        def submit(_=None):
            v = entry.get().strip()
            entry.delete(0, "end")
            hide_entry()
            if v and self.on_submit:
                self.on_submit(v)

        def stop(_=None):
            if self.on_stop:
                self.on_stop()

        def quit_app(_=None):
            stop()
            root.destroy()

        def answer(ok: bool):
            if self.on_confirm:
                self.on_confirm(ok)
            st["state"] = "working"

        entry.bind("<Return>", submit)
        entry.bind("<Escape>", lambda e: hide_entry())
        root.bind("<Escape>", lambda e: stop())
        root.bind("<Key>", lambda e: show_entry() if not st["typing"] and e.char and e.char.isprintable() and e.char != " " else None)
        root.bind("<Control-q>", quit_app)

        def rrect(x1, y1, x2, y2, r, **kw):
            pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
            return cv.create_polygon(pts, smooth=True, **kw)

        def btn(x1, y1, x2, y2, label, fill, fg, cb):
            tag = f"b{x1}"
            rrect(x1, y1, x2, y2, 10, fill=fill, outline="", tags=tag)
            cv.create_text((x1 + x2) // 2, (y1 + y2) // 2, text=label, fill=fg, font=(FONT, 10, "bold"), tags=tag)
            cv.tag_bind(tag, "<Button-1>", lambda e: cb())

        def on_press(e):
            drag["x"], drag["y"] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()

        def on_move(e):
            if drag:
                root.geometry(f"+{e.x_root - drag['x']}+{e.y_root - drag['y']}")

        def draw():
            now = time.time()
            try:
                while True:
                    state, text = self._q.get_nowait()
                    st["state"] = state
                    if state == "idle" and text:
                        st.update(text=text, shown=0, done_at=None)
                    elif state in ("error", "confirm") and text:
                        st.update(text=text, shown=len(text), done_at=None)
                    elif state in ("listening", "working") and text:
                        st.update(text=text, shown=len(text), done_at=None)
                    elif state == "listening":
                        st.update(text="", shown=0)
            except queue.Empty:
                pass
            s = style_for(st["state"])
            t = now - st["t0"]
            cv.delete("all")
            cx, cy = W // 2, 78
            # --- logo rozeti: koyu dolu daire + renkli halka ---
            pulse = 3 * math.sin(t * s.speed * 2)
            cv.create_oval(cx - 66 - pulse, cy - 66 - pulse, cx + 66 + pulse, cy + 66 + pulse, outline=s.glow, width=2)
            cv.create_oval(cx - 56, cy - 56, cx + 56, cy + 56, fill=CARD, outline=s.color, width=3, tags="orb")
            if st["state"] == "working":
                cv.create_arc(cx - 62, cy - 62, cx + 62, cy + 62, start=-t * 280 % 360, extent=95, style="arc", outline=s.color, width=4)
                cv.create_arc(cx - 70, cy - 70, cx + 70, cy + 70, start=t * 170 % 360, extent=50, style="arc", outline=s.glow, width=3)
            if st["state"] == "listening":
                for k in range(28):
                    a = k / 28 * math.tau
                    h = 4 + (math.sin(t * 7 + k * 1.3) * 0.5 + 0.5) * 12
                    cv.create_line(cx + math.cos(a) * 62, cy + math.sin(a) * 62, cx + math.cos(a) * (62 + h), cy + math.sin(a) * (62 + h),
                                   fill=s.color, width=2)
            flap = math.sin(t * (7 if st["state"] == "working" else 1.8)) * (0.9 if st["state"] == "working" else 0.4)
            for poly in (BIRD_WING_R, BIRD_WING_L, BIRD_BODY, BIRD_TAIL):
                cv.create_polygon(bird_points(poly, cx, cy + 2, 0.62, flap), fill=s.color, outline="")
            cv.create_text(cx, cy + 88, text="  ".join(s.caption), fill=s.color, font=(FONT, 9, "bold"))
            # --- cevap kartı ---
            text = st["text"]
            show_card = bool(text) and not should_hide(now, st["done_at"], st["state"])
            y = cy + 108
            if show_card:
                if st["shown"] < len(text):
                    st["shown"] = typewriter_step(st["shown"], len(text), 3)
                    if st["shown"] >= len(text):
                        st["done_at"] = now
                elif st["done_at"] is None:
                    st["done_at"] = now
                lines = visible_tail(wrap_lines(text[:st["shown"]], WRAP))
                ch = card_height(len(lines))
                rrect(30, y, W - 30, y + ch, 16, fill=CARD, outline=CARD_LINE)
                for i, ln in enumerate(lines):
                    cv.create_text(W // 2, y + 24 + 22 * i, text=ln, fill=INK, font=(FONT, 12), anchor="center")
                y += ch + 10
            if st["state"] == "confirm":
                btn(W // 2 - 128, y, W // 2 - 8, y + 32, "ONAYLA", "#1F9D75", "white", lambda: answer(True))
                btn(W // 2 + 8, y, W // 2 + 128, y + 32, "REDDET", "#2A3454", INK, lambda: answer(False))
            elif st["state"] in ("working", "listening"):
                btn(W // 2 - 40, y, W // 2 + 40, y + 28, "DUR", "#E5484D", "white", stop)
            if not st["typing"] and not text and st["state"] == "idle":
                cv.create_text(W // 2, cy + 112, text="logoya tıkla ya da konuş", fill=DIM, font=(FONT, 9))
            cv.tag_bind("orb", "<Button-1>", lambda e: show_entry())
            root.after(33, draw)

        cv.bind("<ButtonPress-3>", on_press)       # sağ tık sürükle: taşı
        cv.bind("<B3-Motion>", on_move)
        cv.bind("<Double-Button-3>", quit_app)
        draw()
        root.mainloop()
