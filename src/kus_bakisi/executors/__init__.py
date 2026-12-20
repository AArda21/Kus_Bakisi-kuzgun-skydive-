"""Yürütücüler: komutları gerçekten çalıştırır."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from ..commands import Command


@dataclass(frozen=True)
class StepResult:
    ok: bool
    detail: str = ""


class Executor(Protocol):
    async def run(self, cmd: Command) -> StepResult: ...
