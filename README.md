# Physis - Digital Evolution Platform (Python Port)

A Python implementation of the Physis artificial life system for studying the evolution of self-replicating machine code programs.

## Overview

Physis simulates digital organisms that:
- Execute assembly-like programs in a virtual machine
- Self-replicate by copying their genetic code
- Compete for CPU time based on merit (fitness)
- Evolve through mutations during replication
- Can earn bonuses by performing computational tasks

## Original Work

This is a Python port of the Java Physis system by Attila Egri-Nagy.

**Paper**: Egri-Nagy, A., Nehaniv, C.L. (2003). *Evolvability of the Genotype-Phenotype Relation in Populations of Self-Replicating Digital Organisms in a Tierra-Like System*. In: Advances in Artificial Life. ECAL 2003. Springer.

**Original repository**: https://codeberg.org/egri-nagy/physis

## Installation

No external dependencies required - uses only Python standard library.

```bash
# Clone or download this directory
cd physis_python

# Run tests to verify
python3 test_physis.py
```

## Quick Start

### Basic Simulation

```python
from pathlib import Path
from physis import Physis, Configuration

# Create configuration
config = Configuration()
config.physis_home = Path("./physis")
config.instruction_set_file = "data/instructionsets/mar.standard"
config.task_filename = "data/tasks/standard.tasks"
config.lattice_x_size = 50
config.lattice_y_size = 50
config.max_number_of_updates = 1000
config.random_seed = 42  # For reproducibility

# Create simulation
sim = Physis(config)

# Inject seed organism
sim.inject_organism("physis/data/genebank/mar.short")

# Run simulation
sim.run()

# Check results
stats = sim.population.stats
print(f"Living organisms: {stats.num_living}")
print(f"Fertile organisms: {stats.num_fertile}")
print(f"Max fitness: {stats.max_fitness_ever:.4f}")
```

### Step-by-Step Execution

```python
# Run updates one at a time
for i in range(100):
    sim.update()
    if i % 10 == 0:
        stats = sim.population.stats
        print(f"Update {sim.update_count}: {stats.num_living} alive")
```

### Custom Configuration

```python
config = Configuration()

# Mutation rates
config.copy_mutation_rate = 0.01      # Per-copy mutation rate
config.divide_mutation_rate = 0.0     # Per-divide point mutation
config.divide_insert_rate = 0.013     # Insertion rate on divide
config.divide_delete_rate = 0.013     # Deletion rate on divide

# Lifespace size
config.lattice_x_size = 100
config.lattice_y_size = 100

# CPU scheduling
config.average_time_slice = 11        # Average instructions per update

# Memory allocation constraints
config.min_allocation_ratio = 0.5     # Child must be > 50% of parent
config.max_allocation_ratio = 2.0     # Child must be < 200% of parent
config.min_proliferation_ratio = 0.8  # Must copy > 80% of child
```

## Architecture

### Components

- **MarVM**: Stack-based virtual machine with 16-element stack and one register
- **GeneticCodeTape**: Circular memory holding executable instructions
- **Organism**: Container for VM, genome, metabolism, and merit tracking
- **Lattice2DLifeSpace**: Toroidal 2D grid with 8-neighborhood (Moore)
- **Scheduler**: Merit-based CPU time allocation
- **TaskLibrary**: Computational tasks that reward organisms

### Instruction Set (MAR)

| Category | Instructions |
|----------|-------------|
| Labels | `label-f`, `label-b` |
| Flow Control | `if-less`, `if-n-equ`, `jump-f`, `jump-b` |
| Math (1 arg) | `shift-r`, `shift-l`, `inc`, `dec` |
| Math (2 arg) | `add`, `sub`, `nand`, `swap` |
| Biological | `copy`, `allocate`, `divide` |
| I/O | `get`, `put`, `count-f`, `count-b` |
| Transfer | `top2reg`, `push`, `pop`, `zero` |

### Self-Replication Algorithm

The minimal self-replicator (`mar.short`) works as follows:

1. `count-f` - Calculate distance to `label-f`, storing genome size in register
2. `zero` - Push 0 onto stack (copy source pointer)
3. `allocate` - Allocate child memory of size in register
4. `label-b` - Mark start of copy loop
5. `copy` - Copy instruction from stack[top] to stack[top]+register
6. `inc` - Increment stack top (source pointer)
7. `if-n-equ` - If top != register (not done copying)
8. `jump-b` - Jump back to copy loop
9. `divide` - Split off child organism
10. `label-f` - End marker

## File Structure

```
physis_python/
├── physis/
│   ├── __init__.py          # Package exports
│   ├── config.py            # Configuration management
│   ├── core.py              # Main Physis simulation engine
│   ├── instructions.py      # Instruction set management
│   ├── lifespace.py         # 2D lattice environment
│   ├── organism.py          # Digital organism implementation
│   ├── tape.py              # Genetic code tape
│   ├── tasks.py             # Computational tasks
│   ├── vm.py                # MAR virtual machine
│   └── data/
│       ├── instructionsets/
│       │   └── mar.standard # MAR instruction definitions
│       ├── genebank/
│       │   └── mar.short    # Minimal self-replicator
│       └── tasks/
│           └── standard.tasks # Computational tasks
├── test_physis.py           # Test suite
└── README.md                # This file
```

## Running Tests

```bash
python3 test_physis.py
```

Expected output:
```
==================================================
Physis Digital Evolution - Python Port Tests
==================================================

Testing instruction set...
  Loaded 26 instructions
  OK

Testing genetic tape...
  Loaded genome with 10 instructions
  OK

Testing organism...
  OK

Testing simulation...
  Running 100 updates...
  Final update: 100
  Living organisms: 100
  Fertile organisms: 35
  Max fitness ever: 0.1972
  OK

Testing replication...
  Initial living: 0
  Final living after 500 updates: 25
  Replication occurred! (25 new organisms)
  OK

==================================================
All tests passed!
==================================================
```

## License

GNU GPL (following the original Java implementation)

## Contributing

Contributions welcome! Areas for improvement:
- Visualization/GUI
- Additional virtual machine architectures
- More sophisticated task libraries
- Statistics and analysis tools
- Performance optimizations
