"""Configuration management for Physis."""

from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Configuration:
    """Configuration parameters for a Physis simulation.

    Can be loaded from a .props file or created programmatically.
    """

    # Paths
    physis_home: Path = field(default_factory=Path.cwd)

    # Simulation limits
    max_number_of_updates: int = 400
    random_seed: Optional[int] = None

    # Seed organisms
    seed_organisms: list[str] = field(default_factory=list)

    # Virtual machine
    vm_class_name: str = "MarVM"

    # Nursing
    nurse_class_name: str = "MaxAgePerMeritNurse"

    # Instruction set
    instruction_set_file: str = "physis/data/instructionsets/mar.standard"

    # Lifespace
    lifespace_class_name: str = "Lattice2DLifeSpace"
    lattice_x_size: int = 100
    lattice_y_size: int = 100

    # Time slicing
    scheduler_class_name: str = "ScaledMeritScheduler"
    average_time_slice: int = 11

    # Mutation rates
    copy_mutation_rate: float = 0.01
    divide_mutation_rate: float = 0.0
    divide_insert_rate: float = 0.013
    divide_delete_rate: float = 0.013

    # Input data
    input_data_higher_bound: int = 13

    # Memory allocation
    min_allocation_ratio: float = 0.5
    max_allocation_ratio: float = 2.0

    # Divide ratios
    min_proliferation_ratio: float = 0.80

    # Gene bank
    gene_bank_enabled: bool = False
    expiration_time: int = 100
    fossil_time: int = 1600
    spawn_threshold: int = 0
    gene_bank_max_size: int = 100000
    gene_bank_output_file: str = "results/genebank"

    # Tasks
    task_filename: str = "physis/data/tasks/standard.tasks"
    max_number_of_tasks: int = 20

    # Statistics
    statistics_data_file: str = "results/statistics"

    @classmethod
    def from_file(cls, filepath: str | Path) -> Configuration:
        """Load configuration from a .props file."""
        filepath = Path(filepath)
        config = cls()

        with open(filepath) as f:
            for line in f:
                line = line.strip()
                # Skip comments and empty lines
                if not line or line.startswith("#"):
                    continue

                # Parse key=value
                if "=" in line:
                    key, value = line.split("=", 1)
                    key = key.strip()
                    value = value.strip()

                    # Map property names to config attributes
                    config._set_property(key, value)

        return config

    def _set_property(self, key: str, value: str) -> None:
        """Set a configuration property from a string key-value pair."""
        # Handle seed organisms
        if key.startswith("seed_organism"):
            self.seed_organisms.append(value)
            return

        # Property name mapping
        mapping = {
            "physis_home": ("physis_home", Path),
            "max_number_of_updates": ("max_number_of_updates", int),
            "random_seed": ("random_seed", int),
            "virtual_machine_class_name": ("vm_class_name", str),
            "nurse_class_name": ("nurse_class_name", str),
            "instructionset": ("instruction_set_file", str),
            "lifespace_class_name": ("lifespace_class_name", str),
            "2Dlattice_xsize": ("lattice_x_size", int),
            "2Dlattice_ysize": ("lattice_y_size", int),
            "scheduler_class_name": ("scheduler_class_name", str),
            "average_time_slice": ("average_time_slice", int),
            "copy_mutation_rate": ("copy_mutation_rate", float),
            "divide_mutation_rate": ("divide_mutation_rate", float),
            "divide_insert_rate": ("divide_insert_rate", float),
            "divide_delete_rate": ("divide_delete_rate", float),
            "input_data_higher_bound": ("input_data_higher_bound", int),
            "min_allocation_ratio": ("min_allocation_ratio", float),
            "max_allocation_ratio": ("max_allocation_ratio", float),
            "min_proliferation_ratio": ("min_proliferation_ratio", float),
            "gene_bank_enabled": ("gene_bank_enabled", lambda x: x.lower() == "true"),
            "expiration_time": ("expiration_time", int),
            "fossil_time": ("fossil_time", int),
            "spawn_threshold": ("spawn_threshold", int),
            "gene_bank_max_size": ("gene_bank_max_size", int),
            "gene_bank_output_file": ("gene_bank_output_file", str),
            "task_filename": ("task_filename", str),
            "max_number_of_tasks": ("max_number_of_tasks", int),
            "statistics_data_file": ("statistics_data_file", str),
        }

        if key in mapping:
            attr_name, converter = mapping[key]
            try:
                setattr(self, attr_name, converter(value))
            except (ValueError, TypeError):
                pass  # Ignore invalid values

    def get_full_path(self, relative_path: str) -> Path:
        """Get full path relative to physis_home."""
        return self.physis_home / relative_path
