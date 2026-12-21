"""The view door's ``RewindStore`` composes the store and wakes its listeners only on a write that lands.

ASU-07, ASU-08, DD-679, WRS-03, WRS-04, WRS-08, DD-775, DD-777.
"""

import asyncio
from collections.abc import Mapping, Sequence

import pytest
from aurelius_atlas_core.entity_documents import LinkedKind, LinkedWrite, WriteResult
from aurelius_atlas_core.entity_store import EntityChange, EntityStore, TaskChange, WriteStore
from aurelius_atlas_core.stored_entity import StoredEntity
from aurelius_atlas_core.stored_task import StoredTask
from aurelius_atlas_core.testing.memory import MemoryEntityDocuments
from aurelius_atlas_core.typedef_document import DocumentVersion
from aurelius_atlas_core.view_mutation import RewindStore
from test__entity_store import Clock, new, registry

R = "aurelius_atlas_core.view_mutation.RewindStore"
S = "aurelius_atlas_core.entity_store.EntityStore"


def store() -> EntityStore:
    """A store over the in-memory documents (WRS-02: no server)."""
    return EntityStore(registry(), MemoryEntityDocuments(), clock=Clock())


def task() -> StoredTask:
    """A new propagation task, as a write records one (TSK-02)."""
    return StoredTask(guid="task-1", type="PROPAGATION")


@pytest.mark.covers(f"{R}.write", f"{R}.flush", rules=["ASU-07", "ASU-08", "WRS-03", "WRS-04"])
async def test__a_write_wakes_the_listeners_only_when_the_wrapper_is_flushed() -> None:
    """The wrapper is built on the store contract and shares its listeners by name, but it holds back the wake
    until ``flush`` - and then the real store's workers hear it, including one hooked on later (WRS-08).
    """  # noqa: D205 - one sentence
    real = store()
    heard: list[str] = []
    real.write_listeners.append(lambda: heard.append("early"))
    rewind = RewindStore(real)
    real.write_listeners.append(lambda: heard.append("late"))

    assert isinstance(rewind, WriteStore)
    assert not isinstance(rewind, EntityStore)  # it composes one, it is not one (WRS-03)
    assert rewind.documents is real.documents

    await rewind.write([EntityChange(new(rewind, qualifiedName="t"))])
    assert heard == []  # nothing wakes while the apply is open (WRS-08)

    rewind.flush()
    assert heard == ["early", "late"]
    assert rewind.write_listeners == real.write_listeners
    assert rewind.task_listeners == real.task_listeners


@pytest.mark.covers(f"{R}.write", f"{R}.flush", rules=["WRS-08"])
@pytest.mark.parametrize("notify", [True, False])
async def test__the_wrapper_holds_back_both_notification_arguments(*, notify: bool) -> None:
    """The protocol's notification argument never bypasses the wrapper's flush boundary."""
    real = store()
    heard: list[str] = []
    real.write_listeners.append(lambda: heard.append("write"))
    rewind = RewindStore(real)

    await rewind.write([EntityChange(new(rewind, qualifiedName="t"))], notify=notify)
    assert heard == []

    rewind.flush()
    assert heard == ["write"]


@pytest.mark.covers(f"{R}.write", f"{R}.undo", f"{R}.flush", rules=["WRS-08"])
async def test__a_rolled_back_write_wakes_no_worker() -> None:
    """A write the apply rolls back wakes neither the write worker nor the task worker, and the undo's own
    restore write wakes none either: the workers see nothing of documents that were prepared and undone (WRS-08).
    """  # noqa: D205 - one sentence
    real = store()
    heard: list[str] = []
    real.write_listeners.append(lambda: heard.append("write"))
    real.task_listeners.append(lambda: heard.append("task"))
    rewind = RewindStore(real)

    await rewind.write([EntityChange(new(rewind, qualifiedName="t"))], task_changes=[TaskChange(task())])
    assert heard == []  # neither wake reached the workers while the apply was open

    await rewind.undo()  # the apply fails and rewinds
    assert heard == []  # the pending wakes are dropped with the rolled-back write
    rewind.flush()  # a flush after the undo has nothing left to wake
    assert heard == []


@pytest.mark.covers(f"{R}.flush", rules=["WRS-08", "ASU-08"])
async def test__a_flush_wakes_the_task_worker_only_for_a_new_task() -> None:
    """The write worker hears every landed write; the task worker hears one that recorded a new task, and a
    write that only changed a task already stored leaves it quiet (DD-080, DD-777).
    """  # noqa: D205 - one sentence
    real = store()
    await real.write([], [], [], [TaskChange(task())])  # a task already stored, to change
    _, version = (await real.get_tasks(["task-1"]))["task-1"]
    heard: list[str] = []
    real.write_listeners.append(lambda: heard.append("write"))
    real.task_listeners.append(lambda: heard.append("task"))

    changed = RewindStore(real)
    await changed.write([EntityChange(new(changed, qualifiedName="t"))], task_changes=[TaskChange(task(), version)])
    changed.flush()
    assert heard == ["write"]  # the task changed, none was recorded: the task worker stays quiet

    recorded = RewindStore(real)
    second = StoredTask(guid="task-2", type="PROPAGATION")
    await recorded.write([EntityChange(new(recorded, qualifiedName="u"))], task_changes=[TaskChange(second)])
    recorded.flush()
    assert heard == ["write", "write", "task"]


class HeldDocuments(MemoryEntityDocuments):
    """The in-memory documents that hold their *first* bulk write open until the test lets it finish."""

    def __init__(self) -> None:
        super().__init__()
        self.entered = asyncio.Event()
        self.unblock = asyncio.Event()
        self._held = False

    async def write(
        self,
        items: Sequence[tuple[StoredEntity, DocumentVersion | None]],
        removed: Sequence[tuple[str, DocumentVersion]] = (),
        linked: Mapping[LinkedKind, LinkedWrite] | None = None,
    ) -> list[WriteResult]:
        """Park inside the first bulk write until released; later writes go through as normal."""
        if not self._held:
            self._held = True
            self.entered.set()
            await self.unblock.wait()
        return await super().write(items, removed, linked)


@pytest.mark.covers(f"{R}._quiet", f"{S}.write", rules=["WRS-04", "WRS-08", "ASU-07"])
async def test_a_quiet_write_leaves_the_store_listeners_alone_for_other_requests() -> None:
    """A write the door holds back must not silence the store for anyone else.

    While the door's write is in flight, another request writing through the same store still wakes its own
    workers: the wrapper asks the store for a write without the wake instead of swapping the shared lists aside,
    so the other request's App Search and task wakeups are not lost (WRS-04, ASU-07).
    """
    documents = HeldDocuments()
    real = EntityStore(registry(), documents, clock=Clock())
    heard: list[str] = []
    real.write_listeners.append(lambda: heard.append("other"))
    real.task_listeners.append(lambda: heard.append("other-task"))
    rewind = RewindStore(real)
    door_task = StoredTask(guid="task-door", type="PROPAGATION")

    quiet = asyncio.create_task(
        rewind.write([EntityChange(new(rewind, qualifiedName="door"))], task_changes=[TaskChange(door_task)])
    )
    await documents.entered.wait()  # the door's write is inside the store's write

    await real.write([EntityChange(new(real, qualifiedName="other"))], task_changes=[TaskChange(task())])
    assert heard == ["other", "other-task"]  # the in-flight door write did not silence the store

    documents.unblock.set()
    await quiet
    assert heard == ["other", "other-task"]  # the door's own write still wakes nothing until it is flushed
    rewind.flush()
    assert heard == ["other", "other-task", "other", "other-task"]
