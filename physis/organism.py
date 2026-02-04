"""Digital organism implementation for Physis."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from .tape import GeneticCodeTape, Genome
    from .vm import MarVM


@dataclass
class Merit:
    """Tracks an organism's merit (evolutionary fitness measure).

    Merit = effective_length * bonus_multiplier
    Fitness = merit / gestation_time
    """

    effective_length: int = 0
    bonus_multiplier: float = 1.0

    def get_value(self) -> int:
        """Get the current merit value."""
        return int(self.effective_length * self.bonus_multiplier)

    def calculate_fitness(self, gestation_time: int) -> float:
        """Calculate fitness given gestation time."""
        if gestation_time <= 0:
            return 0.0
        return (self.effective_length * self.bonus_multiplier) / gestation_time

    def multiply_bonus(self, multiplier: float) -> None:
        """Multiply the bonus (used when completing tasks)."""
        self.bonus_multiplier *= multiplier


@dataclass
class Metabolism:
    """Tracks organism's I/O interactions with the environment.

    Acts as an I/O buffer for input/output operations.
    """

    buffer_size: int = 10
    _inputs: list[int] = field(default_factory=list)
    _outputs: list[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._inputs = []
        self._outputs = []

    def put_input(self, value: int) -> None:
        """Add an input value."""
        if len(self._inputs) < self.buffer_size:
            self._inputs.append(value)

    def put_output(self, value: int) -> None:
        """Add an output value."""
        if len(self._outputs) < self.buffer_size:
            self._outputs.append(value)

    def get_inputs(self) -> list[int]:
        """Get all input values."""
        return list(self._inputs)

    def get_outputs(self) -> list[int]:
        """Get all output values."""
        return list(self._outputs)

    def input_size(self) -> int:
        return len(self._inputs)

    def output_size(self) -> int:
        return len(self._outputs)

    def is_input_full(self) -> bool:
        return len(self._inputs) >= self.buffer_size

    def is_output_full(self) -> bool:
        return len(self._outputs) >= self.buffer_size

    def clear(self) -> None:
        """Clear all inputs and outputs."""
        self._inputs.clear()
        self._outputs.clear()


@dataclass
class PerformedTasks:
    """Tracks which computational tasks an organism has performed."""

    max_tasks: int = 20
    _counts: dict[int, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._counts = {}

    def record(self, task_id: int) -> int:
        """Record a task completion, return current count."""
        count = self._counts.get(task_id, 0) + 1
        self._counts[task_id] = count
        return count

    def get_count(self, task_id: int) -> int:
        """Get how many times a task has been performed."""
        return self._counts.get(task_id, 0)

    def clear(self) -> None:
        """Clear all task records."""
        self._counts.clear()


class Organism:
    """A digital organism - the core entity in Physis.

    An organism consists of:
    - A virtual machine (CPU) that executes instructions
    - A genetic code tape (memory/genome)
    - Metabolism (I/O buffer)
    - Merit tracking (fitness measure)
    - Task performance records
    """

    def __init__(self, vm: Optional[MarVM] = None) -> None:
        from .vm import MarVM

        self._vm = vm or MarVM()
        self._vm.set_bearer(self)

        self._tape: Optional[GeneticCodeTape] = None
        self._merit = Merit()
        self._metabolism = Metabolism()
        self._performed_tasks = PerformedTasks()

        self._age: int = 0
        self._is_alive: bool = False
        self._is_fertile: bool = False
        self._fitness: float = 0.0

        # Position in lifespace (type depends on lifespace)
        self._position: Any = None
        # Facing neighbor
        self._neighbor: Optional[Organism] = None

    @property
    def vm(self) -> MarVM:
        return self._vm

    @property
    def age(self) -> int:
        return self._age

    @property
    def is_alive(self) -> bool:
        return self._is_alive

    @property
    def is_fertile(self) -> bool:
        return self._is_fertile

    @is_fertile.setter
    def is_fertile(self, value: bool) -> None:
        self._is_fertile = value

    @property
    def fitness(self) -> float:
        return self._fitness

    @property
    def merit(self) -> int:
        return self._merit.get_value()

    @property
    def effective_length(self) -> int:
        return self._merit.effective_length

    @property
    def bonus_multiplier(self) -> float:
        return self._merit.bonus_multiplier

    @property
    def metabolism(self) -> Metabolism:
        return self._metabolism

    @property
    def performed_tasks(self) -> PerformedTasks:
        return self._performed_tasks

    @property
    def position(self) -> Any:
        return self._position

    @position.setter
    def position(self, value: Any) -> None:
        self._position = value

    @property
    def neighbor(self) -> Optional[Organism]:
        return self._neighbor

    @neighbor.setter
    def neighbor(self, org: Optional[Organism]) -> None:
        self._neighbor = org

    def get_genome(self) -> Optional[Genome]:
        """Get the organism's genome."""
        if self._tape:
            return self._tape.get_genome()
        return None

    def vivify(
        self,
        neighbor: Optional[Organism],
        tape: GeneticCodeTape,
        inherited_length: int,
    ) -> None:
        """Bring the organism to life with the given genetic code.

        Args:
            neighbor: The organism this one is initially facing
            tape: The genetic code tape
            inherited_length: Initial effective length (inherited from parent)
        """
        # Clear old state
        self._performed_tasks.clear()
        self._metabolism.clear()

        # Set up new state
        self._is_alive = True
        self._is_fertile = False
        self._age = 0

        self._merit.effective_length = inherited_length
        self._merit.bonus_multiplier = 1.0

        self._tape = tape
        self._vm.load_tape(tape)
        self._vm.reset()

        self._neighbor = neighbor

    def kill(self) -> None:
        """Kill the organism."""
        self._is_alive = False
        self._is_fertile = False

    def increase_age(self) -> None:
        """Increment the organism's age by one update."""
        self._age += 1

    def update(self, cycles: int = 1) -> None:
        """Execute CPU cycles."""
        if self._is_alive:
            self._vm.execute(cycles)

    def recalculate_fitness(self) -> None:
        """Recalculate fitness based on current merit and gestation time."""
        self._fitness = self._merit.calculate_fitness(self._vm.gestation_time)

    def recalculate_effective_length(self) -> None:
        """Recalculate effective length from the VM."""
        self._merit.effective_length = self._vm.get_effective_length()

    def recalculate_bonus(self, multiplier: float) -> None:
        """Multiply the merit bonus."""
        self._merit.multiply_bonus(multiplier)

    def __repr__(self) -> str:
        return (
            f"Organism(alive={self._is_alive}, age={self._age}, "
            f"merit={self.merit}, fitness={self._fitness:.4f})"
        )

    def __str__(self) -> str:
        lines = [
            f"# Age: {self._age}",
            f"# Fitness: {self._fitness:.6f}",
            f"# Merit: {self.merit}",
            f"# Effective length: {self.effective_length}",
        ]

        if self._vm.gestation_time != self._vm.GESTATION_TIME_INVALID:
            lines.append(f"# Gestation time: {self._vm.gestation_time}")
        else:
            lines.append("# Gestation time: not known")

        lines.append("")

        genome = self.get_genome()
        if genome:
            lines.append(str(genome))

        return "\n".join(lines)
