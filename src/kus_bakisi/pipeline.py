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
MAX_LOOK_STEPS = 8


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
        self._task = text
        steps: list[tuple[Command, StepResult]] = []
        notes: list[str] = []
        cmds = self.router(text)
        if cmds is not None:
            source = "router"
            outcome = "ok"
            for c in cmds:
                outcome = await self._step(c, confirm, steps, notes)
                if outcome == "denied":   # kullanıcının kendi cümlesinden gelen komutta atla, devam et
                    outcome = "ok"
                    continue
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
        pre = getattr(self.dispatcher, "preflight", None)
        if d.action == "allow" and pre is not None:
            d = await pre(cmd)
        if d.action == "deny":
            notes.append(f"Atlandı ({cmd.verb}): {d.reason}.")
            steps.append((cmd, StepResult(False, d.reason)))
            return "denied"
        if d.action == "confirm":
            self._emit("confirm", d.reason)
            if not await confirm(d.reason):
                notes.append("Onay verilmedi, durdu.")
                steps.append((cmd, StepResult(False, "onaylanmadı")))
                return "declined"
            if pre is not None:  # onay beklenirken odak/hedef değişmiş olabilir: yeniden doğrula
                d2 = await pre(cmd)
                if d2.action == "deny":
                    notes.append(f"Atlandı ({cmd.verb}): {d2.reason}.")
                    steps.append((cmd, StepResult(False, d2.reason)))
                    return "denied"
        if cmd.verb == "done":
            return "done"
        self._emit("working", format_command(cmd))
        if cmd.verb == "look":
            return await self._look(confirm, steps, notes)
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

    async def _look(self, confirm: Confirm, steps, notes) -> str:
        """Ekrana bak: her turda güncel ekran görüntüsü + öğe listesi → görüntü modeli → yalnızca İLK komut çalışır,
        sonra yeniden gözlenir (en çok 8 tur). `done` bitirir; boş yanıt başarı sayılmaz."""
        v = self.vision
        if v is None or not getattr(v, "enabled", False) or not self.screenshot_fn:
            notes.append("Ekran görme kapalı: KUS_VISION=1 ve Groq/NVIDIA anahtarı gerekir.")
            steps.append((Command("look"), StepResult(False, "ekran görme kapalı, KUS_VISION=1 gerekir")))
            return "failed"
        for _ in range(MAX_LOOK_STEPS):
            if self._stop.is_set():
                return "stopped"
            try:
                png = await self.screenshot_fn()
            except Exception:  # noqa: BLE001
                notes.append("Ekran görüntüsü alınamadı.")
                steps.append((Command("look"), StepResult(False, "ekran görüntüsü alınamadı")))
                return "failed"
            extra = ""
            try:
                extra = (await self.dispatcher.run(Command("list_controls"))).observation
            except Exception:  # noqa: BLE001
                pass
            cmds = [c for c in await v.suggest(getattr(self, "_task", ""), png, extra=extra) if c.verb != "look"]
            if not cmds:
                notes.append("Ekrandan yapılacak bir adım çıkaramadım.")
                steps.append((Command("look"), StepResult(False, "model adım önermedi")))
                return "failed"
            if cmds[0].verb == "done":
                steps.append((Command("look"), StepResult(True)))
                return "ok"
            outcome = await self._step(cmds[0], confirm, steps, notes)
            if outcome != "ok":
                return outcome
        notes.append(f"Ekran turu sınırına ({MAX_LOOK_STEPS}) ulaşıldı.")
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
                    if outcome in ("stopped", "declined", "done", "denied"):
                        return outcome
                    res = steps[-1][1]
                    if outcome == "failed" and cmd.verb == "look":
                        return "failed"   # ekran turu başarısızsa aynı işi yeniden planlayıp tekrar döndürme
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
