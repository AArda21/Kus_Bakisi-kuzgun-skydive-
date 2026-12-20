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
                outcome = await self._step(c, confirm, steps, notes)
                if outcome != "ok":
                    break
        elif len(normalize(text).split()) < 2:
            return RunReport()
        else:
            source = "planner"
            outcome = await self._plan(text, confirm, steps, notes)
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
        if self._stop.is_set():
            return "stopped"
        if not res.ok:
            notes.append(f"Adım başarısız: {format_command(cmd)} ({res.detail}).")
            return "failed"
        return "ok"

    async def _plan(self, text: str, confirm: Confirm, steps, notes) -> str:
        failure: str | None = None
        for _ in range(2):  # ilk plan + en çok bir yeniden planlama
            gen = self.planner.plan(text, self.watcher.snapshot(), failure)
            failed: str | None = None
            try:
                async for cmd in gen:
                    outcome = await self._step(cmd, confirm, steps, notes)
                    if outcome in ("stopped", "declined"):
                        return outcome
                    if outcome == "done":
                        return "done"
                    if outcome == "failed":
                        failed = f"{format_command(cmd)}: {steps[-1][1].detail}"
                        notes.pop()
                        break
            except (AllProvidersFailed, ProviderError):
                notes.append(NO_MODEL_MSG)
                return "failed"
            finally:
                await gen.aclose()
            if failed is None:
                return "ok"
            failure = failed
        if self.vision is not None and getattr(self.vision, "enabled", False) and self.screenshot_fn:
            try:
                cmds = await self.vision.suggest(text, await self.screenshot_fn())
            except Exception:  # noqa: BLE001 - ekran görüntüsü alınamazsa yedek atlanır
                cmds = []
            if cmds:
                for c in cmds:
                    outcome = await self._step(c, confirm, steps, notes)
                    if outcome != "ok":
                        return "done" if outcome == "done" else outcome
                return "ok"
        notes.append(f"Adım başarısız: {failure}.")
        return "failed"
