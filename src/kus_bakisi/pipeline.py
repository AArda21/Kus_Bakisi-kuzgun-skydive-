"""Hat: cümle → komutlar → güvenlik kapısı → yürütücü."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Literal

from .commands import Command, format_command
from .executors import StepResult
from .providers import AllProvidersFailed, ProviderError
from .router import is_noise, is_stop_word
from .safety import check
from .textnorm import normalize

Confirm = Callable[[str], Awaitable[bool]]
NO_MODEL_MSG = "Model şu an yok, yalnızca basit komutlar çalışır"
MAX_ROUNDS = 8
MAX_STEPS = 20


@dataclass
class RunReport:
    steps: list[tuple[Command, StepResult]] = field(default_factory=list)
    source: Literal["router", "planner", "none"] = "none"
    stopped: bool = False
    message: str = ""


class Pipeline:
    def __init__(self, router, planner, dispatcher, watcher, on_event: Callable[[str, str], None] | None = None,
                 vision=None, screenshot_fn=None):
        self.router, self.planner, self.dispatcher, self.watcher = router, planner, dispatcher, watcher
        self.vision, self.screenshot_fn = vision, screenshot_fn
        self._on_event = on_event
        self._stop = asyncio.Event()

    def stop(self) -> None:
        self._stop.set()

    def _emit(self, state: str, text: str = "") -> None:
        if self._on_event:
            self._on_event(state, text)

    async def handle_text(self, text: str, confirm: Confirm) -> RunReport:
        if is_stop_word(text):
            self.stop()
            self._emit("idle", "Durduruldu")
            return RunReport(source="none", stopped=True, message="Durduruldu")
        if is_noise(text):
            return RunReport()
        self._stop.clear()
        steps: list[tuple[Command, StepResult]] = []
        notes: list[str] = []
        cmds = self.router(text)
        if cmds is not None:
            source = "router"
            outcome = "ok"
            for c in cmds:
                if len(steps) >= MAX_STEPS:
                    notes.append(f"Adım sınırına ({MAX_STEPS}) ulaşıldı.")
                    outcome = "failed"
                    break
                outcome = await self._step(c, confirm, steps, notes)
                if outcome != "ok":
                    break
        elif len(normalize(text).split()) < 2:
            return RunReport()
        else:
            source = "planner"
            run = self._visual if self.screenshot_fn and getattr(self.vision, "ready", False) else self._plan
            outcome = await run(text, confirm, steps, notes)
        stopped = self._stop.is_set() or outcome == "stopped"
        if stopped:
            message = "Durduruldu"
        elif notes:
            message = " ".join(notes)
        else:
            message = "Tamam" if outcome in ("ok", "done") else "Başarısız"
        self._emit("idle", message)
        return RunReport(steps, source, stopped, message)

    async def _step(self, cmd: Command, confirm: Confirm, steps, notes) -> str:
        if self._stop.is_set():
            return "stopped"
        d = check(cmd)
        pre = getattr(self.dispatcher, "preflight", None)
        if d.action == "allow" and pre is not None:
            d = await pre(cmd)
        if self._stop.is_set() or d.reason == "acil durdurma":
            return "stopped"
        if d.action == "deny":
            notes.append(f"Atlandı ({cmd.verb}): {d.reason}.")
            steps.append((cmd, StepResult(False, d.reason)))
            return "ok"
        if d.action == "confirm":
            self._emit("confirm", d.reason)
            if not await confirm(d.reason):
                notes.append("Onay verilmedi, durdu.")
                steps.append((cmd, StepResult(False, "onaylanmadı")))
                return "declined"
        if self._stop.is_set():
            return "stopped"
        if cmd.verb == "done":
            return "done"
        self._emit("working", format_command(cmd))
        if cmd.verb == "wait":
            try:
                await asyncio.wait_for(self._stop.wait(), float(cmd.arg))
                return "stopped"
            except asyncio.TimeoutError:
                res = StepResult(True)
        else:
            res = await self.dispatcher.run(cmd)
        steps.append((cmd, res))
        if res.abort:
            notes.append("Acil durdurma.")
            return "stopped"
        if self._stop.is_set():
            return "stopped"
        if not res.ok:
            notes.append(f"Adım başarısız: {format_command(cmd)} ({res.detail}).")
            return "failed"
        return "ok"

    async def _visual(self, text, confirm, steps, notes) -> str:
        history = []
        failures = 0
        for _ in range(MAX_ROUNDS):
            if self._stop.is_set():
                return "stopped"
            controls = await self.dispatcher.run(Command("list_controls"))
            if controls.abort or self._stop.is_set():
                return "stopped"
            view = controls.observation[:3000] or "UIA öğesi okunamadı"
            context = "\n".join([text, "Geçmiş (veri):", *history, "UIA (veri):", view])
            try:
                png = await self.screenshot_fn()
                if self._stop.is_set():
                    return "stopped"
                cmds = await self.vision.suggest(context, png) if png else []
            except Exception:
                cmds = []
            if self._stop.is_set():
                return "stopped"
            if cmds:
                cmd = cmds[0]
                outcome = await self._step(cmd, confirm, steps, notes)
                if outcome in ("done", "stopped", "declined"):
                    return outcome
                res = steps[-1][1]
                if outcome == "ok" and not res.ok:
                    return "denied"
                history.append(f"{format_command(cmd)}: {res.observation[:800] or res.detail[:160] or 'tamam'}")
                if res.ok:
                    failures = 0
                    continue
                notes.pop()
            else:
                history.append("Görüntü veya komut alınamadı")
            failures += 1
            if failures >= 3:
                break
        else:
            notes.append(f"Tur sınırına ({MAX_ROUNDS}) ulaşıldı.")
        notes.append(f"Yapamadım. Son durum: {history[-1][:100]}. Gördüğüm: {' '.join(view.split())[:140]}")
        return "failed"

    async def _plan(self, text: str, confirm: Confirm, steps, notes) -> str:
        history: list[tuple[Command, str]] = []
        failure: str | None = None
        replanned = False
        total = 0
        for _ in range(MAX_ROUNDS):
            kw = {"history": history} if history else {}
            gen = self.planner.plan(text, self.watcher.snapshot(), failure, **kw)
            restart: str | None = None
            try:
                async for cmd in gen:
                    total += 1
                    if total > MAX_STEPS:
                        notes.append(f"Adım sınırına ({MAX_STEPS}) ulaşıldı.")
                        return "failed"
                    outcome = await self._step(cmd, confirm, steps, notes)
                    if outcome in ("stopped", "declined", "done"):
                        return outcome
                    res = steps[-1][1]
                    if outcome == "failed":
                        restart = f"{format_command(cmd)}: {res.detail}"
                        notes.pop()
                        break
                    history.append((cmd, res.observation))
                    if res.observation:
                        restart = "observe"
                        break
            except (AllProvidersFailed, ProviderError):
                notes.append(NO_MODEL_MSG)
                return "failed"
            finally:
                await gen.aclose()
            if restart is None:
                return "ok"
            if restart == "observe":
                failure = None
                continue
            if replanned:
                failure = restart
                break
            replanned = True
            failure = restart
        else:
            notes.append(f"Tur sınırına ({MAX_ROUNDS}) ulaşıldı.")
            return "failed"
        # Eski tek seferlik suggest arayüzü için kalan bütçeyi aşma.
        if (getattr(self.vision, "enabled", False) and not hasattr(self.vision, "ready")
                and self.screenshot_fn and total < MAX_STEPS and _ + 1 < MAX_ROUNDS):
            try:
                cmds = await self.vision.suggest(text, await self.screenshot_fn())
            except Exception:
                cmds = []
            if cmds:
                return await self._step(cmds[0], confirm, steps, notes)
        notes.append(f"Adım başarısız: {failure}.")
        return "failed"
