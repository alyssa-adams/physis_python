#!/usr/bin/env python3
"""Run the Physis visualization."""

from physis.visualizer import run_visualization

if __name__ == "__main__":
    # Run with default settings:
    # - 80x60 grid
    # - 10 pixel cells
    # - 5 initial organisms
    run_visualization(
        lattice_width=80, lattice_height=60, cell_size=10, initial_organisms=5
    )
