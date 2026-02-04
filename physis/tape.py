"""Genetic code tape implementation for Physis organisms."""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, TYPE_CHECKING
import random

if TYPE_CHECKING:
    from .instructions import InstructionSet


# Instruction attributes (bit flags)
ATTR_EXECUTED = 1
ATTR_COPIED = 2
ATTR_MUTATED = 4


@dataclass
class Genome:
    """Represents the genetic information of an organism."""

    instructions: list[int] = field(default_factory=list)

    def size(self) -> int:
        return len(self.instructions)

    def __eq__(self, other):
        if isinstance(other, Genome):
            return self.instructions == other.instructions
        return False

    def __hash__(self):
        return hash(tuple(self.instructions))

    def __str__(self) -> str:
        from .instructions import InstructionSet

        inst_set = InstructionSet.get_instance()
        lines = [inst_set.get_mnemonic(code) for code in self.instructions]
        return "\n".join(lines)


class GeneticCodeTape:
    """Cell-like implementation of the genetic code tape.

    Each organism has a separate memory cell containing its genetic code.
    The tape supports allocation, copying, mutation, and cell division.
    """

    def __init__(
        self,
        instructions: Optional[list[int]] = None,
        attributes: Optional[list[int]] = None,
        instruction_set: Optional[InstructionSet] = None,
        config: Optional[object] = None,
    ):
        """Initialize a genetic code tape.

        Args:
            instructions: List of instruction codes
            attributes: List of attribute flags for each instruction
            instruction_set: The instruction set to use
            config: Configuration object for mutation rates etc.
        """
        from .instructions import InstructionSet

        self._inst_set = instruction_set or InstructionSet.get_instance()
        self._config = config

        if instructions is not None:
            self._memory = list(instructions)
            self._attributes = (
                list(attributes) if attributes else [0] * len(instructions)
            )
        else:
            self._memory = []
            self._attributes = []

        # Child memory (allocated during reproduction)
        self._child: Optional[list[int]] = None
        self._child_attributes: Optional[list[int]] = None
        self._allocated = False

        self._rng = random.Random()

    def set_random_seed(self, seed: int) -> None:
        """Set the random seed for mutations."""
        self._rng = random.Random(seed)

    @classmethod
    def from_file(
        cls,
        filepath: str,
        instruction_set: Optional[InstructionSet] = None,
        config: Optional[object] = None,
    ) -> GeneticCodeTape:
        """Load genetic code from a file.

        File format: one instruction per line, lines starting with # are comments.
        Instructions can be given as mnemonics or numeric codes.
        """
        from .instructions import InstructionSet

        inst_set = instruction_set or InstructionSet.get_instance()
        instructions = []

        with open(filepath) as f:
            for line in f:
                line = line.strip()

                # Skip comments and empty lines
                if not line or line.startswith("#"):
                    continue

                # Remove inline comments
                if "#" in line:
                    line = line[: line.index("#")].strip()

                # Handle tab-separated format
                if "\t" in line:
                    line = line.split("\t")[0].strip()

                if not line:
                    continue

                # Try to parse as number first
                try:
                    code = int(line)
                except ValueError:
                    # Try as mnemonic
                    # Convert hyphenated names to underscore format
                    mnemonic = line.replace("-", "_").replace(" ", "_")
                    # Also try with hyphens as-is
                    inst = inst_set.get_by_name(line) or inst_set.get_by_name(mnemonic)
                    if inst:
                        code = inst.inst_code
                    else:
                        # Try common variations
                        variations = [
                            line.lower(),
                            line.replace("_", "-"),
                            line.replace("-", "_"),
                        ]
                        code = None
                        for var in variations:
                            inst = inst_set.get_by_name(var)
                            if inst:
                                code = inst.inst_code
                                break
                        if code is None:
                            raise ValueError(f"Unknown instruction: {line}")

                instructions.append(code)

        return cls(instructions, instruction_set=inst_set, config=config)

    def read(self, position: int) -> int:
        """Read instruction at position (wraps around for circular tape)."""
        total_size = len(self._memory) + (len(self._child) if self._child else 0)
        if total_size == 0:
            return -1  # blank

        position = abs(position) % total_size

        if position < len(self._memory):
            return self._memory[position]
        elif self._child is not None:
            return self._child[position - len(self._memory)]
        return -1  # blank

    def write(self, position: int, value: int) -> None:
        """Write instruction at position."""
        total_size = len(self._memory) + (len(self._child) if self._child else 0)
        if total_size == 0:
            return

        position = abs(position) % total_size

        if position < len(self._memory):
            self._memory[position] = value
        elif self._child is not None and self._child_attributes is not None:
            child_pos = position - len(self._memory)
            self._child[child_pos] = value
            self._child_attributes[child_pos] |= ATTR_COPIED

            # Check for copy mutation
            if self._should_copy_mutate():
                self._child[child_pos] = self._inst_set.get_random_code()
                self._child_attributes[child_pos] |= ATTR_MUTATED

    def fetch_inst(self, position: int) -> int:
        """Fetch instruction for execution (marks as executed).

        Returns blank if position is outside main memory.
        """
        if position < 0 or position >= len(self._memory):
            return -1  # blank

        self._attributes[position] |= ATTR_EXECUTED
        return self._memory[position]

    def get_size(self) -> int:
        """Get the size of the main memory."""
        return len(self._memory)

    def contains(self, inst_code: int) -> bool:
        """Check if the tape contains a specific instruction."""
        return inst_code in self._memory

    # Allocation and division

    def is_allocation_possible(self, num_cells: int) -> bool:
        """Check if allocation of given size is allowed."""
        if self._allocated:
            return False

        if self._config:
            min_ratio = getattr(self._config, "min_allocation_ratio", 0.5)
            max_ratio = getattr(self._config, "max_allocation_ratio", 2.0)
        else:
            min_ratio = 0.5
            max_ratio = 2.0

        current_size = len(self._memory)
        return min_ratio * current_size < num_cells < max_ratio * current_size

    def allocate(self, num_cells: int) -> None:
        """Allocate space for child organism."""
        if not self._allocated:
            self._child = [-1] * num_cells  # Fill with blank
            self._child_attributes = [0] * num_cells
            self._allocated = True

    def is_allocated(self) -> bool:
        """Check if child space has been allocated."""
        return self._allocated

    def is_proliferation_possible(self) -> bool:
        """Check if division is possible (enough copied instructions)."""
        if not self._allocated or self._child is None:
            return False

        if self._config:
            min_ratio = getattr(self._config, "min_proliferation_ratio", 0.8)
        else:
            min_ratio = 0.8

        if self._child_attributes is None:
            return False
        copied_count = sum(1 for attr in self._child_attributes if attr & ATTR_COPIED)
        return copied_count > min_ratio * len(self._memory)

    def divide(self) -> GeneticCodeTape:
        """Divide the tape, returning the child tape."""
        if self._child is None:
            raise RuntimeError("Cannot divide: no child allocated")

        child_tape = GeneticCodeTape(
            instructions=self._child,
            attributes=self._child_attributes,
            instruction_set=self._inst_set,
            config=self._config,
        )

        # Apply divide mutations to child
        if self._should_divide_mutate():
            pos = self._rng.randint(0, len(child_tape._memory) - 1)
            child_tape.mutate(pos)

        if self._should_insert():
            child_tape.insert()

        if self._should_delete():
            child_tape.delete()

        # Clear child
        self._child = None
        self._child_attributes = None
        self._allocated = False

        return child_tape

    # Mutation operations

    def _should_copy_mutate(self) -> bool:
        if self._config:
            rate = getattr(self._config, "copy_mutation_rate", 0.01)
        else:
            rate = 0.01
        return self._rng.random() < rate

    def _should_divide_mutate(self) -> bool:
        if self._config:
            rate = getattr(self._config, "divide_mutation_rate", 0.0)
        else:
            rate = 0.0
        return self._rng.random() < rate

    def _should_insert(self) -> bool:
        if self._config:
            rate = getattr(self._config, "divide_insert_rate", 0.013)
        else:
            rate = 0.013
        return self._rng.random() < rate

    def _should_delete(self) -> bool:
        if self._config:
            rate = getattr(self._config, "divide_delete_rate", 0.013)
        else:
            rate = 0.013
        return self._rng.random() < rate

    def mutate(self, position: int) -> None:
        """Mutate instruction at given position."""
        if 0 <= position < len(self._memory):
            self._memory[position] = self._inst_set.get_random_code()
            self._attributes[position] |= ATTR_MUTATED

    def insert(self) -> None:
        """Insert a random instruction at a random position."""
        if not self._memory:
            return

        pos = self._rng.randint(0, len(self._memory))
        new_inst = self._inst_set.get_random_code()

        self._memory.insert(pos, new_inst)
        self._attributes.insert(pos, ATTR_MUTATED)

    def delete(self) -> None:
        """Delete an instruction from a random position."""
        if len(self._memory) <= 1:
            return

        pos = self._rng.randint(0, len(self._memory) - 1)
        del self._memory[pos]
        del self._attributes[pos]

    def copy(self, source: int, destination: int) -> bool:
        """Copy instruction from source to destination position."""
        if source < 0 or destination < 0:
            return False

        total_size = len(self._memory) + (len(self._child) if self._child else 0)
        if total_size == 0:
            return False

        source = source % total_size
        destination = destination % total_size

        # Get source value
        if source < len(self._memory):
            value = self._memory[source]
        elif self._child:
            value = self._child[source - len(self._memory)]
        else:
            return False

        # Write to destination
        if destination < len(self._memory):
            self._memory[destination] = value
            self._attributes[destination] |= ATTR_COPIED
        elif self._child is not None and self._child_attributes is not None:
            child_pos = destination - len(self._memory)
            self._child[child_pos] = value
            self._child_attributes[child_pos] |= ATTR_COPIED

            # Check for copy mutation
            if self._should_copy_mutate():
                self._child[child_pos] = self._inst_set.get_random_code()
                self._child_attributes[child_pos] |= ATTR_MUTATED
        else:
            return False

        return True

    # Attribute queries

    def is_executed(self, position: int) -> bool:
        if 0 <= position < len(self._attributes):
            return bool(self._attributes[position] & ATTR_EXECUTED)
        return False

    def is_copied(self, position: int) -> bool:
        if 0 <= position < len(self._attributes):
            return bool(self._attributes[position] & ATTR_COPIED)
        return False

    def is_mutated(self, position: int) -> bool:
        if 0 <= position < len(self._attributes):
            return bool(self._attributes[position] & ATTR_MUTATED)
        return False

    def clear_executed_flag(self, position: int) -> None:
        """Clear the executed flag for an instruction."""
        if 0 <= position < len(self._attributes):
            self._attributes[position] &= ~ATTR_EXECUTED

    def calculate_effective_length(self) -> int:
        """Calculate the number of executed instructions."""
        return sum(1 for attr in self._attributes if attr & ATTR_EXECUTED)

    def get_genome(self) -> Genome:
        """Get the genome (genetic information) from the tape."""
        return Genome(instructions=list(self._memory))

    def get_child_genome(self) -> Optional[Genome]:
        """Get the child's genome if allocated."""
        if self._child:
            return Genome(instructions=list(self._child))
        return None

    def __str__(self) -> str:
        return str(self.get_genome())
