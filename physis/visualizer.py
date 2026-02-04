"""Real-time visualization for Physis digital evolution simulation.

Requires pygame: pip install pygame
"""

import pygame  # type: ignore[import-untyped]
from typing import Optional, Tuple
from dataclasses import dataclass

from .core import Physis
from .config import Configuration
from .organism import Organism
from .lifespace import Lattice2DLifeSpace


@dataclass
class VisualizerConfig:
    """Configuration for the visualizer."""

    cell_size: int = 8
    fps: int = 30
    updates_per_frame: int = 10
    background_color: Tuple[int, int, int] = (20, 20, 30)
    empty_color: Tuple[int, int, int] = (40, 40, 50)
    grid_color: Tuple[int, int, int] = (30, 30, 40)
    text_color: Tuple[int, int, int] = (200, 200, 200)
    show_grid: bool = False
    sidebar_width: int = 200


class PhysisVisualizer:
    """Real-time visualization of a Physis simulation using pygame."""

    def __init__(self, sim: Physis, config: Optional[VisualizerConfig] = None):
        self.sim = sim
        self.config = config or VisualizerConfig()

        lifespace = sim.lifespace
        if isinstance(lifespace, Lattice2DLifeSpace):
            self.lattice_width, self.lattice_height = lifespace.dimensions
        else:
            self.lattice_width = sim.config.lattice_x_size
            self.lattice_height = sim.config.lattice_y_size

        self.grid_width = self.lattice_width * self.config.cell_size
        self.grid_height = self.lattice_height * self.config.cell_size
        self.window_width = self.grid_width + self.config.sidebar_width
        self.window_height = self.grid_height

        self.running = True
        self.paused = False
        self.total_updates = 0
        self.speed_multiplier = 1

        pygame.init()
        self.screen = pygame.display.set_mode((self.window_width, self.window_height))
        pygame.display.set_caption("Physis - Digital Evolution")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)

    def _get_organism_color(self, organism: Organism) -> Tuple[int, int, int]:
        genome = organism.get_genome()
        size = len(genome.instructions) if genome else 10
        age = organism.age
        size_ratio = min(1.0, max(0.0, (size - 10) / 90))
        age_factor = max(0.3, 1.0 - (age / 10000))
        merit = organism.merit
        merit_factor = min(1.0, merit / 20.0) if merit > 0 else 0.5
        r = int(100 + 155 * size_ratio * age_factor)
        g = int(80 + 100 * merit_factor * age_factor)
        b = int(200 - 150 * size_ratio * age_factor)
        return (min(255, r), min(255, g), min(255, b))

    def _draw_grid(self) -> None:
        self.screen.fill(self.config.background_color)
        cell_size = self.config.cell_size
        lifespace = self.sim.lifespace
        if isinstance(lifespace, Lattice2DLifeSpace):
            for y in range(self.lattice_height):
                for x in range(self.lattice_width):
                    rect = pygame.Rect(
                        x * cell_size,
                        y * cell_size,
                        cell_size - (1 if self.config.show_grid else 0),
                        cell_size - (1 if self.config.show_grid else 0),
                    )
                    organism = lifespace.get_organism_at(x, y)
                    if organism and organism.is_alive:
                        color = self._get_organism_color(organism)
                        pygame.draw.rect(self.screen, color, rect)
                    else:
                        pygame.draw.rect(self.screen, self.config.empty_color, rect)
        if self.config.show_grid:
            for x in range(self.lattice_width + 1):
                pygame.draw.line(
                    self.screen,
                    self.config.grid_color,
                    (x * cell_size, 0),
                    (x * cell_size, self.grid_height),
                )
            for y in range(self.lattice_height + 1):
                pygame.draw.line(
                    self.screen,
                    self.config.grid_color,
                    (0, y * cell_size),
                    (self.grid_width, y * cell_size),
                )

    def _draw_sidebar(self) -> None:
        sidebar_rect = pygame.Rect(
            self.grid_width, 0, self.config.sidebar_width, self.window_height
        )
        pygame.draw.rect(self.screen, (30, 30, 40), sidebar_rect)
        pygame.draw.line(
            self.screen,
            (60, 60, 70),
            (self.grid_width, 0),
            (self.grid_width, self.window_height),
            2,
        )
        x = self.grid_width + 10
        y = 20
        line_height = 25
        stats = [
            ("PHYSIS", None),
            ("", None),
            ("Updates:", f"{self.total_updates:,}"),
            ("Living:", f"{self.sim.population.stats.num_living}"),
            ("Capacity:", f"{self.lattice_width * self.lattice_height}"),
            ("", None),
            ("--- Controls ---", None),
            ("SPACE:", "Pause/Resume"),
            ("G:", "Toggle grid"),
            ("+/-:", "Speed up/down"),
            ("R:", "Inject organism"),
            ("ESC:", "Quit"),
            ("", None),
            ("Speed:", f"{self.config.updates_per_frame * self.speed_multiplier}x"),
            ("Status:", "PAUSED" if self.paused else "RUNNING"),
        ]
        for label, value in stats:
            if label == "PHYSIS":
                text = self.font.render(label, True, (100, 200, 255))
            elif value is None:
                text = self.small_font.render(label, True, self.config.text_color)
            else:
                label_surface = self.small_font.render(label, True, (150, 150, 160))
                value_surface = self.small_font.render(
                    str(value), True, self.config.text_color
                )
                self.screen.blit(label_surface, (x, y))
                self.screen.blit(value_surface, (x + 70, y))
                y += line_height
                continue
            self.screen.blit(text, (x, y))
            y += line_height
        y = self.window_height - 120
        legend_text = self.small_font.render(
            "--- Legend ---", True, self.config.text_color
        )
        self.screen.blit(legend_text, (x, y))
        y += 25
        pygame.draw.rect(self.screen, (100, 130, 200), (x, y, 15, 15))
        self.screen.blit(
            self.small_font.render("Small genome", True, self.config.text_color),
            (x + 25, y),
        )
        y += 20
        pygame.draw.rect(self.screen, (255, 130, 50), (x, y, 15, 15))
        self.screen.blit(
            self.small_font.render("Large genome", True, self.config.text_color),
            (x + 25, y),
        )
        y += 20
        pygame.draw.rect(self.screen, (177, 180, 125), (x, y, 15, 15))
        self.screen.blit(
            self.small_font.render("High merit", True, self.config.text_color),
            (x + 25, y),
        )

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                elif event.key == pygame.K_g:
                    self.config.show_grid = not self.config.show_grid
                elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                    self.speed_multiplier = min(10, self.speed_multiplier + 1)
                elif event.key == pygame.K_MINUS:
                    self.speed_multiplier = max(1, self.speed_multiplier - 1)
                elif event.key == pygame.K_r:
                    try:
                        self.sim.inject_organism("physis/data/genebank/mar.short")
                    except Exception:
                        pass

    def run(self) -> None:
        print("Starting Physis Visualizer...")
        print("Controls: SPACE=Pause, G=Grid, +/-=Speed, R=Inject, ESC=Quit")
        while self.running:
            self._handle_events()
            if not self.paused:
                updates = self.config.updates_per_frame * self.speed_multiplier
                for _ in range(updates):
                    self.sim.update()
                    self.total_updates += 1
            self._draw_grid()
            self._draw_sidebar()
            pygame.display.flip()
            self.clock.tick(self.config.fps)
        pygame.quit()


def run_visualization(
    lattice_width: int = 80,
    lattice_height: int = 60,
    cell_size: int = 10,
    seed_file: str = "physis/data/genebank/mar.short",
    initial_organisms: int = 5,
) -> None:
    config = Configuration(lattice_x_size=lattice_width, lattice_y_size=lattice_height)
    sim = Physis(config)
    for _ in range(initial_organisms):
        try:
            sim.inject_organism(seed_file)
        except Exception as e:
            print(f"Warning: Could not inject organism: {e}")
    vis_config = VisualizerConfig(cell_size=cell_size)
    visualizer = PhysisVisualizer(sim, vis_config)
    visualizer.run()


if __name__ == "__main__":
    run_visualization()
