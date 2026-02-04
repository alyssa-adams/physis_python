"""Lifespace implementations for Physis.

A lifespace is the spatial environment where organisms live and interact.
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Iterator, Optional

if TYPE_CHECKING:
    from .organism import Organism
    from .tape import GeneticCodeTape


@dataclass
class Position2D:
    """2D position in a lattice lifespace."""

    x: int
    y: int


class LifeSpace(ABC):
    """Abstract base class for lifespace implementations."""

    @abstractmethod
    def get_size(self) -> int:
        """Get total capacity of the lifespace."""
        ...

    @abstractmethod
    def inject_genome(self, tape: GeneticCodeTape, inherited_length: int) -> None:
        """Inject a genome into a random location."""
        ...

    @abstractmethod
    def get_all_organisms(self) -> Iterator[Organism]:
        """Iterate over all organisms."""
        ...

    @abstractmethod
    def get_neighbors(self, organism: Organism) -> list[Organism]:
        """Get neighbors of an organism."""
        ...

    @abstractmethod
    def get_random_organism(self) -> Organism:
        """Get a random organism from the lifespace."""
        ...


class Lattice2DLifeSpace(LifeSpace):
    """2D toroidal lattice lifespace with 8-neighborhood.

    Each cell can hold one organism. The lattice wraps around (toroidal).
    Each organism has 8 neighbors (Moore neighborhood).
    """

    def __init__(
        self,
        x_size: int = 100,
        y_size: int = 100,
        organism_factory: Any = None,
    ) -> None:
        """Create a 2D lattice lifespace.

        Args:
            x_size: Width of the lattice
            y_size: Height of the lattice
            organism_factory: Optional factory function to create organisms
        """
        from .organism import Organism

        self._x_size = x_size
        self._y_size = y_size
        self._rng = random.Random()

        # Create organism grid
        factory = organism_factory or (lambda: Organism())
        self._grid: list[list[Organism]] = []
        for x in range(x_size):
            col = []
            for y in range(y_size):
                org = factory()
                org.position = Position2D(x, y)
                col.append(org)
            self._grid.append(col)

    def set_random_seed(self, seed: int) -> None:
        """Set the random seed."""
        self._rng = random.Random(seed)

    def get_size(self) -> int:
        return self._x_size * self._y_size

    def inject_genome(self, tape: GeneticCodeTape, inherited_length: int) -> None:
        """Inject a genome at a random position."""
        x = self._rng.randint(0, self._x_size - 1)
        y = self._rng.randint(0, self._y_size - 1)

        org = self._grid[x][y]
        neighbors = self.get_neighbors(org)
        neighbor = self._rng.choice(neighbors) if neighbors else None

        org.vivify(neighbor, tape, inherited_length)

    def get_all_organisms(self) -> Iterator[Organism]:
        """Iterate over all organisms in the grid."""
        for col in self._grid:
            yield from col

    def get_organism_at(self, x: int, y: int) -> Organism:
        """Get organism at specific position."""
        return self._grid[x % self._x_size][y % self._y_size]

    def get_neighbors(self, organism: Organism) -> list[Organism]:
        """Get the 8 neighbors of an organism (Moore neighborhood)."""
        if not isinstance(organism.position, Position2D):
            return []

        pos = organism.position
        neighbors = []

        # 8 directions: NW, N, NE, W, E, SW, S, SE
        for dx, dy in [
            (-1, -1),
            (0, -1),
            (1, -1),
            (-1, 0),
            (1, 0),
            (-1, 1),
            (0, 1),
            (1, 1),
        ]:
            nx = (pos.x + dx) % self._x_size
            ny = (pos.y + dy) % self._y_size
            neighbors.append(self._grid[nx][ny])

        return neighbors

    def get_random_organism(self) -> Organism:
        """Get a random organism from the grid."""
        x = self._rng.randint(0, self._x_size - 1)
        y = self._rng.randint(0, self._y_size - 1)
        return self._grid[x][y]

    def get_random_neighbor(self, organism: Organism) -> Optional[Organism]:
        """Get a random neighbor of an organism."""
        neighbors = self.get_neighbors(organism)
        return self._rng.choice(neighbors) if neighbors else None

    @property
    def dimensions(self) -> tuple[int, int]:
        """Get the dimensions of the lattice."""
        return (self._x_size, self._y_size)
