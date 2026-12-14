"""M0 simulation only. No model, filesystem, network or process access."""

from dataclasses import dataclass
from typing import Literal, Protocol


@dataclass(frozen=True)
class TaskRef:
    project_id: str
    task_id: str


class LocalRuntime(Protocol):
    def available(self) -> bool: ...


class Provider(Protocol):
    def generate(self, task: TaskRef, prompt: str) -> str: ...


class Executor(Protocol):
    def execute(self, task: TaskRef) -> Literal["denied", "simulated"]: ...


@dataclass(frozen=True)
class FakeRuntime:
    ready: bool = False

    def available(self) -> bool:
        return self.ready


class FakeProvider:
    def generate(self, task: TaskRef, prompt: str) -> str:
        return "simulated"


@dataclass(frozen=True)
class FakeExecutor:
    simulate: bool = False

    def execute(self, task: TaskRef) -> Literal["denied", "simulated"]:
        return "simulated" if self.simulate else "denied"


def default_executor() -> Executor:
    return FakeExecutor()
