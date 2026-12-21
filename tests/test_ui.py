import os
import shutil
import subprocess
import sys

import pytest

from kus_bakisi import ui


def test_styles_and_helpers():
    assert ui.style_for("working").caption == "ÇALIŞIYORUM" and ui.style_for("???").caption == "HAZIR"
    assert set(ui.STYLES) == {"idle", "listening", "working", "confirm", "error"}
    assert ui.wrap_lines("bir iki üç dört beş altı", 10) == ["bir iki üç", "dört beş", "altı"]
    assert ui.wrap_lines("uzunbirkelimedir", 5) == ["uzunb", "irkel", "imedi", "r"]
    assert ui.typewriter_step(0, 10) == 2 and ui.typewriter_step(9, 10) == 10
    pts = ui.bird_points(ui.BIRD_BODY, 100, 100, 1.0)
    assert len(pts) == 2 * len(ui.BIRD_BODY) and all(isinstance(x, float) for x in pts)


def test_overlay_queue_is_thread_safe_and_ordered():
    o = ui.Overlay()
    o.set("listening")
    o.set("idle", "tamam")
    assert [o._q.get_nowait(), o._q.get_nowait()] == [("listening", ""), ("idle", "tamam")]


@pytest.mark.skipif(not (shutil.which("xvfb-run") and shutil.which("python3.12")), reason="xvfb/tkinter yok")
def test_overlay_renders_under_xvfb(tmp_path):
    code = ("import sys, threading, time; sys.path.insert(0, 'src')\nfrom kus_bakisi.ui import Overlay\n"
            "o = Overlay(on_confirm=lambda ok: None)\n"
            "threading.Thread(target=lambda: (time.sleep(.4), o.set('confirm', 'Ayarlar açılacak'), time.sleep(.6)), daemon=True).start()\n"
            "import tkinter as tk\nm = tk.Tk.mainloop\n"
            "tk.Tk.mainloop = lambda self, *a: (self.after(1500, self.destroy), m(self, *a))\n"
            "o.run(); print('OK')\n")
    r = subprocess.run(["xvfb-run", "-a", "python3.12", "-c", code], capture_output=True, text=True, timeout=60, cwd=os.getcwd())
    if "No module named 'tkinter'" in r.stderr:
        pytest.skip("tkinter yok")
    assert "OK" in r.stdout, r.stderr[-500:]


def test_wrap_breaks_very_long_words():
    from kus_bakisi.ui import wrap_lines
    lines = wrap_lines("Model dosyalari eksik: " + "C:\\Users\\" + "x" * 90, 30)
    assert all(len(l) <= 30 for l in lines) and len(lines) >= 4
