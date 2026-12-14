from vibeflow.adapters import (
    FakeExecutor,
    FakeProvider,
    FakeRuntime,
    LocalRuntime,
    Provider,
    TaskRef,
    default_executor,
)


def test_fakes_are_explicit_and_do_not_echo_input() -> None:
    runtime: LocalRuntime = FakeRuntime()
    provider: Provider = FakeProvider()
    assert not runtime.available()
    assert FakeRuntime(ready=True).available()
    for project in ("a", "b"):
        assert provider.generate(TaskRef(project, "1"), "private") == "simulated"


def test_default_denies_even_after_simulation() -> None:
    task = TaskRef("a", "1")
    assert FakeExecutor(simulate=True).execute(task) == "simulated"
    assert default_executor().execute(task) == "denied"
