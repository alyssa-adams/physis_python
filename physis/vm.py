"""Virtual Machine implementation for Physis.

The MAR (Minimal Assembly for Replication) virtual machine is a simple
stack machine with one stack and one register.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Optional

from .instructions import MarInstructions as MI

if TYPE_CHECKING:
    from .organism import Organism
    from .tape import GeneticCodeTape

# Type aliases for callbacks
DivideCallback = Callable[["GeneticCodeTape", Optional["Organism"]], None]
InputCallback = Callable[[Optional["Organism"]], Optional[int]]
OutputCallback = Callable[[int, Optional["Organism"]], None]
RotateCallback = Callable[[str, Optional["Organism"]], None]


class MarVM:
    """Simple stack machine with one stack and one register.

    This is the default virtual machine for Physis organisms,
    implementing the MAR (Minimal Assembly for Replication) architecture.
    """

    STACK_SIZE = 16
    GESTATION_TIME_INVALID = 2**31 - 1  # Max int

    def __init__(self) -> None:
        self._stack: list[int] = []
        self._register: int = 0
        self._ip: int = 0  # Instruction pointer
        self._counter: int = 0  # Instructions executed since last divide
        self._gestation_time: int = self.GESTATION_TIME_INVALID

        self._tape: Optional[GeneticCodeTape] = None
        self._bearer: Optional[Organism] = None

        # Callbacks for biological operations
        self._on_divide: Any = None
        self._on_input: Any = None
        self._on_output: Any = None
        self._on_rotate: Any = None

    def load_tape(self, tape: GeneticCodeTape) -> None:
        """Load a genetic code tape into the VM."""
        self._tape = tape

    def set_bearer(self, organism: Organism) -> None:
        """Set the organism that bears this VM."""
        self._bearer = organism

    def set_callbacks(
        self,
        on_divide: Any = None,
        on_input: Any = None,
        on_output: Any = None,
        on_rotate: Any = None,
    ) -> None:
        """Set callback functions for biological operations."""
        if on_divide:
            self._on_divide = on_divide
        if on_input:
            self._on_input = on_input
        if on_output:
            self._on_output = on_output
        if on_rotate:
            self._on_rotate = on_rotate

    def reset(self) -> None:
        """Reset VM to initial state (used when vivifying organism)."""
        self.restart()
        self._gestation_time = self.GESTATION_TIME_INVALID

    def restart(self) -> None:
        """Restart VM but keep gestation time (used after successful division)."""
        self._register = 0
        self._stack.clear()
        self._ip = 0
        self._counter = 0

    @property
    def gestation_time(self) -> int:
        """Get the gestation time (instructions to produce offspring)."""
        return self._gestation_time

    def get_effective_length(self) -> int:
        """Get the number of executed instructions."""
        if self._tape:
            return self._tape.calculate_effective_length()
        return 0

    def get_state(self) -> str:
        """Get a string representation of the VM state."""
        inst_name = "?"
        if self._tape:
            from .instructions import InstructionSet

            inst_set = InstructionSet.get_instance()
            inst_name = inst_set.get_mnemonic(self._tape.read(self._ip))

        return (
            f"IP: {self._ip} REG: {self._register} "
            f"STACK: {self._stack}\n"
            f"INST: {inst_name}"
        )

    # Stack operations

    def _push(self, value: int) -> None:
        if len(self._stack) < self.STACK_SIZE:
            self._stack.append(value)

    def _pop(self) -> int:
        if self._stack:
            return self._stack.pop()
        return 0

    def _top(self) -> int:
        if self._stack:
            return self._stack[-1]
        return 0

    def _stack_empty(self) -> bool:
        return len(self._stack) == 0

    def _stack_full(self) -> bool:
        return len(self._stack) >= self.STACK_SIZE

    # Instruction pointer

    def _increment_ip(self, amount: int = 1) -> None:
        """Increment instruction pointer (wraps around)."""
        if self._tape:
            self._ip = (self._ip + amount) % self._tape.get_size()

    # Execution

    def execute(self, cycles: int = 1) -> None:
        """Execute one or more instruction cycles."""
        for _ in range(cycles):
            self._execute_one()

    def _execute_one(self) -> None:
        """Execute a single instruction."""
        if not self._tape:
            return

        inst = self._tape.read(self._ip)

        # Dispatch instruction
        if inst == MI.LABEL_F or inst == MI.LABEL_B:
            self._increment_ip()
        elif inst == MI.BLANK or inst == MI.NOP:
            self._tape.clear_executed_flag(self._ip)
            self._increment_ip()
        elif inst == MI.IF_LESS:
            self._if_less()
        elif inst == MI.IF_N_EQU:
            self._if_n_equ()
        elif inst == MI.JUMP_F:
            self._jump_f()
        elif inst == MI.JUMP_B:
            self._jump_b()
        elif inst == MI.SHIFT_R:
            self._shift_r()
        elif inst == MI.SHIFT_L:
            self._shift_l()
        elif inst == MI.INC:
            self._inc()
        elif inst == MI.DEC:
            self._dec()
        elif inst == MI.ADD:
            self._add()
        elif inst == MI.SUB:
            self._sub()
        elif inst == MI.NAND:
            self._nand()
        elif inst == MI.SWAP:
            self._swap()
        elif inst == MI.COPY:
            self._copy()
        elif inst == MI.ALLOCATE:
            self._allocate()
        elif inst == MI.DIVIDE:
            self._divide()
        elif inst == MI.GET:
            self._get()
        elif inst == MI.PUT:
            self._put()
        elif inst == MI.COUNT_F:
            self._count_f()
        elif inst == MI.COUNT_B:
            self._count_b()
        elif inst == MI.TOP2REG:
            self._top2reg()
        elif inst == MI.PUSH:
            self._push_reg()
        elif inst == MI.POP:
            self._pop_reg()
        elif inst == MI.ZERO:
            self._zero()
        elif inst == MI.ROTATE_F:
            self._rotate_f()
        elif inst == MI.ROTATE_B:
            self._rotate_b()
        elif inst == MI.ROTATE_RAND:
            self._rotate_rand()
        else:
            # Unknown instruction - treat as nop
            self._increment_ip()

        self._counter += 1

    # Instruction implementations

    def _if_less(self) -> None:
        """Execute next if top < register, else skip."""
        if not self._stack_empty() and self._top() < self._register:
            self._increment_ip()
        else:
            self._increment_ip(2)

    def _if_n_equ(self) -> None:
        """Execute next if top != register, else skip."""
        if not self._stack_empty() and self._top() != self._register:
            self._increment_ip()
        else:
            self._increment_ip(2)

    def _jump_f(self) -> None:
        """Jump forward to next label_f."""
        if not self._tape or not self._tape.contains(MI.LABEL_F):
            self._tape.clear_executed_flag(self._ip) if self._tape else None
            self._increment_ip()
            return

        tape_size = self._tape.get_size()
        i = (self._ip + 1) % tape_size
        num_jumps = 1

        # Count consecutive jump instructions
        while self._tape.fetch_inst(i) in (MI.JUMP_F, MI.JUMP_B):
            num_jumps += 1
            i = (i + 1) % tape_size

        # Find the nth label_f
        for _ in range(num_jumps):
            while self._tape.fetch_inst(i) != MI.LABEL_F:
                i = (i + 1) % tape_size

        self._ip = i

    def _jump_b(self) -> None:
        """Jump backward to next label_b."""
        if not self._tape or not self._tape.contains(MI.LABEL_B):
            self._tape.clear_executed_flag(self._ip) if self._tape else None
            self._increment_ip()
            return

        tape_size = self._tape.get_size()
        i = (self._ip + 1) % tape_size
        num_jumps = 1

        # Count consecutive jump instructions
        while self._tape.fetch_inst(i) in (MI.JUMP_F, MI.JUMP_B):
            num_jumps += 1
            i = (i + 1) % tape_size

        i = self._ip

        # Find the nth label_b (searching backward)
        for _ in range(num_jumps):
            while self._tape.fetch_inst(i) != MI.LABEL_B:
                i -= 1
                if i < 0:
                    i = tape_size - 1

        self._ip = i

    def _shift_r(self) -> None:
        """Right shift top of stack."""
        if not self._stack_empty():
            self._push(self._pop() >> 1)
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _shift_l(self) -> None:
        """Left shift top of stack."""
        if not self._stack_empty():
            self._push(self._pop() << 1)
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _inc(self) -> None:
        """Increment top of stack."""
        if not self._stack_empty():
            self._push(self._pop() + 1)
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _dec(self) -> None:
        """Decrement top of stack."""
        if not self._stack_empty():
            self._push(self._pop() - 1)
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _add(self) -> None:
        """Add top two stack values."""
        if len(self._stack) >= 2:
            self._push(self._pop() + self._pop())
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _sub(self) -> None:
        """Subtract top two stack values."""
        if len(self._stack) >= 2:
            self._push(-self._pop() + self._pop())
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _nand(self) -> None:
        """NAND top two stack values."""
        if len(self._stack) >= 2:
            self._push(~(self._pop() & self._pop()))
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _swap(self) -> None:
        """Swap top two stack values."""
        if len(self._stack) >= 2:
            a = self._pop()
            b = self._pop()
            self._push(a)
            self._push(b)
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _copy(self) -> None:
        """Copy from stack[top] to stack[top]+register."""
        if self._stack_empty() or not self._tape:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
            self._increment_ip()
            return

        if not self._tape.copy(self._top(), self._top() + self._register):
            self._tape.clear_executed_flag(self._ip)
        self._increment_ip()

    def _allocate(self) -> None:
        """Allocate space for child organism."""
        if self._tape and self._tape.is_allocation_possible(self._register):
            self._tape.allocate(self._register)
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _divide(self) -> None:
        """Divide and create child organism."""
        if not self._tape or not self._tape.is_proliferation_possible():
            self._tape.clear_executed_flag(self._ip) if self._tape else None
            self._increment_ip()
            return

        self._gestation_time = self._counter
        child_tape = self._tape.divide()

        if self._on_divide:
            self._on_divide(child_tape, self._bearer)

    def _get(self) -> None:
        """Get input from environment."""
        if not self._stack_full() and self._on_input:
            value = self._on_input(self._bearer)
            if value is not None:
                self._push(value)
            else:
                self._tape.clear_executed_flag(self._ip) if self._tape else None
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _put(self) -> None:
        """Put output to environment."""
        if self._stack_empty():
            self._tape.clear_executed_flag(self._ip) if self._tape else None
            self._increment_ip()
            return

        if self._on_output:
            value = self._pop()
            self._on_output(value, self._bearer)
        self._increment_ip()

    def _count_f(self) -> None:
        """Count instructions to next label_f, store in register."""
        if not self._tape or not self._tape.contains(MI.LABEL_F):
            self._tape.clear_executed_flag(self._ip) if self._tape else None
            self._increment_ip()
            return

        tape_size = self._tape.get_size()
        i = 1
        num_counts = 1

        # Count consecutive count instructions
        while self._tape.fetch_inst((self._ip + i) % tape_size) in (
            MI.COUNT_F,
            MI.COUNT_B,
        ):
            num_counts += 1
            i += 1

        # Find the nth label_f
        k = (self._ip + i) % tape_size
        for _ in range(num_counts):
            while self._tape.fetch_inst(k) != MI.LABEL_F:
                k = (k + 1) % tape_size
                i += 1

        self._register = i + 1  # Inclusive
        self._increment_ip()

    def _count_b(self) -> None:
        """Count instructions to next label_b, store in register."""
        if not self._tape or not self._tape.contains(MI.LABEL_B):
            self._tape.clear_executed_flag(self._ip) if self._tape else None
            self._increment_ip()
            return

        tape_size = self._tape.get_size()
        num_counts = 1

        # Count consecutive count instructions
        while self._tape.fetch_inst((self._ip + num_counts) % tape_size) in (
            MI.COUNT_F,
            MI.COUNT_B,
        ):
            num_counts += 1

        # Find the nth label_b (backward)
        i = 0
        k = self._ip
        for _ in range(num_counts):
            while self._tape.fetch_inst(k) != MI.LABEL_B:
                k -= 1
                if k < 0:
                    k = tape_size - 1
                i += 1

        self._register = i
        self._increment_ip()

    def _top2reg(self) -> None:
        """Copy top of stack to register."""
        if not self._stack_empty():
            self._register = self._top()
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _push_reg(self) -> None:
        """Push register onto stack."""
        if not self._stack_full():
            self._push(self._register)
        self._increment_ip()

    def _pop_reg(self) -> None:
        """Pop stack into register."""
        if not self._stack_empty():
            self._register = self._pop()
        else:
            self._tape.clear_executed_flag(self._ip) if self._tape else None
        self._increment_ip()

    def _zero(self) -> None:
        """Push zero onto stack."""
        if not self._stack_full():
            self._push(0)
        self._increment_ip()

    def _rotate_f(self) -> None:
        """Rotate facing forward."""
        if self._on_rotate:
            self._on_rotate("forward", self._bearer)
        self._increment_ip()

    def _rotate_b(self) -> None:
        """Rotate facing backward."""
        if self._on_rotate:
            self._on_rotate("backward", self._bearer)
        self._increment_ip()

    def _rotate_rand(self) -> None:
        """Rotate facing randomly."""
        if self._on_rotate:
            self._on_rotate("random", self._bearer)
        self._increment_ip()
