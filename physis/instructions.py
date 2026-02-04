"""Instruction set management for Physis virtual machines."""

from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import random


@dataclass
class Instruction:
    """Represents a single instruction in the instruction set."""

    type_code: int
    inst_code: int
    mnemonic: str
    num_operands: int = 0

    def __hash__(self):
        return hash(self.inst_code)

    def __eq__(self, other):
        if isinstance(other, Instruction):
            return self.inst_code == other.inst_code
        return False


class InstructionSet:
    """Manages the instruction set for a virtual machine.

    The instruction set defines the available operations that can be
    executed by organisms' genetic code.
    """

    # The blank instruction is implicitly part of all instruction sets
    BLANK = Instruction(0, -1, "blank", 0)

    _instance: Optional[InstructionSet] = None

    def __init__(self, filepath: Optional[str | Path] = None):
        self.name: str = ""
        self._by_code: dict[int, Instruction] = {self.BLANK.inst_code: self.BLANK}
        self._by_name: dict[str, Instruction] = {self.BLANK.mnemonic: self.BLANK}
        self._type_names: dict[int, str] = {}
        self._instructions: list[Instruction] = []
        self._rng = random.Random()

        if filepath:
            self._load_from_file(filepath)

    @classmethod
    def get_instance(cls, filepath: Optional[str | Path] = None) -> InstructionSet:
        """Get or create the singleton instruction set instance."""
        if cls._instance is None:
            cls._instance = cls(filepath)
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton instance (useful for testing)."""
        cls._instance = None

    def set_random_seed(self, seed: int) -> None:
        """Set the random seed for instruction selection."""
        self._rng = random.Random(seed)

    def _load_from_file(self, filepath: str | Path) -> None:
        """Load instruction set from a file."""
        filepath = Path(filepath)

        with open(filepath) as f:
            lines = f.readlines()

        # First line is the instruction set name
        self.name = lines[0].strip()

        current_type_code: Optional[int] = None

        for line in lines[1:]:
            line = line.strip()

            # Skip empty lines and comments
            if not line or line.startswith("#"):
                continue

            # Remove inline comments
            if "#" in line:
                line = line[: line.index("#")].strip()

            parts = line.split()
            if not parts:
                continue

            # Check for type definition
            if parts[0] == "TYPE":
                type_name = parts[1]
                current_type_code = int(parts[2])
                self._type_names[current_type_code] = type_name
            else:
                # Regular instruction
                mnemonic = parts[0]
                inst_code = int(parts[1])
                num_operands = int(parts[2]) if len(parts) > 2 else 0

                inst = Instruction(
                    type_code=current_type_code or 0,
                    inst_code=inst_code,
                    mnemonic=mnemonic,
                    num_operands=num_operands,
                )

                self._by_code[inst_code] = inst
                self._by_name[mnemonic] = inst
                self._instructions.append(inst)

    def get_by_code(self, code: int) -> Optional[Instruction]:
        """Get instruction by its numeric code."""
        return self._by_code.get(code)

    def get_by_name(self, name: str) -> Optional[Instruction]:
        """Get instruction by its mnemonic name."""
        return self._by_name.get(name)

    def get_mnemonic(self, code: int) -> str:
        """Get the mnemonic for an instruction code."""
        inst = self._by_code.get(code)
        return inst.mnemonic if inst else str(code)

    def get_random_code(self) -> int:
        """Get a random instruction code (used for mutations)."""
        if not self._instructions:
            return self.BLANK.inst_code
        return self._rng.choice(self._instructions).inst_code

    def __len__(self) -> int:
        return len(self._instructions)

    def __contains__(self, code: int) -> bool:
        return code in self._by_code


# Standard MAR instruction codes
class MarInstructions:
    """Constants for MAR virtual machine instruction codes."""

    BLANK = -1

    # Labels
    LABEL_F = 10
    LABEL_B = 11

    # Flow control
    IF_LESS = 20
    IF_N_EQU = 21
    JUMP_F = 22
    JUMP_B = 23

    # Single argument math
    SHIFT_R = 30
    SHIFT_L = 31
    INC = 32
    DEC = 33

    # Double argument math
    ADD = 40
    SUB = 41
    NAND = 42
    SWAP = 43

    # Biological operations
    COPY = 50
    ALLOCATE = 51
    DIVIDE = 52

    # I/O and sensory
    GET = 60
    PUT = 61
    COUNT_F = 62
    COUNT_B = 63

    # Transfer
    TOP2REG = 70
    PUSH = 71
    POP = 72
    ZERO = 73

    # Movement (optional)
    ROTATE_F = 80
    ROTATE_B = 81
    ROTATE_RAND = 82

    # No-op
    NOP = 90
