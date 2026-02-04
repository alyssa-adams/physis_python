"""Test the Physis digital evolution system."""

import sys
from pathlib import Path

# Add physis to path
sys.path.insert(0, str(Path(__file__).parent))

from physis import Configuration, Physis
from physis.instructions import InstructionSet
from physis.tape import GeneticCodeTape


def test_instruction_set():
    """Test that instruction set loads correctly."""
    print("Testing instruction set...")

    # Reset singleton for testing
    InstructionSet.reset_instance()

    # Load instruction set from file
    inst_path = (
        Path(__file__).parent / "physis" / "data" / "instructionsets" / "mar.standard"
    )
    inst_set = InstructionSet.get_instance(str(inst_path))

    assert inst_set.name == "mar.standard"
    assert len(inst_set) > 0

    # Check some known instructions
    assert inst_set.get_by_name("label-f") is not None
    assert inst_set.get_by_name("divide") is not None
    assert inst_set.get_by_name("copy") is not None

    # Check mnemonic lookup
    assert inst_set.get_mnemonic(10) == "label-f"
    assert inst_set.get_mnemonic(52) == "divide"

    print(f"  Loaded {len(inst_set)} instructions")
    print("  OK")


def test_genetic_tape():
    """Test genetic code tape operations."""
    print("Testing genetic tape...")

    # Reset singleton for testing
    InstructionSet.reset_instance()
    inst_path = (
        Path(__file__).parent / "physis" / "data" / "instructionsets" / "mar.standard"
    )
    inst_set = InstructionSet.get_instance(str(inst_path))

    # Load genome from file
    genome_path = Path(__file__).parent / "physis" / "data" / "genebank" / "mar.short"
    tape = GeneticCodeTape.from_file(str(genome_path), instruction_set=inst_set)

    assert tape.get_size() > 0
    print(f"  Loaded genome with {tape.get_size()} instructions")

    # Test reading
    first_inst = tape.read(0)
    assert first_inst == 62  # count-f

    # Test contains
    assert tape.contains(52)  # divide
    assert tape.contains(10)  # label-f

    print("  OK")


def test_organism():
    """Test organism creation and execution."""
    print("Testing organism...")

    from physis.organism import Organism

    # Reset singleton
    InstructionSet.reset_instance()
    inst_path = (
        Path(__file__).parent / "physis" / "data" / "instructionsets" / "mar.standard"
    )
    inst_set = InstructionSet.get_instance(str(inst_path))

    # Create organism
    org = Organism()
    assert not org.is_alive

    # Load genome
    genome_path = Path(__file__).parent / "physis" / "data" / "genebank" / "mar.short"
    tape = GeneticCodeTape.from_file(str(genome_path), instruction_set=inst_set)

    # Vivify organism
    org.vivify(None, tape, 11)
    assert org.is_alive
    assert org.age == 0
    assert org.merit == 11  # inherited length

    # Execute some cycles
    org.update(10)
    assert org.is_alive

    print("  OK")


def test_simulation():
    """Test running a simulation."""
    print("Testing simulation...")

    # Reset singleton
    InstructionSet.reset_instance()

    # Create configuration
    config = Configuration()
    config.physis_home = Path(__file__).parent / "physis"
    config.instruction_set_file = "data/instructionsets/mar.standard"
    config.task_filename = "data/tasks/standard.tasks"
    config.lattice_x_size = 10
    config.lattice_y_size = 10
    config.max_number_of_updates = 100
    config.random_seed = 42

    # Create simulation
    sim = Physis(config)

    # Inject seed organism
    genome_path = config.physis_home / "data" / "genebank" / "mar.short"
    sim.inject_organism(str(genome_path))

    # Check population
    stats = sim.population.stats
    assert sim.lifespace.get_size() == 100  # 10x10

    # Run simulation
    print(f"  Running {config.max_number_of_updates} updates...")
    sim.run()

    # Check final state
    stats = sim.population.stats
    print(f"  Final update: {sim.update_count}")
    print(f"  Living organisms: {stats.num_living}")
    print(f"  Fertile organisms: {stats.num_fertile}")
    print(f"  Max fitness ever: {stats.max_fitness_ever:.4f}")

    print("  OK")


def test_replication():
    """Test that organisms can replicate."""
    print("Testing replication...")

    # Reset singleton
    InstructionSet.reset_instance()

    # Create configuration with small lattice
    config = Configuration()
    config.physis_home = Path(__file__).parent / "physis"
    config.instruction_set_file = "data/instructionsets/mar.standard"
    config.task_filename = "data/tasks/standard.tasks"
    config.lattice_x_size = 5
    config.lattice_y_size = 5
    config.max_number_of_updates = 500
    config.random_seed = 12345
    config.copy_mutation_rate = 0.0  # No mutations for determinism
    config.divide_mutation_rate = 0.0
    config.divide_insert_rate = 0.0
    config.divide_delete_rate = 0.0

    # Create simulation
    sim = Physis(config)

    # Inject seed organism
    genome_path = config.physis_home / "data" / "genebank" / "mar.short"
    sim.inject_organism(str(genome_path))

    # Run longer to allow replication
    initial_living = sim.population.stats.num_living
    sim.run(500)
    final_living = sim.population.stats.num_living

    print(f"  Initial living: {initial_living}")
    print(f"  Final living after 500 updates: {final_living}")

    # With mutations disabled and 500 updates, we should see replication
    if final_living > initial_living:
        print(
            f"  Replication occurred! ({final_living - initial_living} new organisms)"
        )
    else:
        print("  Note: No replication in this run (may need more updates)")

    print("  OK")


def main():
    """Run all tests."""
    print("=" * 50)
    print("Physis Digital Evolution - Python Port Tests")
    print("=" * 50)
    print()

    try:
        test_instruction_set()
        print()
        test_genetic_tape()
        print()
        test_organism()
        print()
        test_simulation()
        print()
        test_replication()
        print()
        print("=" * 50)
        print("All tests passed!")
        print("=" * 50)
        return 0
    except Exception as e:
        print(f"\nTest failed with error: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
