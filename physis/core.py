"""Core Physis simulation engine."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from .config import Configuration
from .instructions import InstructionSet
from .lifespace import Lattice2DLifeSpace, LifeSpace
from .organism import Organism
from .tape import GeneticCodeTape
from .tasks import TaskLibrary

if TYPE_CHECKING:
    pass


@dataclass
class PopulationStats:
    """Statistics about the current population."""

    num_living: int = 0
    num_fertile: int = 0

    max_age: int = 0
    max_age_ever: int = 0
    average_age: float = 0.0

    max_merit: int = 0
    max_merit_ever: int = 0
    min_merit: int = 0
    average_merit: float = 0.0

    max_fitness: float = 0.0
    max_fitness_ever: float = 0.0
    min_fitness: float = float("inf")
    average_fitness: float = 0.0

    max_genome_length: int = 0
    max_genome_length_ever: int = 0
    average_genome_length: float = 0.0

    max_effective_length: int = 0
    max_effective_length_ever: int = 0
    average_effective_length: float = 0.0


class Environment:
    """The environment in which organisms live.

    Handles mutation rates, I/O, tasks, and organism interactions.
    """

    def __init__(self, config: Configuration) -> None:
        self._config = config
        self._rng = random.Random(config.random_seed)
        self._lifespace: Optional[LifeSpace] = None
        self._task_library: Optional[TaskLibrary] = None

    def set_random_seed(self, seed: int) -> None:
        """Set the random seed."""
        self._rng = random.Random(seed)

    @property
    def lifespace(self) -> Optional[LifeSpace]:
        return self._lifespace

    @lifespace.setter
    def lifespace(self, ls: LifeSpace) -> None:
        self._lifespace = ls

    @property
    def task_library(self) -> Optional[TaskLibrary]:
        return self._task_library

    @task_library.setter
    def task_library(self, tl: TaskLibrary) -> None:
        self._task_library = tl

    def get_input_data(self) -> int:
        """Get random input data for organisms."""
        return self._rng.randint(0, self._config.input_data_higher_bound - 1)

    def should_copy_mutate(self) -> bool:
        """Check if a copy mutation should occur."""
        return self._rng.random() < self._config.copy_mutation_rate

    def should_divide_mutate(self) -> bool:
        """Check if a divide mutation should occur."""
        return self._rng.random() < self._config.divide_mutation_rate

    def should_insert(self) -> bool:
        """Check if an insertion should occur on divide."""
        return self._rng.random() < self._config.divide_insert_rate

    def should_delete(self) -> bool:
        """Check if a deletion should occur on divide."""
        return self._rng.random() < self._config.divide_delete_rate

    def check_io_activity(self, organism: Organism) -> float:
        """Check if organism performed any tasks, return merit multiplier."""
        if not self._task_library:
            return 1.0
        return self._task_library.check_io_activity(
            organism.metabolism, organism.performed_tasks
        )

    def get_random_neighbor(self, organism: Organism) -> Optional[Organism]:
        """Get a random neighbor of the organism."""
        if self._lifespace:
            neighbors = self._lifespace.get_neighbors(organism)
            return self._rng.choice(neighbors) if neighbors else None
        return None


class Nurse:
    """Handles placement of newborn organisms.

    The nurse decides where to place offspring and which organism
    to potentially kill to make room.
    """

    def __init__(self, environment: Environment) -> None:
        self._env = environment
        self._rng = random.Random()

    def set_random_seed(self, seed: int) -> None:
        self._rng = random.Random(seed)

    def place_newborn(
        self,
        tape: GeneticCodeTape,
        neighbors: list[Organism],
        inherited_merit: int,
    ) -> None:
        """Place a newborn organism, killing an existing one if necessary."""
        if not neighbors:
            return

        # Default: replace the organism with lowest merit/age ratio
        target = self._select_target(neighbors)
        if target:
            target.vivify(
                self._rng.choice(neighbors) if neighbors else None,
                tape,
                inherited_merit,
            )

    def _select_target(self, neighbors: list[Organism]) -> Optional[Organism]:
        """Select which neighbor to replace.

        Uses max age per merit strategy: prefers to replace organisms
        with high age relative to their merit.
        """
        best_target: Optional[Organism] = None
        best_ratio = -1.0

        for org in neighbors:
            merit = org.merit if org.merit > 0 else 1
            age = org.age if org.age > 0 else 1
            ratio = age / merit

            if ratio > best_ratio or not org.is_alive:
                best_ratio = ratio
                best_target = org

        return best_target


class Scheduler:
    """Schedules CPU time for organisms based on merit."""

    def __init__(self, lifespace: LifeSpace) -> None:
        self._lifespace = lifespace

    def schedule_update(self, average_time_slice: int) -> None:
        """Execute one update, giving CPU time based on merit."""
        # Get average merit
        total_merit = 0
        count = 0
        for org in self._lifespace.get_all_organisms():
            if org.is_alive:
                total_merit += org.merit
                count += 1

        avg_merit = total_merit / count if count > 0 else 1.0
        if avg_merit < 1.0:
            avg_merit = 1.0

        ratio = average_time_slice / avg_merit

        # Execute organisms
        for org in self._lifespace.get_all_organisms():
            if org.is_alive:
                cycles = max(1, int(org.merit * ratio))
                org.update(cycles)


class Population:
    """Manages the population of organisms."""

    def __init__(
        self,
        lifespace: LifeSpace,
        scheduler: Scheduler,
        config: Configuration,
    ) -> None:
        self._lifespace = lifespace
        self._scheduler = scheduler
        self._config = config
        self._stats = PopulationStats()

    @property
    def stats(self) -> PopulationStats:
        return self._stats

    def update(self) -> None:
        """Perform one population update."""
        self._scheduler.schedule_update(self._config.average_time_slice)
        self._update_stats()

    def _update_stats(self) -> None:
        """Update population statistics."""
        stats = PopulationStats()

        merit_sum = 0
        fitness_sum = 0.0
        age_sum = 0
        glength_sum = 0
        elength_sum = 0

        for org in self._lifespace.get_all_organisms():
            if not org.is_alive:
                continue

            # Increase age and recalculate effective length
            if org.age > 0:
                org.recalculate_effective_length()
            org.increase_age()

            stats.num_living += 1
            merit = org.merit
            merit_sum += merit

            stats.min_merit = min(stats.min_merit, merit)
            if merit > stats.max_merit:
                stats.max_merit = merit

            if org.is_fertile:
                stats.num_fertile += 1
                fitness = org.fitness
                genome = org.get_genome()
                glength = genome.size() if genome else 0
                elength = org.effective_length

                fitness_sum += fitness
                age_sum += org.age
                glength_sum += glength
                elength_sum += elength

                stats.max_age = max(stats.max_age, org.age)
                stats.min_fitness = min(stats.min_fitness, fitness)
                if fitness > stats.max_fitness:
                    stats.max_fitness = fitness
                stats.max_genome_length = max(stats.max_genome_length, glength)
                stats.max_effective_length = max(stats.max_effective_length, elength)

        # Update ever-reached values
        stats.max_age_ever = max(self._stats.max_age_ever, stats.max_age)
        stats.max_merit_ever = max(self._stats.max_merit_ever, stats.max_merit)
        stats.max_fitness_ever = max(self._stats.max_fitness_ever, stats.max_fitness)
        stats.max_genome_length_ever = max(
            self._stats.max_genome_length_ever, stats.max_genome_length
        )
        stats.max_effective_length_ever = max(
            self._stats.max_effective_length_ever, stats.max_effective_length
        )

        # Calculate averages
        if stats.num_living > 0:
            stats.average_merit = merit_sum / stats.num_living

        if stats.num_fertile > 0:
            stats.average_fitness = fitness_sum / stats.num_fertile
            stats.average_age = age_sum / stats.num_fertile
            stats.average_genome_length = glength_sum / stats.num_fertile
            stats.average_effective_length = elength_sum / stats.num_fertile

        self._stats = stats


class Physis:
    """Main Physis simulation controller.

    This is the entry point for running Physis simulations.
    """

    def __init__(self, config: Optional[Configuration] = None) -> None:
        """Initialize a Physis simulation.

        Args:
            config: Configuration object. If None, uses defaults.
        """
        self._config = config or Configuration()
        self._update_count = 0
        self._max_updates = self._config.max_number_of_updates

        # Initialize components
        self._init_instruction_set()
        self._env = Environment(self._config)
        self._lifespace = self._create_lifespace()
        self._env.lifespace = self._lifespace
        self._scheduler = Scheduler(self._lifespace)
        self._nurse = Nurse(self._env)
        self._population = Population(self._lifespace, self._scheduler, self._config)

        # Set random seeds if specified
        if self._config.random_seed is not None:
            self._set_random_seeds(self._config.random_seed)

        # Wire up VM callbacks
        self._setup_vm_callbacks()

        # Load tasks if specified
        self._load_tasks()

    def _init_instruction_set(self) -> None:
        """Initialize the instruction set."""
        InstructionSet.reset_instance()
        inst_path = self._config.get_full_path(self._config.instruction_set_file)
        if inst_path.exists():
            InstructionSet.get_instance(str(inst_path))
        else:
            # Use built-in default
            InstructionSet.get_instance()

    def _create_lifespace(self) -> LifeSpace:
        """Create the lifespace based on configuration."""
        return Lattice2DLifeSpace(
            x_size=self._config.lattice_x_size,
            y_size=self._config.lattice_y_size,
        )

    def _set_random_seeds(self, seed: int) -> None:
        """Set random seeds for all components."""
        self._env.set_random_seed(seed)
        self._nurse.set_random_seed(seed + 1)

        inst_set = InstructionSet.get_instance()
        inst_set.set_random_seed(seed + 2)

        if isinstance(self._lifespace, Lattice2DLifeSpace):
            self._lifespace.set_random_seed(seed + 3)

    def _setup_vm_callbacks(self) -> None:
        """Set up VM callbacks for all organisms."""
        for org in self._lifespace.get_all_organisms():
            org.vm.set_callbacks(
                on_divide=self._handle_divide,
                on_input=self._handle_input,
                on_output=self._handle_output,
                on_rotate=self._handle_rotate,
            )

    def _load_tasks(self) -> None:
        """Load the task library."""
        task_path = self._config.get_full_path(self._config.task_filename)
        if task_path.exists():
            self._env.task_library = TaskLibrary.from_file(str(task_path))

    def _handle_divide(
        self, child_tape: GeneticCodeTape, parent: Optional[Organism]
    ) -> None:
        """Handle organism division."""
        if not parent:
            return

        # Update parent
        parent.recalculate_effective_length()
        parent.recalculate_fitness()
        parent.is_fertile = True

        # Place child
        neighbors = self._lifespace.get_neighbors(parent)
        self._nurse.place_newborn(child_tape, neighbors, parent.merit)

        # Restart parent's VM
        parent.vm.restart()

        # Setup callbacks for the new organism
        for neighbor in neighbors:
            neighbor.vm.set_callbacks(
                on_divide=self._handle_divide,
                on_input=self._handle_input,
                on_output=self._handle_output,
                on_rotate=self._handle_rotate,
            )

    def _handle_input(self, organism: Optional[Organism]) -> Optional[int]:
        """Handle input request from organism."""
        if not organism:
            return None

        if organism.metabolism.is_input_full():
            return None

        value = self._env.get_input_data()
        organism.metabolism.put_input(value)

        # Check for task completion
        bonus = self._env.check_io_activity(organism)
        if bonus != 1.0:
            organism.recalculate_bonus(bonus)

        return value

    def _handle_output(self, value: int, organism: Optional[Organism]) -> None:
        """Handle output from organism."""
        if not organism:
            return

        if organism.metabolism.is_output_full():
            organism.metabolism.clear()
            return

        organism.metabolism.put_output(value)

        # Check for task completion
        bonus = self._env.check_io_activity(organism)
        if bonus != 1.0:
            organism.recalculate_bonus(bonus)

    def _handle_rotate(self, direction: str, organism: Optional[Organism]) -> None:
        """Handle rotation request from organism."""
        if not organism or not organism.neighbor:
            return

        neighbors = self._lifespace.get_neighbors(organism)
        if not neighbors:
            return

        try:
            idx = neighbors.index(organism.neighbor)
            if direction == "forward":
                organism.neighbor = neighbors[(idx + 1) % len(neighbors)]
            elif direction == "backward":
                organism.neighbor = neighbors[(idx - 1) % len(neighbors)]
            else:  # random
                organism.neighbor = random.choice(neighbors)
        except ValueError:
            organism.neighbor = neighbors[0]

    def inject_organism(self, filepath: str) -> None:
        """Inject an organism from a genome file."""
        tape = GeneticCodeTape.from_file(
            filepath,
            instruction_set=InstructionSet.get_instance(),
            config=self._config,
        )
        self._lifespace.inject_genome(tape, self._config.average_time_slice)

    def inject_seed_organisms(self) -> None:
        """Inject all configured seed organisms."""
        for seed_path in self._config.seed_organisms:
            full_path = self._config.get_full_path(seed_path)
            if full_path.exists():
                self.inject_organism(str(full_path))

    def update(self) -> bool:
        """Perform one update cycle.

        Returns:
            True if simulation should continue, False if finished.
        """
        if self._update_count >= self._max_updates:
            return False

        self._population.update()
        self._update_count += 1

        return True

    def run(self, updates: Optional[int] = None) -> None:
        """Run the simulation.

        Args:
            updates: Number of updates to run. If None, runs to max_updates.
        """
        target = updates or self._max_updates
        for _ in range(target):
            if not self.update():
                break

    @property
    def update_count(self) -> int:
        return self._update_count

    @property
    def population(self) -> Population:
        return self._population

    @property
    def environment(self) -> Environment:
        return self._env

    @property
    def lifespace(self) -> LifeSpace:
        return self._lifespace

    @property
    def config(self) -> Configuration:
        return self._config
