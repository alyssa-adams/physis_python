"""Physis - Digital Evolution Platform

A Python port of the Physis artificial life system for studying
the evolution of self-replicating machine code programs.

Original Java implementation by Attila Egri-Nagy.
Paper: Egri-Nagy, A., Nehaniv, C.L. (2003). Evolvability of the
Genotype-Phenotype Relation in Populations of Self-Replicating
Digital Organisms in a Tierra-Like System.
"""

__version__ = "0.1.0"
__author__ = "Ported to Python from original Java by Attila Egri-Nagy"

from .config import Configuration
from .core import Physis
from .lifespace import Lattice2DLifeSpace
from .organism import Organism
from .vm import MarVM

__all__ = [
    "Physis",
    "Configuration",
    "Organism",
    "Lattice2DLifeSpace",
    "MarVM",
]
