import os
import shutil
import subprocess

import pytest

from kus_bakisi import hud


def test_visible_tail_and_height():
    assert hud.visible_tail(list("abcdefghij"), 3) == ["h", "i", "j"]
    assert hud.visible_tail(["a"]) == ["a"]
    assert hud.card_height(1) < hud.card_height(4) <= hud.card_height(99)


def test_should_hide_only_when_idle_and_old():
    assert not hud.should_hide(100.0, None, "idle")
    assert not hud.should_hide(100.0, 95.0, "idle")
    assert hud.should_hide(100.0, 80.0, "idle")
    assert not hud.should_hide(100.0, 80.0, "working")      # çalışırken kart kaybolmaz


def test_set_queue_order():
    o = hud.HudOverlay()
    o.set("working", "x")
    o.set("idle", "bitti")
    assert [o._q.get_nowait(), o._q.get_nowait()] == [("working", "x"), ("idle", "bitti")]


@pytest.mark.skipif(not (shutil.which("xvfb-run") and shutil.which("python3.12")), reason="xvfb/tkinter yok")
def test_hud_renders_under_xvfb():
    code = ("import sys, threading, time; sys.path.insert(0, 'src')\nfrom kus_bakisi.hud import HudOverlay\n"
            "o = HudOverlay()\nthreading.Thread(target=lambda: (time.sleep(.3), o.set('confirm', 'Onay?')), daemon=True).start()\n"
            "import tkinter as tk\nm = tk.Tk.mainloop\ntk.Tk.mainloop = lambda s, *a: (s.after(1200, s.destroy), m(s, *a))\n"
            "o.run(); print('OK')\n")
    r = subprocess.run(["xvfb-run", "-a", "python3.12", "-c", code], capture_output=True, text=True, timeout=60, cwd=os.getcwd())
    if "No module named 'tkinter'" in r.stderr:
        pytest.skip("tkinter yok")
    assert "OK" in r.stdout, r.stderr[-400:]
