"""Kuş Bakışı arayüzü: ekranın altında süzülen, canlı logolu panel. Cevaplar logonun altında daktilo gibi yazılır.

Yalnızca standart kütüphane (tkinter). Dış iş parçacıklarından `set()` güvenle çağrılır; çizim ana iş parçacığında yapılır.
"""
from __future__ import annotations

import math
import queue
from dataclasses import dataclass
from typing import Callable

FONT = "Segoe UI"
# Kuzgun çizgisi: koyu lacivert + mercan. Sade, şık, gösterişsiz.
BG, PANEL, INK, DIM = "#0A0F1E", "#111A30", "#F2F5FF", "#7F8BA8"
CORAL = "#FF6F61"
W = 480


@dataclass(frozen=True)
class Style:
    caption: str
    color: str
    glow: str
    speed: float


STYLES = {
    "idle": Style("HAZIR", CORAL, "#5A2E36", 0.6),
    "listening": Style("DİNLİYORUM", "#5EEAD4", "#14675E", 1.6),
    "working": Style("ÇALIŞIYORUM", "#FF9A8B", "#7A3A40", 3.2),
    "confirm": Style("ONAYINIZ GEREKİYOR", "#FFD479", "#7A5A12", 2.0),
    "error": Style("HATA", "#FF4D6D", "#7A1F33", 1.0),
}


def style_for(state: str) -> Style:
    return STYLES.get(state, STYLES["idle"])


def wrap_lines(text: str, width: int) -> list[str]:
    """Kelime bölmeden satırlara ayır (ölçüm karakter sayısıyla)."""
    out: list[str] = []
    for para in text.split("\n"):
        line = ""
        for word in para.split():
            while len(word) > width:                 # uzun yol/adres: kartı taşırmasın
                if line:
                    out.append(line)
                    line = ""
                out.append(word[:width])
                word = word[width:]
            if line and len(line) + 1 + len(word) > width:
                out.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        out.append(line)
    return out


def typewriter_step(shown: int, total: int, burst: int = 2) -> int:
    return min(total, shown + burst)


# Özgün kuş amblemi (kuşbakışı: yukarıdan görünen, kanatları geriye süpürülmüş kuş). 100x100 kutuda.
BIRD_BODY = [(50, 6), (55, 20), (57, 40), (55, 62), (50, 80), (45, 62), (43, 40), (45, 20)]
BIRD_WING_R = [(55, 28), (74, 26), (92, 34), (99, 46), (84, 44), (68, 50), (56, 58)]
BIRD_WING_L = [(45, 28), (26, 26), (8, 34), (1, 46), (16, 44), (32, 50), (44, 58)]
BIRD_TAIL = [(50, 66), (60, 92), (50, 85), (40, 92)]


def bird_points(poly: list[tuple[float, float]], cx: float, cy: float, scale: float, flap: float = 0.0):
    """Amblem noktalarını (flap: -1..1 kanat çırpma) merkeze göre ölçekle."""
    pts = []
    for x, y in poly:
        dx = (x - 50) * scale
        dy = (y - 50) * scale
        dy -= abs(x - 50) * scale * 0.18 * flap   # kanat uçları çırpışta yukarı-aşağı
        pts += [cx + dx, cy + dy]
    return pts


class Overlay:
    def __init__(self, on_submit: Callable[[str], None] | None = None, on_stop: Callable[[], None] | None = None,
                 on_confirm: Callable[[bool], None] | None = None):
        self._q: queue.Queue[tuple[str, str]] = queue.Queue()
        self.on_submit, self.on_stop, self.on_confirm = on_submit, on_stop, on_confirm

    def set(self, state: str, text: str = "") -> None:
        self._q.put((state, text))  # iş parçacığı güvenli

    # ---- Tk ----
    def run(self) -> None:
        import tkinter as tk

        root = tk.Tk()
        root.title("Kuş Bakışı")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        try:
            root.attributes("-alpha", 0.97)
        except tk.TclError:
            pass
        root.configure(bg=BG)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        H = 380
        root.geometry(f"{W}x{H}+{sw // 2 - W // 2}+{sh - H - 70}")

        cv = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
        cv.place(x=0, y=0)
        st = {"state": "idle", "caption": "", "answers": [], "typing": "", "shown": 0, "t": 0.0, "dx": 0, "dy": 0, "focus": False}

        entry = tk.Entry(root, font=(FONT, 11), bg=PANEL, fg=INK, insertbackground=INK, relief="flat", highlightthickness=1,
                         highlightbackground="#1E2A48", highlightcolor="#4DA3FF")
        entry.place(x=24, y=H - 50, width=W - 130, height=32)
        stop_btn = tk.Label(root, text="DUR", font=(FONT, 10, "bold"), bg="#E5484D", fg="white", cursor="hand2")
        stop_btn.place(x=W - 92, y=H - 50, width=68, height=32)
        hint = "Bir şey yaz ya da söyle…"

        def show_hint(_=None):
            if not entry.get() and not st["focus"]:
                entry.insert(0, hint)
                entry.config(fg=DIM)

        def clear_hint(_=None):
            st["focus"] = True
            if entry.get() == hint:
                entry.delete(0, "end")
                entry.config(fg=INK)

        def lose(_=None):
            st["focus"] = False
            show_hint()

        def submit(_=None):
            text = entry.get().strip()
            if text and text != hint and self.on_submit:
                self.on_submit(text)
                self._q.put(("working", text[:60]))
            entry.delete(0, "end")

        def stop(_=None):
            if self.on_stop:
                self.on_stop()
            self._q.put(("idle", "Durduruldu"))

        entry.bind("<FocusIn>", clear_hint)
        entry.bind("<FocusOut>", lose)
        entry.bind("<Return>", submit)
        stop_btn.bind("<Button-1>", stop)
        root.bind("<Escape>", lambda e: stop())
        show_hint()

        def start_drag(e):
            st["dx"], st["dy"] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()

        def drag(e):
            root.geometry(f"+{e.x_root - st['dx']}+{e.y_root - st['dy']}")

        cv.bind("<Button-1>", start_drag)
        cv.bind("<B1-Motion>", drag)

        def quit_app(_=None):
            if self.on_stop:
                self.on_stop()      # çalışan iş varsa önce durdur
            root.destroy()

        close = tk.Label(root, text="✕", font=(FONT, 11), bg=BG, fg=DIM, cursor="hand2")
        close.place(x=W - 30, y=8)
        close.bind("<Button-1>", quit_app)

        def answer(ok: bool):
            if self.on_confirm:
                self.on_confirm(ok)
            yes_btn.place_forget()
            no_btn.place_forget()
            self._q.put(("working", "onaylandı" if ok else "reddedildi"))

        yes_btn = tk.Label(root, text="ONAYLA", font=(FONT, 10, "bold"), bg="#1F9D75", fg="white", cursor="hand2")
        no_btn = tk.Label(root, text="REDDET", font=(FONT, 10, "bold"), bg="#2A3454", fg=INK, cursor="hand2")
        yes_btn.bind("<Button-1>", lambda e: answer(True))
        no_btn.bind("<Button-1>", lambda e: answer(False))
        root.bind("<Return>", lambda e: answer(True) if yes_btn.winfo_ismapped() else None)

        def draw() -> None:
            cv.delete("all")
            s = style_for(st["state"])
            t = st["t"]
            cx, cy, R = W // 2, 94, 42
            # panel çerçevesi
            for i in range(0, H, 5):   # üstten alta yumuşak degrade
                f = i / H
                col = "#%02x%02x%02x" % (int(14 + 6 * (1 - f)), int(20 + 10 * (1 - f)), int(40 + 18 * (1 - f)))
                cv.create_rectangle(0, i, W, i + 5, fill=col, outline="")
            cv.create_rectangle(0, 0, W - 1, H - 1, outline="#1C2744", width=1)
            cv.create_line(30, 1, W - 30, 1, fill=s.color, width=1)
            # parıltı halkaları
            pulse = 0.5 + 0.5 * math.sin(t * s.speed * 2.2)
            for i, k in enumerate((1.7, 1.42, 1.2)):
                r = R * k + pulse * 3 * (3 - i)
                cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=s.glow, width=1 if i else 2)
            cv.create_oval(cx - R, cy - R, cx + R, cy + R, fill="#0C1428", outline=s.color, width=2)
            if st["state"] == "working":     # dönen yay
                a = (t * 240) % 360
                cv.create_arc(cx - R - 7, cy - R - 7, cx + R + 7, cy + R + 7, start=a, extent=110, style="arc", outline=s.color, width=4)
                cv.create_arc(cx - R - 7, cy - R - 7, cx + R + 7, cy + R + 7, start=a + 180, extent=50, style="arc", outline=s.glow, width=4)
            elif st["state"] == "listening":  # ses çubukları
                for i in range(-3, 4):
                    h = 4 + 10 * abs(math.sin(t * 6 + i)) * (1 - abs(i) / 4)
                    x = cx + i * 9
                    cv.create_line(x, cy + R + 14 - h, x, cy + R + 14 + h, fill=s.color, width=3, capstyle="round")
            flap = math.sin(t * s.speed * 3.0) * (0.9 if st["state"] != "idle" else 0.35)
            for poly, fill in ((BIRD_WING_L, s.color), (BIRD_WING_R, s.color), (BIRD_TAIL, s.glow), (BIRD_BODY, "#F4F8FF")):
                cv.create_polygon(bird_points(poly, cx, cy, 0.68, flap), fill=fill, outline="", smooth=poly is not BIRD_TAIL)
            cv.create_text(W // 2, cy + R + 36, text="K U Ş   B A K I Ş I", fill=INK, font=(FONT, 11, "bold"))
            cv.create_text(W // 2, cy + R + 52, text=st["caption"] or s.caption, fill=s.color, font=(FONT, 8, "bold"), width=W - 60)
            # cevaplar (eskiler soluk)
            y = cy + R + 74
            rows = []
            for i, a in enumerate(st["answers"][-3:]):
                last = i == len(st["answers"][-3:]) - 1
                txt = a if not last else st["typing"][: st["shown"]]
                for ln in wrap_lines(txt, 52):
                    rows.append((ln, INK if last else DIM))
            for ln, col in rows[-3:]:
                cv.create_text(28, y, text=ln, anchor="nw", fill=col, font=(FONT, 11))
                y += 19
            cv.create_line(24, H - 60, W - 24, H - 60, fill="#16203A")

        def poll() -> None:
            while True:
                try:
                    state, text = self._q.get_nowait()
                except queue.Empty:
                    break
                st["state"] = state
                if state == "confirm":
                    yes_btn.place(x=24, y=H - 96, width=110, height=28)
                    no_btn.place(x=142, y=H - 96, width=110, height=28)
                elif yes_btn.winfo_ismapped():
                    yes_btn.place_forget()
                    no_btn.place_forget()
                if state == "idle" and text:
                    st["answers"].append(text)
                    st["typing"], st["shown"] = text, 0
                    st["caption"] = ""
                elif state in ("working", "listening", "confirm", "error"):
                    st["caption"] = text[:70].upper() if state == "working" else (style_for(state).caption)
                    if state in ("confirm", "error") and text:
                        st["answers"].append(text)
                        st["typing"], st["shown"] = text, 0
            if st["shown"] < len(st["typing"]):
                st["shown"] = typewriter_step(st["shown"], len(st["typing"]))
            st["t"] += 0.033
            draw()
            root.after(33, poll)

        poll()
        root.mainloop()
