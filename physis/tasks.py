"""Computational tasks for Physis organisms.

Tasks are computational problems that organisms can solve to earn
merit bonuses. They involve processing inputs and producing outputs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable, Optional

if TYPE_CHECKING:
    from .organism import Metabolism, PerformedTasks


@dataclass
class Task:
    """A computational task that organisms can perform.

    Tasks check if an organism's I/O pattern matches a specific computation.
    """

    task_id: int
    name: str
    group: str
    input_size: int
    output_size: int
    check_fn: Callable[[list[int], list[int]], bool]
    merit_multipliers: list[float] = field(default_factory=lambda: [1.0])
    counter: int = 0
    should_clear: bool = True

    def check_activity(self, inputs: list[int], outputs: list[int]) -> bool:
        """Check if the I/O matches this task."""
        if len(inputs) < self.input_size or len(outputs) < self.output_size:
            return False
        return self.check_fn(inputs, outputs)

    def get_merit_multiplier(self, perform_count: int) -> float:
        """Get the merit multiplier for the nth performance."""
        if perform_count >= len(self.merit_multipliers):
            return 1.0
        return self.merit_multipliers[perform_count]

    def num_rewarded_performs(self) -> int:
        """How many times this task can be rewarded."""
        return len(self.merit_multipliers)


# Built-in task implementations


def _check_echo(inputs: list[int], outputs: list[int]) -> bool:
    """Echo: output equals input."""
    return outputs[-1] == inputs[-1]


def _check_get(inputs: list[int], outputs: list[int]) -> bool:
    """Get: has at least one input."""
    return len(inputs) >= 1


def _check_put(inputs: list[int], outputs: list[int]) -> bool:
    """Put: has at least one output."""
    return len(outputs) >= 1


def _check_add(inputs: list[int], outputs: list[int]) -> bool:
    """Add: output equals sum of two inputs."""
    if len(inputs) < 2:
        return False
    return outputs[-1] == inputs[-1] + inputs[-2]


def _check_add3(inputs: list[int], outputs: list[int]) -> bool:
    """Add3: output equals sum of three inputs."""
    if len(inputs) < 3:
        return False
    return outputs[-1] == inputs[-1] + inputs[-2] + inputs[-3]


def _check_sub(inputs: list[int], outputs: list[int]) -> bool:
    """Sub: output equals difference of two inputs."""
    if len(inputs) < 2:
        return False
    return outputs[-1] == inputs[-2] - inputs[-1]


def _check_double(inputs: list[int], outputs: list[int]) -> bool:
    """Double: output equals input * 2."""
    return outputs[-1] == inputs[-1] * 2


def _check_triple(inputs: list[int], outputs: list[int]) -> bool:
    """Triple: output equals input * 3."""
    return outputs[-1] == inputs[-1] * 3


def _check_sort(inputs: list[int], outputs: list[int]) -> bool:
    """Sort: outputs are inputs in sorted order."""
    if len(outputs) < len(inputs):
        return False
    return outputs[: len(inputs)] == sorted(inputs)


def _check_reverse(inputs: list[int], outputs: list[int]) -> bool:
    """Reverse: outputs are inputs in reverse order."""
    if len(outputs) < len(inputs):
        return False
    return outputs[: len(inputs)] == list(reversed(inputs))


BUILTIN_TASKS: dict[str, Callable[[list[int], list[int]], bool]] = {
    "Echo": _check_echo,
    "Get": _check_get,
    "Put": _check_put,
    "Add": _check_add,
    "Add3Args": _check_add3,
    "Sub": _check_sub,
    "Double": _check_double,
    "Triple": _check_triple,
    "Sort": _check_sort,
    "Reverse": _check_reverse,
}


class TaskLibrary:
    """Library of computational tasks."""

    def __init__(self) -> None:
        self._tasks: list[Task] = []
        self._by_name: dict[str, Task] = {}
        self._by_io_size: dict[tuple[int, int], list[Task]] = {}

    @classmethod
    def from_file(cls, filepath: str) -> TaskLibrary:
        """Load tasks from a file.

        File format:
        group_name  task_name  bonus1 [bonus2 ...]
        """
        library = cls()
        task_id = 0

        with open(filepath) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                parts = line.split()
                if len(parts) < 3:
                    continue

                group = parts[0]
                name = parts[1]
                bonuses = [float(x) for x in parts[2:]]

                # Look up the check function
                check_fn = BUILTIN_TASKS.get(name)
                if not check_fn:
                    continue

                # Determine I/O sizes from task type
                input_size, output_size = _get_task_io_sizes(name)

                task = Task(
                    task_id=task_id,
                    name=name,
                    group=group,
                    input_size=input_size,
                    output_size=output_size,
                    check_fn=check_fn,
                    merit_multipliers=bonuses,
                )

                library._add_task(task)
                task_id += 1

        return library

    def _add_task(self, task: Task) -> None:
        """Add a task to the library."""
        self._tasks.append(task)
        self._by_name[task.name] = task

        key = (task.input_size, task.output_size)
        if key not in self._by_io_size:
            self._by_io_size[key] = []
        self._by_io_size[key].append(task)

    def check_io_activity(
        self,
        metabolism: Metabolism,
        performed_tasks: PerformedTasks,
    ) -> float:
        """Check if any task was completed, return merit multiplier."""
        inputs = metabolism.get_inputs()
        outputs = metabolism.get_outputs()

        key = (len(inputs), len(outputs))
        tasks = self._by_io_size.get(key, [])

        for task in tasks:
            if task.check_activity(inputs, outputs):
                task.counter += 1
                count = performed_tasks.get_count(task.task_id)

                if count < task.num_rewarded_performs():
                    performed_tasks.record(task.task_id)
                    multiplier = task.get_merit_multiplier(count)

                    if task.should_clear:
                        metabolism.clear()

                    return multiplier

        return 1.0

    def get_task(self, name: str) -> Optional[Task]:
        """Get a task by name."""
        return self._by_name.get(name)


def _get_task_io_sizes(name: str) -> tuple[int, int]:
    """Get expected I/O sizes for a task."""
    sizes = {
        "Echo": (1, 1),
        "Get": (1, 0),
        "Put": (0, 1),
        "Add": (2, 1),
        "Add3Args": (3, 1),
        "Sub": (2, 1),
        "Double": (1, 1),
        "Triple": (1, 1),
        "Sort": (3, 3),
        "Reverse": (3, 3),
    }
    return sizes.get(name, (1, 1))
